# Community Frappe/ERPNext skills

Source: [akhilkp11/frappe-erpnext-skill](https://github.com/akhilkp11/frappe-erpnext-skill).
Reviewed revision: [`033f0bd6855350ca47b106486a958198f8a14169`](https://github.com/akhilkp11/frappe-erpnext-skill/tree/033f0bd6855350ca47b106486a958198f8a14169).

The locally reviewed selection contained these sixteen skills:

| Skill | Area |
| --- | --- |
| frappe-dev-workflow | Environment checks and workflow routing |
| frappe-core | Controllers, hooks, queries and transactions |
| frappe-doctype-design | DocTypes, fields, naming and schema design |
| frappe-app-structure | App structure and delivery |
| frappe-api | REST/RPC and integration contracts |
| frappe-security-permissions | Roles, permissions and security |
| frappe-background-jobs | Jobs, scheduling and idempotency |
| frappe-data-migration-patches | Imports, patches and migration safety |
| frappe-client-scripts | Forms, buttons and client behavior |
| frappe-reports-print-formats | Reports and print formats |
| frappe-performance | Profiling and query behavior |
| frappe-testing-debugging | Diagnostics and regression checks |
| frappe-code-review | Review guidance and static lint |
| frappe-devops | Bench operations and backups |
| erpnext-customization | ERPNext customization areas |
| erpnext-accounting-stock | Ledger integrity and valuation |

The optional India GST skill was not part of this selection. A reference to it
in upstream routing is optional, not evidence it was installed.

## Reuse and review

Obtain source directly from the author and inspect the exact revision and its
terms before redistribution. This repository does not bundle these files or
install them automatically. An isolated source checkout can be prepared with:

```text
git clone https://github.com/akhilkp11/frappe-erpnext-skill.git
git -C frappe-erpnext-skill checkout 033f0bd6855350ca47b106486a958198f8a14169
```

Do not replace existing same-name skill folders without comparing local
changes. The existing local selection had adaptations for job identity and
permissions, a lint While-node repair, and engineering-team routing.

The later review additionally found and verified local candidate repairs:

- The environment detector omitted hostname/Redis endpoint values and hid
  unexpected types in its allowed numeric/boolean flags. Environment metadata
  still needs review before sharing.
- Hook collision reports described their display order as alphabetical,
  rather than claiming it represents actual runtime hook precedence.

These notes describe review decisions; they do not certify every upstream
example against every Frappe release. Test version-sensitive code against the
installed Frappe/ERPNext source and a separate development site.
