from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.osv import expression

from .crm_stage import EXAM_TYPES


class ExamBooking(models.Model):
    _name = "vus.crm.exam.booking"
    _description = "Lịch thi của cơ hội"
    _order = "start desc, id desc"
    _check_company_auto = True

    name = fields.Char("Lịch thi", compute="_compute_name", store=True)
    lead_id = fields.Many2one(
        "crm.lead", "Cơ hội", required=True, ondelete="cascade", index=True,
        domain="[('type', '=', 'opportunity')]",
    )
    company_id = fields.Many2one(related="lead_id.company_id", store=True, index=True)
    user_id = fields.Many2one(related="lead_id.user_id", string="Tư vấn viên", store=True)
    exam_type = fields.Selection(EXAM_TYPES, string="Loại lịch thi", required=True)
    product_id = fields.Many2one(
        "product.product", "Khóa học / Sản phẩm", required=True,
        ondelete="restrict", check_company=True,
        domain="[('sale_ok', '=', True), ('company_id', 'in', [False, company_id])]",
    )
    start = fields.Datetime(
        "Bắt đầu", required=True, index=True,
        default=lambda self: fields.Datetime.now() + timedelta(hours=1),
    )
    stop = fields.Datetime(
        "Kết thúc", required=True,
        default=lambda self: fields.Datetime.now() + timedelta(hours=2),
    )
    location = fields.Char("Địa điểm / Link thi")
    notes = fields.Text("Ghi chú")
    state = fields.Selection(
        [("scheduled", "Đã đặt lịch"), ("done", "Đã thi"), ("cancelled", "Đã hủy")],
        string="Trạng thái", required=True, default="scheduled", copy=False,
    )

    _sql_constraints = [
        ("exam_time_order", "CHECK(stop > start)", "Giờ kết thúc phải sau giờ bắt đầu."),
    ]

    @api.depends("lead_id.name", "exam_type")
    def _compute_name(self):
        labels = dict(EXAM_TYPES)
        for booking in self:
            booking.name = "%s - %s" % (labels.get(booking.exam_type, ""), booking.lead_id.name or "")

    def _apply_ir_rules(self, query, mode="read"):
        super()._apply_ir_rules(query, mode)
        if not self.env.su:
            leads = self.env["crm.lead"].with_context(active_test=False)._search([])
            expression.expression([("lead_id", "in", leads)], self, query=query)

    def _filter_access_rules_python(self, operation):
        return self._filter_access_rules(operation)

    @api.onchange("start")
    def _onchange_start(self):
        for booking in self:
            if booking.start and (not booking.stop or booking.stop <= booking.start):
                booking.stop = booking.start + timedelta(hours=1)

    @api.constrains("product_id")
    def _check_course(self):
        for booking in self:
            booking.product_id.check_access_rights("read")
            booking.product_id.check_access_rule("read")
            if not booking.product_id.active or not booking.product_id.sale_ok:
                raise ValidationError(_("Chọn khóa học / sản phẩm đang hoạt động và có thể bán."))

    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        defaults = self.default_get(["lead_id", "exam_type", "start", "stop"])
        for vals in vals_list:
            if {"company_id", "user_id", "name"}.intersection(vals):
                raise UserError(_("Công ty, tư vấn viên và tên lịch được lấy tự động từ cơ hội."))
            values = dict(defaults, **vals)
            lead = self.env["crm.lead"].browse(values.get("lead_id")).exists()
            lead._vus_check_exam_booking_allowed()
            exam_type = values.get("exam_type") or lead.vus_exam_type
            if exam_type != lead.vus_exam_type:
                raise ValidationError(_("Loại lịch thi không phù hợp với giai đoạn hiện tại của cơ hội."))
            start = fields.Datetime.to_datetime(values.get("start"))
            if not start or start <= fields.Datetime.now():
                raise ValidationError(_("Vui lòng chọn giờ thi trong tương lai."))
            stop = fields.Datetime.to_datetime(values.get("stop"))
            if not stop or stop <= start:
                raise ValidationError(_("Giờ kết thúc phải sau giờ bắt đầu."))
            if values.get("state", "scheduled") != "scheduled":
                raise ValidationError(_("Lịch mới phải có trạng thái Đã đặt lịch."))
            prepared.append(dict(values, exam_type=exam_type))
        return super().create(prepared)

    def write(self, vals):
        self.check_access_rights("write")
        self.check_access_rule("write")
        leads = self.mapped("lead_id")
        leads.check_access_rights("write")
        leads.check_access_rule("write")
        if {"company_id", "user_id", "name"}.intersection(vals):
            raise UserError(_("Công ty, tư vấn viên và tên lịch được lấy tự động từ cơ hội."))
        if any(
            ("lead_id" in vals and vals["lead_id"] != booking.lead_id.id)
            or ("exam_type" in vals and vals["exam_type"] != booking.exam_type)
            for booking in self
        ):
            raise UserError(_("Không đổi cơ hội hoặc loại thi của lịch đã lưu. Hãy hủy và đặt lịch mới."))
        if "start" in vals:
            start = fields.Datetime.to_datetime(vals["start"])
            if not start or start <= fields.Datetime.now():
                raise ValidationError(_("Vui lòng chọn giờ thi trong tương lai."))
        if "start" in vals or "stop" in vals:
            for booking in self:
                start = fields.Datetime.to_datetime(vals.get("start", booking.start))
                stop = fields.Datetime.to_datetime(vals.get("stop", booking.stop))
                if not start or not stop or stop <= start:
                    raise ValidationError(_("Giờ kết thúc phải sau giờ bắt đầu."))
        return super().write(vals)

    def unlink(self):
        self.check_access_rights("unlink")
        self.check_access_rule("unlink")
        leads = self.mapped("lead_id")
        leads.check_access_rights("write")
        leads.check_access_rule("write")
        return super().unlink()

    def _move_to_merged_opportunity(self, lead):
        """Keep existing schedules when native CRM merge removes source leads.

        Private entry point: RPC cannot bypass immutable links via context flags.
        Do not revalidate booking stage/time for historical schedules.
        """
        lead.ensure_one()
        self.check_access_rights("write")
        self.check_access_rule("write")
        leads = self.mapped("lead_id") | lead
        leads.check_access_rights("write")
        leads.check_access_rule("write")
        return super().write({"lead_id": lead.id})

    def copy(self, default=None):
        raise UserError(_("Hãy đặt lịch mới từ cơ hội để kiểm tra đúng giai đoạn và thời gian thi."))
