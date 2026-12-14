import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.misc import format_datetime


class ExamBooking(models.Model):
    _inherit = "vus.crm.exam.booking"

    student_name = fields.Char("Họ và tên học viên")
    student_birthdate = fields.Date("Ngày sinh học viên")
    customer_name = fields.Char("Khách hàng / Người liên hệ")
    customer_phone = fields.Char("Số điện thoại liên hệ")
    customer_email = fields.Char("Email liên hệ")
    exam_center = fields.Char("Cơ sở tổ chức")
    exam_timezone = fields.Selection(
        [(name, name) for name in pytz.common_timezones],
        string="Múi giờ buổi thi", required=True, default="Asia/Ho_Chi_Minh",
    )
    confirmation_notes = fields.Text(
        "Hướng dẫn trên phiếu hẹn",
        help="Nội dung dành cho khách hàng và được in trên phiếu. Ghi chú nội bộ của lịch thi không được in.",
    )

    @api.model
    def _confirmation_defaults(self, lead):
        if not lead:
            return {}
        lead.check_access_rights("read")
        lead.check_access_rule("read")
        customer = lead.partner_id
        name = lead.contact_name or customer.name or ""
        return {
            "student_name": name,
            "customer_name": name,
            "customer_phone": lead.mobile or lead.phone or customer.mobile or customer.phone or "",
            "customer_email": lead.email_from or customer.email or "",
        }

    @api.model
    def default_get(self, field_names):
        values = super().default_get(field_names)
        lead_id = values.get("lead_id") or self.env.context.get("default_lead_id")
        if lead_id:
            defaults = self._confirmation_defaults(self.env["crm.lead"].browse(lead_id).exists())
            for key, value in defaults.items():
                if key in field_names and key not in values:
                    values[key] = value
        return values

    @api.onchange("lead_id")
    def _onchange_confirmation_contact(self):
        for booking in self:
            for key, value in self._confirmation_defaults(booking.lead_id).items():
                if not booking[key]:
                    booking[key] = value

    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        for vals in vals_list:
            lead_id = vals.get("lead_id") or self.env.context.get("default_lead_id")
            defaults = self._confirmation_defaults(self.env["crm.lead"].browse(lead_id).exists())
            prepared.append(dict(defaults, **vals))
        return super().create(prepared)

    @api.constrains("student_birthdate")
    def _check_student_birthdate(self):
        for booking in self:
            if booking.student_birthdate and booking.student_birthdate > fields.Date.context_today(booking):
                raise ValidationError(_("Ngày sinh học viên không được nằm trong tương lai."))

    def _check_confirmation_printable(self):
        self.check_access_rights("read")
        self.check_access_rule("read")
        if not self:
            raise UserError(_("Vui lòng chọn lịch thi thử để in phiếu hẹn."))
        leads = self.mapped("lead_id")
        leads.check_access_rights("read")
        leads.check_access_rule("read")
        for booking in self:
            if booking.exam_type != "mock":
                raise UserError(_("Phiếu xác nhận này dành cho lịch thi thử."))
            if booking.state != "scheduled" or not booking.lead_id.active:
                raise UserError(_("Chỉ in phiếu hẹn cho lịch Đã đặt lịch của cơ hội đang hoạt động."))
            required = {
                _("Họ và tên học viên"): booking.student_name,
                _("Khách hàng / Người liên hệ"): booking.customer_name,
                _("Số điện thoại liên hệ"): booking.customer_phone,
                _("Cơ sở tổ chức"): booking.exam_center,
                _("Địa điểm / Link thi"): booking.location,
            }
            missing = [label for label, value in required.items() if not value or not value.strip()]
            if missing:
                raise UserError(_("Vui lòng bổ sung thông tin cho lịch %(booking)s: %(fields)s.",
                                  booking=booking.name, fields=", ".join(missing)))

    def _confirmation_values(self):
        self.ensure_one()
        company = self.company_id or self.env.company
        advisor = self.user_id
        zone = self.exam_timezone
        return {
            "reference": "TT-%06d" % self.id,
            "start": format_datetime(self.env, self.start, tz=zone, dt_format="HH:mm — dd/MM/yyyy"),
            "stop": format_datetime(self.env, self.stop, tz=zone, dt_format="HH:mm — dd/MM/yyyy"),
            "timezone": zone,
            "duration": int((self.stop - self.start).total_seconds() / 60),
            "birthdate": self.student_birthdate.strftime("%d/%m/%Y") if self.student_birthdate else "Chưa cung cấp",
            "company_name": company.name,
            "company_phone": company.phone or "",
            "company_email": company.email or "",
            "advisor_name": advisor.name or "Chưa phân công",
            "advisor_phone": advisor.partner_id.mobile or advisor.partner_id.phone or company.phone or "",
        }

    def action_print_exam_confirmation(self):
        self._check_confirmation_printable()
        return self.env.ref("vus_crm_lead_review.action_report_lead_review").report_action(self)
