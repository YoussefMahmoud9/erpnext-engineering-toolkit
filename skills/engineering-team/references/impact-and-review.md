# Impact tracing and final revision review

Use this protocol for implementation review and read-only assessment. Scale depth to the actual change and its plausible failure cost. Reviewers inspect evidence independently; role names do not imply that an agent ran. Report only real native agent assignments, findings, messages, and checks.

## Establish the impact boundary

Before editing, inspect applicable instructions, Git status, the owning implementation, callers, configuration, and nearby tests. Preserve existing user changes. Record the intended behavior, existing behavior that must survive, supported versions, and assumptions that could change correctness.

Trace the relevant path in both directions:

`Frontend -> API contract -> backend business logic -> authorization -> database -> background jobs -> reports`

For each affected boundary, identify concrete files, symbols, callers or consumers, and the scenario to check. Mark a boundary unaffected only with a short reason; do not invent dependencies to fill the chain.

| Boundary | Inspect when affected |
| --- | --- |
| Frontend | Inputs, validation, loading/empty/error/success states, accessibility, responsive and RTL behavior, stale state, API consumers. |
| API | Request/response fields, status and error conventions, compatibility, retries, idempotency, timeouts, integration consumers. |
| Backend | Business rules, calculations, transaction boundaries, shared helpers, hooks, exception handling, concurrency. |
| Authorization | Server-side permission checks, role and record scope, tenant/company boundaries, privileged jobs, information exposure. |
| Database | Constraints, relationships, query behavior, migrations, existing records, rollback feasibility, indexes justified by access patterns. |
| Jobs | Enqueue timing, transaction visibility, duplicate execution, bounded retries, failure reporting, scheduled consumers. |
| Reports | Filters, joins, aggregation, permissions, exports, totals, print formats, reconciliation with source records. |

Check business compatibility explicitly: company, currency, rounding, tax, units, dates, warehouses, and document status where relevant. Verify version assumptions against the installed or targeted framework, application, runtime, and dependency versions. Distinguish documented support from versions actually tested.

## ERPNext and Frappe lifecycle checks

For changes touching documents, accounting, or stock, map affected hooks and consumers across these operations. Select relevant cases; do not perform every operation for every change.

- Draft creation and save: defaults, validation, child rows, permissions, recalculation, and repeated saves.
- Submit: status transitions, business validation, linked records, transaction atomicity, and applicable GL Entry and Stock Ledger Entry (SLE) effects.
- Cancel and amend: reversal behavior, linked-document restrictions, retained audit history, and amended-document values and references.
- Return: quantities, signs, valuation, taxes, outstanding amounts, source-document links, and applicable ledger effects.
- Import: supported import path, validation and permissions, duplicate handling, hooks, and parity with supported interactive operations.
- Jobs and reports: downstream state, retry behavior, company isolation, and ledger/report reconciliation after relevant transitions.

Use disposable fixtures or an authorized test site. Inspect existing tests and supported framework behavior before asserting lifecycle semantics. Production inspection is read-only unless separately authorized; submission, cancellation, import, migration, ledger rebuild, or data correction must not be performed on production without explicit authorization.

## Choose proportionate verification

| Risk | Typical evidence |
| --- | --- |
| Trivial presentation change | Inspect diff and affected rendering; run existing focused UI checks where useful. No schema or ledger tests solely for a label or spacing change. |
| Local behavior change | Focused tests for normal, invalid, and boundary cases plus regression checks for affected callers. |
| Shared contract, permissions, jobs, or persistence | Integration checks across the changed boundaries; compatibility and meaningful failure-path checks. |
| Financial, stock, migration, or broad lifecycle change | Relevant lifecycle and reconciliation checks, transaction/failure scenarios, existing-data compatibility, and a reviewable rollback approach. |

Run the relevant existing checks first. Broaden to a full suite only when shared impact, repository requirements, failures, or unresolved uncertainty justify it. Do not add tests that merely restate implementation. Record commands, environment/version, actual outcomes, and checks not run with reasons. A failed or unavailable test remains failed or unverified until evidence changes.

## Report actionable findings

Each finding contains:

1. ID, severity, and status: **VERIFIED BLOCKER**, **VERIFIED NON-BLOCKER**, or **HYPOTHESIS — NEEDS VERIFICATION**.
2. Evidence: file and line/symbol, caller or consumer, concrete scenario, expected versus observed behavior, and reproduction or test result. Static proof can verify a finding when it establishes the complete relevant path; otherwise label the inference as a hypothesis.
3. Impact: the user or business consequence and affected versions or environments, including uncertainty.
4. Disposition: owner, proposed or implemented fix, targeted retest, and status such as open, fixed awaiting recheck, resolved, or deferred with rationale and owner decision where required.

A verified blocker requires evidence of a correctness, security, data integrity, compatibility, or acceptance-criteria failure material enough to prevent handoff. Severity alone does not turn speculation into proof. Investigate hypotheses proportionately; surface material unresolved uncertainty without presenting it as an observed defect. Never fabricate a reproduction, passed test, approval, or team conversation.

## Close the review loop

- The implementer addresses findings and provides the exact final revision or diff plus check results.
- The reviewer rechecks that revision, confirms each fix against its original scenario, and inspects nearby effects introduced by the fix. Earlier approval does not cover later edits automatically.
- The PM or integration owner verifies that the delivered pieces work together against acceptance criteria, reconciles conflicting findings, and records unresolved limitations. Specialist review does not replace integration verification.
- If checks fail, report the failure and its effect on confidence. Distinguish an evidenced pre-existing failure from one introduced by the change; do not assume either classification.
- Handoff states what changed, verified boundaries, actual checks and outcomes, remaining findings, and untested areas. Say that selected regression checks passed, never that all regressions are impossible.

Review and reversible local fixes may proceed within the authorized task. This protocol introduces no extra approval gate. Respect existing authorization boundaries: do not commit, push, publish, deploy, use external applications, or mutate production merely because review completed.
