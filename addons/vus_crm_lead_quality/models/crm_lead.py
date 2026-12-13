from odoo import _, api, fields, models
from odoo.osv import expression

from .lead_quality_rules import normalize_email, normalize_phone, score_lead


class CrmLead(models.Model):
    _inherit = "crm.lead"

    # Stored deterministic values use Odoo's default recompute privileges. They
    # read only their own inputs; candidate searches below never elevate access.
    vus_email_key = fields.Char(compute="_compute_vus_keys", store=True, index=True, copy=False)
    vus_phone_key = fields.Char(compute="_compute_vus_keys", store=True, index=True, copy=False)
    vus_mobile_key = fields.Char(compute="_compute_vus_keys", store=True, index=True, copy=False)
    vus_duplicate_count = fields.Integer("Possible duplicates", compute="_compute_vus_duplicates", compute_sudo=False)
    vus_duplicate_reason = fields.Text("Matching reasons", compute="_compute_vus_duplicates", compute_sudo=False)
    vus_course_points = fields.Integer("Course points", compute="_compute_vus_score", store=True)
    vus_source_points = fields.Integer("Source points", compute="_compute_vus_score", store=True)
    vus_priority_score = fields.Integer("VUS Priority Score", compute="_compute_vus_score", store=True, index=True)
    vus_priority_tier = fields.Selection(
        [("hot", "Hot"), ("warm", "Warm"), ("cold", "Cold")],
        string="VUS Priority Tier", compute="_compute_vus_score", store=True, index=True,
    )
    vus_score_explanation = fields.Text("Score explanation", compute="_compute_vus_score", store=True)

    @api.depends("email_from", "phone", "mobile")
    def _compute_vus_keys(self):
        for lead in self:
            lead.vus_email_key = normalize_email(lead.email_from)
            lead.vus_phone_key = normalize_phone(lead.phone)
            lead.vus_mobile_key = normalize_phone(lead.mobile)

    @api.depends("tag_ids", "tag_ids.name", "source_id", "source_id.name")
    def _compute_vus_score(self):
        for lead in self:
            (lead.vus_course_points, lead.vus_source_points,
             lead.vus_priority_score, lead.vus_priority_tier,
             lead.vus_score_explanation) = score_lead(
                # crm.tag.name is translatable. Use its canonical base name so
                # a salesperson's UI language cannot change a stored score.
                lead.tag_ids.with_context(lang="en_US").mapped("name"),
                lead.source_id.with_context(lang="en_US").name,
            )

    def _vus_duplicate_domain(self):
        self.ensure_one()
        terms = []
        if self.vus_email_key:
            terms.append([("vus_email_key", "=", self.vus_email_key)])
        phones = list(filter(None, {self.vus_phone_key, self.vus_mobile_key}))
        if phones:
            terms.extend([
                [("vus_phone_key", "in", phones)],
                [("vus_mobile_key", "in", phones)],
            ])
        if not terms:
            return None
        # Shared leads match other shared leads or allowed companies. A lead with
        # a company matches that company and shared leads only, even for managers.
        companies = self.company_id.ids or self.env.companies.ids
        return expression.AND([
            [("id", "!=", self._origin.id or 0), ("active", "=", True),
             ("company_id", "in", companies + [False])],
            expression.OR(terms),
        ])

    def _vus_find_duplicates(self):
        self.ensure_one()
        # Public action/RPC must check access to the starting record as well as
        # candidates; browse(id) alone is not an authorization check.
        self.check_access_rights("read")
        self.check_access_rule("read")
        domain = self._vus_duplicate_domain()
        if domain is None:
            return self.env["crm.lead"]
        return self.env["crm.lead"].search(domain)

    @api.depends("vus_email_key", "vus_phone_key", "vus_mobile_key", "company_id")
    @api.depends_context("uid", "company", "allowed_company_ids")
    def _compute_vus_duplicates(self):
        # Deliberately non-stored: another lead can change independently. A fresh
        # RPC/form reload gets fresh results. Never request this in list views.
        for lead in self:
            candidates = lead._vus_find_duplicates()
            phones = set(filter(None, (lead.vus_phone_key, lead.vus_mobile_key)))
            email_match = any(lead.vus_email_key and lead.vus_email_key == other.vus_email_key for other in candidates)
            phone_match = any(phones.intersection(filter(None, (other.vus_phone_key, other.vus_mobile_key))) for other in candidates)
            reasons = []
            if email_match:
                reasons.append(_("Email"))
            if phone_match:
                reasons.append(_("Phone/mobile"))
            lead.vus_duplicate_count = len(candidates)
            lead.vus_duplicate_reason = "; ".join(reasons) or _("No accessible active matches.")

    def action_vus_check_duplicates(self):
        self.ensure_one()
        candidates = self._vus_find_duplicates()
        return {
            "type": "ir.actions.act_window",
            "name": _("Possible duplicates — verify before merging"),
            "res_model": "crm.lead",
            "view_mode": "tree,form",
            "views": [(self.env.ref("crm.crm_case_tree_view_leads").id, "tree"),
                      (self.env.ref("crm.crm_lead_view_form").id, "form")],
            "domain": [("id", "in", candidates.ids)],
            "context": {"active_test": True, "create": False},
            "target": "current",
        }
