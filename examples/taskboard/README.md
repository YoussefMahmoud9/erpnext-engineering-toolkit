# Taskboard

A local command-line task tracker built with Python's standard library and SQLite.
No dependencies, installation, network connection, or service is required.

## Setup and run

Use CPython 3.10 through 3.14. Taskboard uses only the standard library and
does not import Frappe, ERPNext, or their dependencies. From this directory:

```powershell
python taskboard.py --help
python taskboard.py --db demo.sqlite3 add "Draft a fictional launch plan"
python taskboard.py --db demo.sqlite3 add "Review an imaginary design"
python taskboard.py --db demo.sqlite3 list
python taskboard.py --db demo.sqlite3 show 1
python taskboard.py --db demo.sqlite3 show 1 --json
python taskboard.py --db demo.sqlite3 done 1
python taskboard.py --db demo.sqlite3 show 1
python taskboard.py --db demo.sqlite3 list --status open
python taskboard.py --db demo.sqlite3 list --status done
python taskboard.py --db demo.sqlite3 stats
```

Place `--db PATH` before the command. Without it, the application uses
`tasks.sqlite3` beside `taskboard.py`, regardless of the working directory.
Relative paths are resolved against your working directory. The database file
is created automatically, but its parent directory must already exist.

Titles are trimmed, must contain 1–500 characters, and cannot contain control
characters. Duplicate titles are allowed. IDs are positive signed 64-bit
integers. Completing an already completed task succeeds without changing it.
Completing a missing ID produces an error. Listing prints ID, status, and title
separated by tabs, ordered by ID. An empty result prints `No tasks found.`
Success exits with status 0; invalid arguments and database failures exit with
status 2 and an actionable error on stderr. SQLite waits up to five seconds for a
database lock before reporting an error. CLI output uses UTF-8, including when
redirected to a file or pipe.

`stats` reports all tasks in the configured database as three lines: `Total: N`,
`Open: N`, and `Done: N`. Empty databases report zero for every count. It does
not change existing task rows. Repeated completion counts a task only once.
For the included fictional demo data, the counts are total 2, open 1, done 1.

`show ID` prints exactly one existing task as `ID<TAB>open<TAB>title` or
`ID<TAB>done<TAB>title`, followed by a newline, using the same format as `list`.
It does not change existing task rows. For example, after completing task 1
above, `show 1` prints `1<TAB>done<TAB>Draft a fictional launch plan`, where
`<TAB>` represents a literal tab. A missing task produces `task ID does not exist`
(with the requested number in place of `ID`). Missing, non-integer, zero,
negative, and out-of-range IDs produce a readable CLI error on stderr and exit
with status 2; no task row is printed. The valid range is 1 through
9223372036854775807. Invalid arguments are rejected before opening the database.

Use `show ID --json` (or `show --json ID`) for one JSON object followed by a
newline, with `id` as an integer, `status` as `"open"` or `"done"`, and `title`
as a string. For example:

```json
{"id": 1, "status": "open", "title": "Draft a fictional launch plan"}
```

Titles retain Unicode characters and are escaped using JSON rules. The ID
retains SQLite's full signed 64-bit range; consumers using floating-point JSON
numbers should take care with integers above 9007199254740991. Without `--json`,
the existing tab-separated output is unchanged. The flag is available only for
`show`. Argument and database errors produce ordinary CLI text on stderr,
empty stdout and exit status 2; no JSON error object is emitted. Database initialization and row
preservation follow the existing `show` behavior.

## Python compatibility with Frappe and ERPNext

Taskboard targets the Python runtimes used by Frappe/ERPNext v15 onward,
including the currently inspected v16 and develop branches. These are runtime
compatibility checks for this standalone CLI, not Frappe app installation or
integration tests. They do not certify every dependency of a Frappe deployment.

| Frappe branch inspected | Declared Python requirement | Taskboard target runtimes |
| --- | --- | --- |
| version-15 | `>=3.11,<3.15` | 3.11, 3.12, 3.13, 3.14 |
| version-16 | `>=3.14,<3.15` | 3.14 |
| develop | `>=3.14,<3.15` | 3.14 |

Sources: the official [installation guide](https://docs.frappe.io/framework/user/en/installation)
and Frappe's [version-15](https://github.com/frappe/frappe/blob/version-15/pyproject.toml),
[version-16](https://github.com/frappe/frappe/blob/version-16/pyproject.toml), and
[develop](https://github.com/frappe/frappe/blob/develop/pyproject.toml) metadata.
Branch requirements can change, and older v15 releases can differ. Check the
metadata of the exact Frappe release deployed. ERPNext also depends on Frappe;
its own minimum Python declaration alone is not sufficient to select a runtime.
Python 3.10 remains supported by Taskboard for existing usage. Future Python or
Frappe releases require a fresh compatibility check rather than an unlimited
forward-compatibility promise.

Python 3.10 does not provide the same SQLite exception metadata as newer
runtimes. Error classification therefore has a fallback for standard SQLite
messages and does not rely on `sqlite_errorcode` being present.

## Error explanations and recovery

Errors retain exit status 2 and are printed on stderr using three fields:
`Cause`, `Fix`, and `Suggestion`. Command help and successful output retain
their existing formats. For example, a missing ID reports the selected database
path and recommends running `list` with the same `--db` path. Argument failures
are rejected before opening any database.

| Failure | Recovery guidance |
| --- | --- |
| Invalid arguments, ID, or title | Correct the value using the stated limits and command help. |
| Missing task | Verify the configured database and find an existing ID using `list`. |
| Cannot open database | Check the file path, existing parent directory, and intended access. The cause may be any of these; Taskboard does not guess which. |
| Database locked | Wait for the other transaction or close the program holding the lock, then retry. Never delete journal/WAL files. |
| Read-only database or journal location | Check appropriate file/directory access or use a writable backup copy. |
| Database or disk full | Check free space and storage quotas; free unrelated space before retrying. |
| Invalid/damaged SQLite file | Stop using it, preserve the original, and investigate a separate backup copy. |
| Incompatible schema or task data | Verify that the intended dedicated Taskboard file was selected; inspect a backup copy with its owner. No conversion or repair runs automatically. |
| Output stream failed | Fix the terminal, pipe, or destination. If `add`/`done` already committed, verify the saved state using `list`/`show` before repeating the mutation. |

Storage messages do not echo raw SQLite diagnostics, SQL statements, or task
titles. Unrecognized storage errors receive cautious general guidance rather
than an invented cause. Diagnostic paths escape non-printable characters.
No account settings or filesystem permissions are changed automatically.

Successful mutations commit before output is printed. If output fails, some
output may already have reached the destination and the committed operation
is not rolled back. Taskboard flushes output inside its error handler and
reports this distinction to avoid accidental duplicate tasks. A closed or
unusable stderr can prevent any program from displaying its diagnostic;
these messages cover expected CLI/storage/output failures, not every possible
interpreter failure or programming defect.

## Verification

```powershell
python -m unittest -v
```

Tests use fictitious titles and temporary directories inside this project,
cleaned up after each test. They cover persistence, filtering, completion,
validation, SQL-like text, database isolation, storage failures, and statistics
for empty, open, mixed, and completed task sets, including repeated completion
and preservation of existing rows.
They also cover single-task lookup before and after completion, repeated reads,
missing and invalid IDs, the maximum ID boundary, Unicode and SQL-like titles,
and lookup isolation and storage errors.
JSON coverage includes both flag positions, open/done states, Unicode and JSON
escaping, complete database preservation, database isolation, maximum IDs,
invalid/missing IDs, storage errors, and rejection by other commands.
Recovery tests cover actionable error fields, corrupt/incompatible databases
without changing their bytes, externally stored binary titles, safe schema
diagnostics, a real exclusive lock and recovery, Python 3.10-style exceptions,
and simulated output write/flush failures after a successful commit. A real
closed stdout pipe also verifies clean interpreter shutdown and exactly one
committed task. A real read-only SQLite connection checks access guidance
without changing OS permissions. FULL/constraint errors are fault-injected
to check classification and privacy; this does not simulate an actual full
disk or prove rollback after a failed commit.

The final 29-test suite passed on each of these Windows AMD64 runtimes:

| CPython | SQLite | Tests | Result |
| --- | --- | --- | --- |
| 3.10.11 | 3.40.1 | 29 | Passed |
| 3.11.9 | 3.45.1 | 29 | Passed |
| 3.12.0 | 3.42.0 | 29 | Passed |
| 3.13.2 | 3.45.3 | 29 | Passed |
| 3.14.4 | 3.50.4 | 29 | Passed |

The 3.11/3.13 interpreters were official Python Software Foundation signed
embeddable distributions, used temporarily inside the project and removed
after testing. This required no global installation or account changes.
Linux/macOS and a running Frappe site were not exercised in this matrix.

To select an installed runtime explicitly on Windows:

```powershell
py -3.10 -B -m unittest -v
py -3.12 -B -m unittest -v
py -3.14 -B -m unittest -v
```

The `-B` option avoids writing import caches. If a Microsoft Store Python
cannot start inside a sandbox but starts in an authorized normal process,
the access failure occurs before Taskboard runs. Do not change account
settings or take ownership of WindowsApps to work around it.

## Scope and limitations

This is a single-user local utility. It provides no editing, deletion,
authentication, encryption, schema migration, remote sync, or pagination.
Use a dedicated database file and protect it with normal filesystem permissions.
Back up the database while no command is running. Large task lists are loaded
into memory. Tested runtime versions and results are recorded in the handoff;
compatibility with an entire installed Frappe site requires separate site tests.
