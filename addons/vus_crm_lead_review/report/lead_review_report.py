from odoo import api, models


class LeadReviewReport(models.AbstractModel):
    _name = "report.vus_crm_lead_review.report_lead_review"
    _description = "PDF phiếu đánh giá chất lượng Lead"

    @api.model
    def _get_report_values(self, docids, data=None):
        reviews = self.env["vus.crm.lead.review"].browse(docids).exists()
        reviews._check_printable()
        return {"doc_ids": reviews.ids, "doc_model": "vus.crm.lead.review", "docs": reviews}
