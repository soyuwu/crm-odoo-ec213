from odoo import _, models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    def action_vus_exam_confirmations(self):
        self.ensure_one()
        self.check_access_rights("read")
        self.check_access_rule("read")
        return {
            "type": "ir.actions.act_window",
            "name": _("Phiếu hẹn thi thử"),
            "res_model": "vus.crm.exam.booking",
            "view_mode": "tree,form,calendar",
            "target": "current",
            "domain": [("lead_id", "=", self.id), ("exam_type", "=", "mock")],
            "context": {"create": False},
        }

    def action_vus_new_review(self):
        # Old bookmarks/RPC clients now open the replacement workflow.
        return self.action_vus_exam_confirmations()
