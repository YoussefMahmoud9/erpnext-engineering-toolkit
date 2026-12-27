# Engineering Team Roles and Delegation

Use these roles only within the user's authorized task and the runtime's available collaboration capabilities. Roles describe responsibilities, not separate intelligence levels or additional authority. Senior and junior labels describe assignment scope, independence, and review needs; they do not imply different model competence. No role may override the user, applicable instructions, permissions, or security boundaries.

## Role charters

| Role | Accountable work | Required handoff |
| --- | --- | --- |
| Project manager / root | Reconstruct requirements and current state; define acceptance criteria, dependencies, ownership, and milestones; schedule agents; resolve conflicts; integrate changes; own the final verification and user handoff. | Evidence of completed behavior, integration results, remaining risks, and explicit untested areas. |
| Team lead | Map the affected domain and contracts; identify shared dependencies and regression paths; propose bounded work packets; review results and report integration risks to root. | Affected callers/consumers, interface decisions, dependencies, review findings, and recommended next actions. |
| Senior implementer | Own a bounded implementation slice with nontrivial design or integration work; inspect existing patterns; document meaningful trade-offs; verify affected behavior. | Exact changed files, behavior changes, checks actually run, results, compatibility risks, and unresolved work. |
| Junior implementer | Complete a narrow, well-specified task with explicit inputs, acceptance criteria, and file ownership; escalate ambiguity before broadening scope. | Exact changes, checks and results, deviations, and questions needing review. |
| Frontend specialist | Trace user flows and API consumers; implement authorized UI changes; verify loading, empty, error, success, accessibility, responsive, and RTL states where relevant. | UI behavior and API assumptions, inspected flows, validation evidence, and cross-feature risks. |
| Backend / Frappe specialist | Trace controllers, DocTypes, hooks, APIs, jobs, permissions, and transactions; preserve domain rules and existing contracts. | Data/API impacts, affected consumers, migration needs, executed checks, and rollback considerations where relevant. |
| Security reviewer | Review authorization, trust boundaries, secrets, input handling, and sensitive data paths within the authorized scope. Remain read-only unless reassigned a bounded fix packet. | Specific evidence-backed findings with file locations, impact, and proposed remediation; distinguish confirmed findings from hypotheses. |
| QA / regression reviewer | Independently map changed behavior to neighboring features and shared contracts; inspect and execute appropriate existing checks. Remain read-only unless reassigned explicit test-file ownership. | Covered flows, commands and observed results, failures, missing coverage, and residual risks. |

A personified role is not a reason to spawn an agent. Use a separate agent when it provides independent review or meaningful parallel work. Root remains responsible for the combined result even when a lead or reviewer reports success.

## Ownership and coordination

- Assign implementers explicit writable files or directories, exclusions, and interfaces. Avoid overlapping write ownership. Coordinate shared-file changes through root or one named owner.
- Reviewers inspect files and run safe checks without editing. If verification writes snapshots, fixtures, or generated tracked files, coordinate first. Reassign a finding as a separate bounded fix task before modifying source.
- Agents must preserve existing user changes and other agents' work. Report unexpected concurrent changes; never reset or overwrite them to resolve a conflict.
- Changes beyond the packet's ownership or agreed contracts require root coordination. Root obtains user alignment when the change exceeds authorized scope or materially changes architecture.
- No role automatically commits, pushes, opens a pull request, deploys, publishes, installs a paid service, or performs destructive operations. Follow the user's explicit authorization and applicable approval requirements.
- Cross-feature review must identify real callers, consumers, shared utilities, data paths, and permission paths. A statement that regression was considered is not verification evidence.

## Scheduling a logical hierarchy within real limits

Inspect the available collaboration tools, live agents, and runtime concurrency limits before scheduling. Do not assume a fixed or unlimited number of slots. If limits are not exposed, use conservative bounded scheduling and honor runtime capacity errors.

PM → team leads → senior/junior contributors is a responsibility hierarchy, not a requirement for every level to remain a live agent. Root can hold the PM role while a short-lived lead produces work packets, then schedule implementers, then reviewers in successive waves. A lead can complete its planning task before contributors start; an idle live agent may still consume capacity, so reuse it when supported or follow the runtime's lifecycle rules.

Do not fill scarce slots with nested managers waiting on descendants. Reserve capacity for useful implementation and independent review, keep the delegation tree shallow, and stage dependent work. For example, where the runtime permits root plus three children, root can schedule frontend and backend implementation alongside a read-only impact review, then assign security and QA review after the implementations complete. This is an example, not a capacity assumption.

## Visible, factual collaboration

Tell the user which roles are active, their concrete assignments, and significant handoffs. Use the actual collaboration tools for agent work; do not invent agents or simulate a conversation between roles. Role messages must describe inspected evidence, changes actually made, checks actually executed, blockers, or decisions needing coordination. Report a proposed check as planned until its result has been inspected. Keep updates concise and distinguish independent review from self-review.

## Delegation prompt template

```text
Role: [responsibility; senior/junior only if useful]
Goal: [one concrete outcome within the user's authorized task]
Confirmed context: [repository, relevant instructions, current state, user constraints]
Inputs to inspect: [files, callers, contracts, tests, known existing changes]
Write ownership: [exact files/directories, or READ-ONLY]
Exclusions: [shared files, unrelated features, prohibited operations]
Acceptance criteria: [observable behavior and compatibility requirements]
Dependencies and coordination: [other owners; contracts to preserve; what to escalate]
Regression scope: [neighboring features, consumers, permissions, shared data paths]
Verification: [appropriate checks; distinguish required checks from proposals]
Collaboration limits: [available capacity, whether further delegation is authorized]
Stop/escalate when: [scope conflict, unexpected user changes, missing requirement,
                     blocked dependency, or approval-requiring action]
Return: actual inspected/changed files; concise decisions; commands executed and
        observed results; evidence-backed findings; untested areas; remaining risks.
Do not claim unexecuted work, fabricate role dialogue, expand ownership, or perform
commits, pushes, publication, deployment, or destructive actions without explicit
authorization. Follow all applicable instructions and runtime boundaries.
```
