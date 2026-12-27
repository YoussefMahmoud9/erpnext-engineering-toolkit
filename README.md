# ERPNext engineering toolkit

Reusable Codex team instructions, safe local installation helpers, and two
synthetic examples: Taskboard and a permission-aware ERPNext invoice preview.
This is a source toolkit, not an ERPNext distribution or a background service.

## Included

- `skills/engineering-team`: project coordination, bounded native subagents,
  independent security review, QA, cross-feature checks, and evidence-based handoff.
- `Install-Skills.ps1`: installs the bundled engineering-team skill, respecting
  `CODEX_HOME` and preserving existing same-name folders.
- `Enable-Team-Default.ps1`: optional explicit activation of the team workflow;
  preserves existing instructions and refuses conflicting or invalid text.
- `examples/taskboard`: standard-library SQLite CLI with JSON output and
  actionable errors, tested on CPython 3.10 through 3.14.
- `examples/erpnext-invoice-preview`: optional read-only Frappe application and
  nine isolated UI regression tests. Installing it requires a separate test site.
- `tests`: disposable installer/preservation tests; no real account settings touched.

The sixteen community ERPNext/Frappe skills used alongside this toolkit are
documented in [upstream-skills](docs/upstream-skills.md). Their copied source is
not redistributed here because a general redistribution license was not found
at the reviewed upstream revision. No MIT or other license is invented for them.

## Install the bundled skill

On an authorized Windows device with PowerShell:

```powershell
.\Install-Skills.ps1
# Optional: explicitly make team mode the default for this Codex installation.
.\Enable-Team-Default.ps1
```

Both commands honor `CODEX_HOME`. Without it they use the user's `.codex`
directory. `-TargetRoot` and `-CodexDirectory` select explicit destinations.
The installer does not overwrite existing skills. Review differences manually
before replacing an older installation. The default enabler changes instructions
only when explicitly run; cloning this repository does not configure an account.

Native collaboration tools and host skill discovery must be available. A skill
cannot enable unavailable tools, guarantee identical behavior on another account,
or make hosted AI inference remain on the device. Review workplace data policy
before sharing code or diagnostics.

## Verify locally

```powershell
python -B -m unittest discover -s tests -v
python -B -m unittest discover -s examples/taskboard -v
node --test examples/erpnext-invoice-preview/tests/ui_regression.cjs
```

Installer tests need PowerShell 7 (`pwsh`) and otherwise report a skip. Node
18+ is required for the isolated UI tests. Python examples use only the standard
library; running the Frappe app additionally needs an installed compatible
Frappe/ERPNext test site. The test commands above do not install an app or start
services. Temporary data is created below this repository and cleaned up.

See [verification and limitations](docs/verification.md). GitHub Actions checks
Taskboard on Python 3.10-3.14, installer preservation on Windows, and the UI
regressions on Linux. A green run describes those tests, not a production site.

## Data boundaries

The repository excludes local account configuration, conversation histories,
credentials, site configs, databases, fixture tokens, screenshots, logs and
backups. Old machine-specific lab provisioning/seed/browser scripts are not
included. They require separate portability and operational review.

Original toolkit code has no license declaration added by this publication.
The demo app retains its pre-existing `app_license` metadata; it does not
license the entire toolkit or any linked third-party skills.
Upstream projects retain their own rights and terms; links and provenance do
not relicense their contents.
