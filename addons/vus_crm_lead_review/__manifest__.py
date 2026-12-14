{
    "name": "VUS CRM Exam Confirmation PDF",
    "version": "17.0.2.0.0",
    "summary": "Phiếu xác nhận hẹn lịch thi thử, logo VUS và chữ ký khách hàng",
    "description": "Print mock exam appointment confirmations from CRM bookings, with student/contact details, course, venue, local exam times and a handwritten customer signature area. Replaces the former Lead Review interface while retaining legacy records.",
    "category": "Sales/CRM",
    "author": "VUS CRM Group 09",
    "license": "LGPL-3",
    "depends": ["vus_crm_lead_quality"],
    "data": [
        "security/review_security.xml",
        "security/ir.model.access.csv",
        "report/review_report.xml",
        "views/lead_review_views.xml",
    ],
    "installable": True,
    "application": False,
}
