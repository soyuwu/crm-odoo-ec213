{
    "name": "VUS CRM Lead Review PDF",
    "version": "17.0.1.0.1",
    "summary": "Phiếu đánh giá chất lượng Lead và báo cáo PDF",
    "description": "Lead quality review records with CRM links, frozen evaluation results, and a Vietnamese QWeb PDF report. Implemented in Python/XML for Odoo Community; not an Odoo Studio customization.",
    "category": "Sales/CRM",
    "author": "VUS CRM Group 09",
    "license": "LGPL-3",
    "depends": ["vus_crm_lead_quality"],
    "data": [
        "security/review_security.xml",
        "security/ir.model.access.csv",
        "data/review_sequence.xml",
        "report/review_report.xml",
        "views/lead_review_views.xml",
    ],
    "installable": True,
    "application": False,
}
