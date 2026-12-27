# Verification boundaries

## Taskboard

The final 29 tests passed on each Windows AMD64 runtime below:

| CPython | SQLite | Result |
| --- | --- | --- |
| 3.10.11 | 3.40.1 | 29 passed |
| 3.11.9 | 3.45.1 | 29 passed |
| 3.12.0 | 3.42.0 | 29 passed |
| 3.13.2 | 3.45.3 | 29 passed |
| 3.14.4 | 3.50.4 | 29 passed |

Coverage includes existing commands, JSON formatting, invalid arguments,
database isolation/preservation, corrupt and incompatible data, real SQLite
locking/read-only connections, and mocked plus real closed-pipe output errors.
FULL/constraint classification uses fault injection, not a real full disk or
a failed-commit rollback experiment. Python 3.10's installed Store interpreter
needed execution outside the local sandbox; no account/permission changes were
made. Temporary official 3.11/3.13 runtimes were authenticated and removed.

## Skills and installers

The original local kit's seventeen skill bundles matched the installed files.
Independent QA verified installation to a disposable directory, no-overwrite
reruns, managed-default preservation/idempotence and rejection of conflicts or
invalid encodings. Metadata checks covered basic frontmatter and local Markdown
links, not full host discovery certification.

A custom CODEX_HOME mismatch and root-link acceptance gap were repaired in the
candidate installer. Independent QA verified both fixes with child-process
environment fixtures and a synthetic Windows junction, without changing the
real account or global configuration.

Two community helper candidates were also reviewed and tested locally: safe
configuration reporting with nine synthetic secret markers, and accurate
alphabetical hook-report labeling. These third-party files are not distributed
in this public repository; their source and limitations are documented separately.

## ERPNext demo

Nine self-contained UI regressions passed on Node 24.22.3. The application
source and package metadata parsed successfully, and independent static security
review inspected GET-only access, Guest rejection, document/field permissions
and safe UI rendering. No Frappe app was installed or site database accessed
during this review. Historical live-demo results were not counted as fresh tests.

Machine-specific lab setup, data seeding, HTTP/browser harnesses and old local
reports were excluded. They contain environment assumptions and operational
side effects; this publication is not a turnkey ERPNext lab installer.

## Publication scope

An independent security reviewer examined the source selection and exclusions.
The publication contains custom reusable instructions, installation helpers,
original synthetic examples and provenance links. No third-party license grant
was inferred from a public repository. Private conversations, site configuration,
databases, credentials, account defaults and machine logs are excluded.

GitHub Actions results are additional evidence for the exact published commit;
they do not establish correctness on an untested production deployment or
unknown future Python/Frappe releases.
