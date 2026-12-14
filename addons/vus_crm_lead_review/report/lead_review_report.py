import base64

from odoo import api, models
from odoo.tools import file_open


class LeadReviewReport(models.AbstractModel):
    _name = "report.vus_crm_lead_review.report_lead_review"
    _description = "PDF phiếu xác nhận hẹn lịch thi thử"

    @api.model
    def _get_report_values(self, docids, data=None):
        bookings = self.env["vus.crm.exam.booking"].browse(docids).exists()
        bookings._check_confirmation_printable()
        with file_open("vus_crm_lead_review/static/src/img/vus-logo.svg", "rb") as logo:
            logo_uri = "data:image/svg+xml;base64," + base64.b64encode(logo.read()).decode("ascii")
        return {
            "doc_ids": bookings.ids,
            "doc_model": "vus.crm.exam.booking",
            "docs": bookings,
            "confirmation_values": {booking.id: booking._confirmation_values() for booking in bookings},
            "vus_logo_uri": logo_uri,
        }
