from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.osv import expression


class LeadQualityReview(models.Model):
    _name = "vus.crm.lead.review"
    _description = "Phiếu đánh giá Lead cũ (chỉ lưu trữ)"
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

    def _retired_review(self):
        raise UserError(_("Phiếu đánh giá Lead đã ngừng sử dụng. Hãy mở lịch thi thử và chọn In phiếu hẹn thi thử."))

    @api.model_create_multi
    def create(self, vals_list):
        return self._retired_review()

    def write(self, vals):
        return self._retired_review()

    def unlink(self):
        return self._retired_review()

    def copy(self, default=None):
        return self._retired_review()

    def action_refresh(self):
        return self._retired_review()

    def action_complete(self):
        return self._retired_review()

    def _check_printable(self):
        return self._retired_review()

    def action_print_pdf(self):
        return self._retired_review()
