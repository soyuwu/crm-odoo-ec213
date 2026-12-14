# Production compatibility, deployment and rollback

Use this checklist when deploying through the workflow in `GIT_DEPLOYMENT.md`.

## Compatibility preflight — administrator must verify

- [ ] Confirm actual Odoo **Community 17** image/version, PostgreSQL major and platform. Local evidence is Linux amd64; ARM execution on EC2 was not tested. The addon contains only Python/XML and uses no native extra dependencies.
- [ ] Confirm production service names, the `./addons:/mnt/extra-addons` mount, `addons_path`, file ownership, Compose project name and current addon version.
- [ ] Check for conflicting `vus_*` fields, addon names, inherited views, CRM customizations and modified ACL/record rules. Test on staging with the actual security configuration.
- [ ] Verify the confirmed production aliases in `addons/vus_crm_lead_quality/README.md`: Website = WordPress, Walk-in = manual entry, Kids/Teens = other courses. Reuse existing records; create only missing approved entries through normal configuration.
- [ ] Confirm existing WordPress payload maps `source_id` to WordPress and course `tag_ids` explicitly. Verify manual source selection. Do not change endpoints or infer channels from creators.
- [ ] Verify multi-company policy and user access with real roles on staging; count differences across roles are expected.
- [ ] Review normalization limitations, shared-parent cases and fixed score weights with the business owner.
- [ ] Ensure enough RAM/disk and maintenance time for initial stored-field backfill. On a large CRM, measure installation and tag/source rename recomputation on staging.
- [ ] Confirm backup and tested restore of PostgreSQL, matching filestore, config, addon code/version and image digests. Have an approved rollback owner and window.
- [ ] Validate the intended release on staging before production, including permissions and the existing intake integration.

## Deployment — only after separate approval

1. Back up the database and synchronized filestore, config and current addon set. Verify the backup is restorable before starting.
2. Pull the reviewed release into the existing checkout. Confirm the manifests for `addons/vus_crm_lead_quality` and, if deploying appointment PDFs, `addons/vus_crm_lead_review` exist and Odoo can read them. Build the web image as described in `GIT_DEPLOYMENT.md`; preserve server-local config and secrets.
3. Confirm the existing `addons_path` includes that mount. If a mount change is needed, prepare a minimal separate change for review; preserve networks, volumes, services and WordPress aliases.
4. In the approved maintenance window use Apps → Update Apps List, remove the Apps-only filter if needed, locate VUS CRM Lead Quality and Install. For CLI maintenance, stop all Odoo web/worker processes using the target database first, leave PostgreSQL running, and use the administrator-verified service/config/database. Never repurpose the test commands by blindly replacing database names.
5. On subsequent releases, upgrade only this module using the approved deployment mechanism. A rule-table-only change must include explicit stored-score recomputation in a reviewed migration.
6. Verify logs, existing leads, normalized keys, source/tag recomputation, score 100/85 examples, priority queue, ordinary salesperson access, companies, and the next real WordPress intake through the unchanged integration. For the appointment PDF replacement, upgrade both modules, verify legacy review records remain read-only, and test a mock exam confirmation: mandatory contact/venue information, Vietnamese text, VUS logo, fixed exam timezone, customer signature area, cancelled-booking rejection and CRM/company permissions.
7. Record deployed Git commit, addon version, operator, timestamp and acceptance evidence.

## Rollback

1. Stop Odoo processes using the affected database during the approved maintenance window. Preserve error logs without copying contact PII into reports.
2. Restore the previous compatible addon code/image/config. If schema or stored data is incompatible, restore the synchronized PostgreSQL and filestore snapshot as a pair, following the tested restore procedure. Coordinate how to replay intake received after the backup.
3. If the previous system did not have this addon, restore the pre-install database and matching filestore before removing its code. A database that still marks an addon installed must not be started with its code missing.
4. Restart only the approved Odoo service(s), then validate login, CRM access, existing records and WordPress intake. Record the result.

Do not use uninstall, record deletion, `down -v`, or deletion of Docker volumes as the default rollback. Uninstalling a module removes its custom fields and is not a substitute for restoring a consistent snapshot. The addon never automatically merges/deletes/archives leads; manual native merges are separate business actions.
