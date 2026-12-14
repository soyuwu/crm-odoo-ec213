from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestExamBooking(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Booking = cls.env["vus.crm.exam.booking"]
        cls.entrance_stage = cls.env["crm.stage"].create({
            "name": "Entrance booking test", "vus_exam_type": "entrance",
        })
        cls.mock_stage = cls.env["crm.stage"].create({
            "name": "Mock booking test", "vus_exam_type": "mock",
        })
        cls.other_stage = cls.env["crm.stage"].create({"name": "Other test stage"})
        cls.product = cls.env["product.product"].create({"name": "IELTS test course", "sale_ok": True})
        cls.sales = cls.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Exam salesperson", "login": "vus_exam_sales_test",
            "company_id": cls.env.company.id,
            "company_ids": [(6, 0, cls.env.company.ids)],
            "groups_id": [(6, 0, [cls.env.ref("sales_team.group_sale_salesman").id])],
        })
        cls.lead = cls.env["crm.lead"].create({
            "name": "Exam opportunity", "type": "opportunity",
            "stage_id": cls.entrance_stage.id, "user_id": cls.sales.id,
            "company_id": cls.env.company.id,
        })
        cls.start = fields.Datetime.now() + timedelta(days=2)

    def _values(self, **overrides):
        return dict({
            "lead_id": self.lead.id, "exam_type": "entrance",
            "product_id": self.product.id,
            "start": self.start, "stop": self.start + timedelta(hours=1),
        }, **overrides)

    def test_booking_form_and_history_after_stage_change(self):
        action = self.lead.with_user(self.sales).action_vus_book_exam()
        with Form(self.Booking.with_user(self.sales).with_context(**action["context"])) as form:
            form.product_id = self.product.with_user(self.sales)
            form.start = self.start
            form.stop = self.start + timedelta(hours=1)
        booking = form.record
        self.assertEqual(booking.lead_id, self.lead)
        self.assertEqual(booking.exam_type, "entrance")
        self.lead.stage_id = self.other_stage
        self.assertIn(booking, self.lead.vus_exam_booking_ids)
        booking.write({"state": "done"})
        self.assertEqual(booking.state, "done")

    def test_lead_wrong_stage_and_archive_are_rejected(self):
        for values in [
            {"type": "lead"},
            {"type": "opportunity", "stage_id": self.other_stage.id},
            {"stage_id": self.entrance_stage.id, "active": False},
        ]:
            self.lead.write(values)
            with self.assertRaises(UserError):
                self.lead.action_vus_book_exam()
            with self.assertRaises(UserError):
                self.Booking.create(self._values())

    def test_stale_dialog_and_mock_type(self):
        action = self.lead.action_vus_book_exam()
        self.lead.stage_id = self.mock_stage
        with self.assertRaises(ValidationError):
            self.Booking.with_context(**action["context"]).create(self._values())
        booking = self.Booking.create(self._values(exam_type="mock"))
        self.assertEqual(booking.exam_type, "mock")

    def test_invalid_times(self):
        for overrides in [
            {"start": fields.Datetime.now() - timedelta(hours=1)},
            {"stop": self.start},
            {"stop": self.start - timedelta(minutes=1)},
        ]:
            with self.assertRaises(ValidationError), self.cr.savepoint():
                self.Booking.create(self._values(**overrides))

    def test_course_company_and_saleability(self):
        company = self.env["res.company"].create({"name": "Other exam company"})
        foreign_course = self.env["product.product"].create({
            "name": "Other company course", "company_id": company.id,
        })
        with self.assertRaises(UserError), self.cr.savepoint():
            self.Booking.create(self._values(product_id=foreign_course.id))
        self.product.sale_ok = False
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.Booking.create(self._values())

    def test_access_follows_lead_owner_and_custom_rules(self):
        booking = self.Booking.with_user(self.sales).create(self._values())
        self.assertIn(booking, self.Booking.with_user(self.sales).search([]))
        self.lead.user_id = self.env.user
        self.assertNotIn(booking, self.Booking.with_user(self.sales).search([]))
        with self.assertRaises(AccessError):
            booking.with_user(self.sales).read(["product_id"])
        with self.assertRaises(AccessError):
            booking.with_user(self.sales).write({"notes": "Forbidden"})
        with self.assertRaises(AccessError):
            self.Booking.with_user(self.sales).create(self._values())
        self.lead.user_id = self.sales
        self.env["ir.rule"].create({
            "name": "Hide specific exam opportunity",
            "model_id": self.env.ref("crm.model_crm_lead").id,
            "domain_force": "[('id', '!=', %d)]" % self.lead.id,
        })
        self.assertNotIn(booking, self.Booking.with_user(self.sales).search([]))

    def test_reschedule_cancel_and_immutable_links(self):
        booking = self.Booking.with_user(self.sales).create(self._values())
        booking.write({"start": self.start + timedelta(minutes=15), "state": "cancelled"})
        self.assertEqual(booking.state, "cancelled")
        with self.assertRaises(UserError):
            booking.write({"exam_type": "mock"})
        with self.assertRaises(AccessError):
            booking.unlink()
        with self.assertRaises(UserError):
            booking.copy()
        with self.assertRaises(ValidationError):
            booking.write({"start": fields.Datetime.now() - timedelta(hours=1)})

    def test_initial_stage_setup_does_not_override_later_configuration(self):
        config = self.env["ir.config_parameter"]
        config.set_param("vus_crm_lead_quality.entrance_stage_configured", False)
        stage = self.env["crm.stage"].create({"name": "Đặt lịch kiểm tra đầu vào"})
        stage._configure_vus_entrance_stage()
        self.assertEqual(stage.vus_exam_type, "entrance")
        stage.vus_exam_type = False
        stage._configure_vus_entrance_stage()
        self.assertFalse(stage.vus_exam_type)

    def test_native_merge_keeps_booking_history(self):
        booking = self.Booking.create(self._values())
        second = self.lead.copy({"name": "Second exam opportunity"})
        second_booking = self.Booking.create(self._values(lead_id=second.id))
        merged = (self.lead | second).merge_opportunity()
        self.assertTrue(booking.exists())
        self.assertTrue(second_booking.exists())
        self.assertEqual((booking | second_booking).mapped("lead_id"), merged)
