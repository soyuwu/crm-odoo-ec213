from odoo import api, fields, models


EXAM_TYPES = [
    ("entrance", "Kiểm tra đầu vào"),
    ("mock", "Thi thử"),
]


class CrmStage(models.Model):
    _inherit = "crm.stage"

    vus_exam_type = fields.Selection(
        EXAM_TYPES, string="Loại lịch thi",
        help="Hiện nút đặt lịch khi cơ hội ở giai đoạn này. Để trống để tắt.",
    )

    @api.model
    def _configure_vus_entrance_stage(self):
        # Also runs when an existing installation first upgrades to this feature.
        # The marker preserves later administrator changes, including disabling it.
        config = self.env["ir.config_parameter"]
        key = "vus_crm_lead_quality.entrance_stage_configured"
        if config.get_param(key):
            return
        self.with_context(lang=None).search([
            ("name", "=", "Đặt lịch kiểm tra đầu vào"),
            ("vus_exam_type", "=", False),
        ]).write({"vus_exam_type": "entrance"})
        config.set_param(key, "1")
