# ERPNext / Frappe routing

This team skill coordinates domain skills when available. For an ERPNext task,
read `frappe-dev-workflow` first if it is installed, establish the actual Frappe
version and apps, and load the available specialists relevant to the affected
path. This public bundle includes the engineering-team skill only; optional
domain skills are listed in the repository's upstream documentation. If a
specialist is unavailable, report that limitation and inspect the actual
project, installed source and official documentation directly. Do not claim
to have loaded an absent skill. Treat local source and observed runtime
behavior as evidence, not prior reports.

| Task | Specialist skills | Team responsibility |
|---|---|---|
| DocTypes, fields, controllers and hooks | frappe-core, frappe-doctype-design | Backend lead owns lifecycle and dependency analysis |
| Desk JS and form behavior | frappe-client-scripts | Frontend engineer checks refresh, async state, RTL and server validation |
| Custom application structure | frappe-app-structure | Technical lead checks ownership, hooks and app boundaries |
| APIs and integrations | frappe-api, frappe-security-permissions | Backend engineer implements; security reviewer checks real caller authorization and data scope |
| Workflows, mapping, business rules | erpnext-customization | Lead traces draft/save/submit/cancel/amend, import and API paths |
| Accounting and inventory | erpnext-accounting-stock | Senior reviewer checks derived ledgers, totals, currencies and supported correction flows |
| Reports and print formats | frappe-reports-print-formats | Engineer and QA reconcile filters, company/currency semantics and restricted-user access |
| Queues and scheduler | frappe-background-jobs | Backend and QA check identity, after-commit behavior, retries and duplicate side effects |
| Imports, data patches, schema changes | frappe-data-migration-patches | Lead scopes migration; QA verifies rehearsal and integrity under existing authorization |
| Latency or query behavior | frappe-performance | Reviewer asks for measured evidence and unchanged output/permissions |
| Debugging and regression coverage | frappe-testing-debugging | QA confirms a relevant reproduction and reports executed versus proposed tests |
| Code review | frappe-code-review | Independent reviewer checks final diff; helper findings are leads, not proof |
| Bench, backups and deployment | frappe-devops | PM verifies target environment and authorization before state-changing work |

## Missing workplace access

Do not infer access to the user's employer project from a personal training bench or installed skills. If source/access is unavailable, prepare requirements, synthetic fixtures or scoped examples; mark workplace integration untested. Do not request passwords or API secrets in chat. User authorization and employer policy still determine what may be inspected, changed or sent to a hosted model.

## Regression boundaries

Never modify derived GL, Stock Ledger or Payment Ledger rows directly to make a customization appear correct. Prefer standard document lifecycle and supported correction APIs. Check actual installed controllers and hooks before relying on version-sensitive claims. Run transaction or permission tests on an authorized isolated test environment; installing this skill does not authorize writes on an existing site.
