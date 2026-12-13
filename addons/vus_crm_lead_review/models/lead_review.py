from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.osv import expression


class LeadQualityReview(models.Model):
    _name = "vus.crm.lead.review"
    _description = "Phiếu đánh giá chất lượng Lead"
    _order = "create_date desc, id desc"

    name = fields.Char("Mã phiếu", required=True, readonly=True, default="/", copy=False, index=True)
    # A deleted/merged lead leaves a historical document, instead of blocking
    # native CRM merge or deleting the evaluation. Required when creating a form.
    lead_id = fields.Many2one("crm.lead", "Lead liên kết", ondelete="set null", index=True)
    reviewer_id = fields.Many2one(
        "res.users", "Người đánh giá", required=True, readonly=True,
        default=lambda self: self.env.user, copy=False, ondelete="restrict", index=True,
    )
    company_id = fields.Many2one(
        "res.company", "Công ty", required=True, readonly=True,
        default=lambda self: self.env.company, copy=False, index=True,
    )
    state = fields.Selection(
        [("draft", "Nháp"), ("done", "Đã đánh giá")],
        string="Trạng thái", required=True, default="draft", readonly=True, copy=False, index=True,
    )
    reviewed_at = fields.Datetime("Thời điểm đánh giá", readonly=True, copy=False)
    lead_name = fields.Char("Tên lead tại thời điểm đánh giá", readonly=True, copy=False)
    reviewer_name = fields.Char("Tên người đánh giá", readonly=True, copy=False)
    source_name = fields.Char("Nguồn Lead", readonly=True, copy=False)
    quality_score = fields.Integer("Điểm chất lượng", readonly=True, copy=False)
    score_explanation = fields.Text("Giải thích điểm", readonly=True, copy=False)
    duplicate_count = fields.Integer("Số lead có khả năng trùng", readonly=True, copy=False)
    duplicate_reason = fields.Text("Lý do đối sánh", readonly=True, copy=False)
    notes = fields.Text("Ghi chú")

    _sql_constraints = [
        ("review_name_unique", "unique(name)", "Mã phiếu phải là duy nhất."),
        ("score_range", "CHECK(quality_score >= 0 AND quality_score <= 100)", "Điểm phải nằm trong khoảng 0–100."),
    ]

    def _apply_ir_rules(self, query, mode="read"):
        """Combine review ownership/company rules with the actual CRM rules.

        The ORM subquery avoids collecting all readable lead IDs in Python and
        also respects customized CRM record rules. No elevated candidate search.
        """
        super()._apply_ir_rules(query, mode)
        if not self.env.su:
            readable_leads = self.env["crm.lead"].with_context(active_test=False)._search([])
            expression.expression(
                ["|", ("lead_id", "=", False), ("lead_id", "in", readable_leads)],
                self, query=query,
            )

    def _filter_access_rules_python(self, operation):
        # Use Odoo's SQL-backed rule filter so direct browse/read/write/RPC and
        # report URLs enforce the extra linked-lead condition above as well.
        return self._filter_access_rules(operation)

    @api.onchange("lead_id")
    def _onchange_lead_company(self):
        # The client validates required fields before create() assigns company.
        # Show the same company that create() will derive, including shared leads.
        for review in self:
            review.company_id = review.lead_id.company_id or self.env.company

    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        for values in vals_list:
            if set(values) - {"lead_id", "notes"}:
                raise UserError(_("Chỉ chọn lead và nhập ghi chú khi tạo phiếu."))
            lead = self.env["crm.lead"].browse(values.get("lead_id")).exists()
            if not lead:
                raise UserError(_("Vui lòng chọn một lead có thể truy cập."))
            lead.check_access_rights("read")
            lead.check_access_rule("read")
            company = lead.company_id or self.env.company
            if company not in self.env.companies:
                raise AccessError(_("Công ty của lead không nằm trong các công ty đang được phép."))
            prepared.append({
                **values,
                "name": self.env["ir.sequence"].next_by_code("vus.crm.lead.review") or "/",
                "reviewer_id": self.env.uid,
                "company_id": company.id,
                "state": "draft",
            })
        reviews = super().create(prepared)
        reviews._refresh_snapshot()
        return reviews

    def write(self, vals):
        self.check_access_rights("write")
        self.check_access_rule("write")
        if set(vals) - {"notes"}:
            raise UserError(_("Chỉ được sửa ghi chú trên phiếu nháp; kết quả do hệ thống ghi nhận."))
        if any(review.state != "draft" for review in self):
            raise UserError(_("Phiếu đã đánh giá được giữ nguyên. Hãy tạo phiếu mới để đánh giá lại."))
        return super().write(vals)

    def copy(self, default=None):
        self.ensure_one()
        values = {"lead_id": self.lead_id.id, "notes": self.notes}
        values.update(default or {})
        return self.create(values)

    def unlink(self):
        self.check_access_rights("unlink")
        self.check_access_rule("unlink")
        if any(review.state == "done" for review in self) and not self.env.user.has_group("sales_team.group_sale_manager"):
            raise UserError(_("Chỉ quản lý CRM được xóa phiếu đã đánh giá."))
        return super().unlink()

    def _refresh_snapshot(self, finalize=False):
        self.check_access_rights("write")
        self.check_access_rule("write")
        for review in self:
            if review.state != "draft":
                raise UserError(_("Không cập nhật kết quả của phiếu đã đánh giá."))
            lead = review.lead_id
            if not lead:
                raise UserError(_("Lead đã được xóa hoặc gộp. Hãy tạo phiếu mới từ lead còn tồn tại."))
            lead.check_access_rights("read")
            lead.check_access_rule("read")
            # Refresh both fields together; they are non-stored and calculated
            # in the evaluating user's access scope, never under elevated rights.
            lead.invalidate_recordset(["vus_duplicate_count", "vus_duplicate_reason"])
            values = {
                "lead_name": lead.display_name,
                "reviewer_name": self.env.user.name,
                "source_name": lead.source_id.with_context(lang="en_US").name or _("Chưa xác định"),
                "quality_score": lead.vus_priority_score,
                "score_explanation": lead.vus_score_explanation,
                "duplicate_count": lead.vus_duplicate_count,
                "duplicate_reason": lead.vus_duplicate_reason,
            }
            if finalize:
                values.update({"state": "done", "reviewed_at": fields.Datetime.now(), "reviewer_id": self.env.uid})
            super(LeadQualityReview, review).write(values)
        return True

    def action_refresh(self):
        return self._refresh_snapshot()

    def action_complete(self):
        return self._refresh_snapshot(finalize=True)

    def _check_printable(self):
        self.check_access_rights("read")
        self.check_access_rule("read")
        if not self or any(review.state != "done" for review in self):
            raise UserError(_("Hoàn tất đánh giá trước khi xuất PDF."))

    def action_print_pdf(self):
        self._check_printable()
        return self.env.ref("vus_crm_lead_review.action_report_lead_review").report_action(self)
