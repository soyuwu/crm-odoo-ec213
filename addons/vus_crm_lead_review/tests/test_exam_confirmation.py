from datetime import datetime, timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestExamConfirmation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.stage = cls.env["crm.stage"].create({"name": "Mock confirmation test", "vus_exam_type": "mock"})
        cls.product = cls.env["product.product"].create({"name": "IELTS mock test", "sale_ok": True})
        cls.sales = cls.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Confirmation salesperson", "login": "vus_confirmation_test",
            "company_id": cls.env.company.id,
            "company_ids": [(6, 0, cls.env.company.ids)],
            "groups_id": [(6, 0, [cls.env.ref("sales_team.group_sale_salesman").id])],
        })
        cls.lead = cls.env["crm.lead"].create({
            "name": "Mock opportunity", "type": "opportunity", "stage_id": cls.stage.id,
            "user_id": cls.sales.id, "company_id": cls.env.company.id,
            "contact_name": "Nguyễn Minh Anh", "mobile": "0901234567", "email_from": "student@example.test",
        })
        cls.start = datetime.combine(fields.Date.today() + timedelta(days=5), datetime.min.time()) + timedelta(hours=18)
        cls.booking = cls.env["vus.crm.exam.booking"].create({
            "lead_id": cls.lead.id, "product_id": cls.product.id,
            "start": cls.start, "stop": cls.start + timedelta(hours=2),
            "location": "Phòng 201, cơ sở thử nghiệm", "exam_center": "VUS - cơ sở thử nghiệm",
            "notes": "INTERNAL_NOTE_NOT_FOR_CUSTOMER",
        })

    def _html(self, records=None):
        records = records or self.booking
        report = self.env.ref("vus_crm_lead_review.action_report_lead_review").with_user(self.sales)
        html, _ = report._render_qweb_html(report.report_name, records.ids)
        return html.decode()

    def test_form_defaults_and_print_action(self):
        action = self.lead.with_user(self.sales).action_vus_book_exam()
        with Form(self.env["vus.crm.exam.booking"].with_user(self.sales).with_context(**action["context"])) as form:
            form.product_id = self.product.with_user(self.sales)
            form.exam_center = "VUS - cơ sở thử nghiệm"
            form.location = "Phòng 201"
        self.assertEqual(form.record.student_name, self.lead.contact_name)
        self.assertEqual(form.record.customer_phone, self.lead.mobile)
        report = form.record.action_print_exam_confirmation()
        self.assertEqual(report["report_type"], "qweb-pdf")

    def test_pdf_content_logo_and_private_notes(self):
        self.booking.confirmation_notes = "Mang giấy tờ tùy thân. <script>alert('x')</script>"
        html = self._html()
        for content in ["HẸN LỊCH THI THỬ", "Nguyễn Minh Anh", "0901234567", "IELTS mock test",
                        "Ký và ghi rõ họ tên", "data:image/svg+xml;base64,", "&lt;script&gt;"]:
            self.assertIn(content, html)
        self.assertNotIn("INTERNAL_NOTE_NOT_FOR_CUSTOMER", html)
        self.assertNotIn("Điểm chất lượng", html)
        self.assertNotIn("<script>alert('x')</script>", html)

    def test_fixed_exam_timezone_and_reschedule(self):
        info = self.booking.with_user(self.sales).with_context(tz="America/New_York")._confirmation_values()
        expected_date = (self.start + timedelta(hours=7)).strftime("%d/%m/%Y")
        self.assertIn("01:00", info["start"])
        self.assertIn(expected_date, info["start"])
        self.booking.write({"start": self.start + timedelta(days=1), "stop": self.start + timedelta(days=1, hours=2)})
        new_info = self.booking._confirmation_values()
        self.assertNotEqual(info["start"], new_info["start"])
        self.assertEqual(info["reference"], new_info["reference"])

    def test_missing_information_and_cancelled_report_url(self):
        for field in ("student_name", "customer_name", "customer_phone", "exam_center", "location"):
            original = self.booking[field]
            self.booking[field] = "  "
            with self.assertRaises(UserError):
                self.booking.action_print_exam_confirmation()
            self.booking[field] = original
        self.booking.state = "cancelled"
        with self.assertRaises(UserError):
            self._html()

    def test_entrance_exam_is_not_mock_confirmation(self):
        self.stage.vus_exam_type = "entrance"
        entrance = self.env["vus.crm.exam.booking"].create({
            "lead_id": self.lead.id, "product_id": self.product.id,
            "start": self.start, "stop": self.start + timedelta(hours=1),
        })
        with self.assertRaises(UserError):
            entrance.action_print_exam_confirmation()

    def test_report_respects_lead_access(self):
        self.lead.user_id = self.env.user
        with self.assertRaises(AccessError):
            self.booking.with_user(self.sales).action_print_exam_confirmation()
        with self.assertRaises(AccessError):
            self._html()

    def test_invalid_birthdate(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.booking.student_birthdate = fields.Date.today() + timedelta(days=1)

    def test_old_review_is_retired_and_menu_is_replaced(self):
        with self.assertRaises(UserError):
            self.env["vus.crm.lead.review"].create({"lead_id": self.lead.id})
        action = self.env.ref("vus_crm_lead_review.action_lead_reviews")
        report = self.env.ref("vus_crm_lead_review.action_report_lead_review")
        self.assertEqual(action.res_model, "vus.crm.exam.booking")
        self.assertEqual(report.model, "vus.crm.exam.booking")
        self.assertEqual(report.binding_model_id.model, "vus.crm.exam.booking")
