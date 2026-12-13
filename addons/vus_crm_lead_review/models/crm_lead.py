from odoo import _, models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    def action_vus_new_review(self):
        self.ensure_one()
        self.check_access_rights("read")
        self.check_access_rule("read")
        return {
            "type": "ir.actions.act_window",
            "name": _("Phiếu đánh giá chất lượng Lead"),
            "res_model": "vus.crm.lead.review",
            "view_mode": "form",
            "target": "current",
            "context": {"default_lead_id": self.id},
        }
