"""CLI integration tests; all databases live beneath this project directory."""

import subprocess
import importlib.util
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parent


class TaskboardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "test.sqlite3"

    def run_cli(self, *args, db=None, success=True):
        result = subprocess.run(
            [sys.executable, str(ROOT / "taskboard.py"), "--db", str(db or self.db), *args],
            capture_output=True, text=True, encoding="utf-8", cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        if not success:
            self.assertIn("error:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        return result

    def test_persistent_lifecycle_and_filters(self):
        self.assertIn("No tasks", self.run_cli("list").stdout)
        self.run_cli("add", "  Draft fictional launch  ")
        self.run_cli("add", "Review imaginary design")
        self.assertIn("1\topen\tDraft fictional launch", self.run_cli("list").stdout)
        self.run_cli("done", "1")
        self.assertIn("already complete", self.run_cli("done", "1").stdout)
        self.assertEqual(self.run_cli("list", "--status", "done").stdout,
                         "1\tdone\tDraft fictional launch\n")
        self.assertEqual(self.run_cli("list", "--status", "open").stdout,
                         "2\topen\tReview imaginary design\n")

    def test_invalid_titles_do_not_create_database(self):
        for title in ("", "   ", "a" * 501, "first\nsecond", "bad\x1btitle"):
            with self.subTest(title=repr(title)):
                self.run_cli("add", title, success=False)
                self.assertFalse(self.db.exists())

    def test_stats_lifecycle_and_preserves_rows(self):
        self.assertEqual(self.run_cli("stats").stdout, "Total: 0\nOpen: 0\nDone: 0\n")
        self.run_cli("add", "Fictional first task")
        self.run_cli("add", "Fictional second task")
        self.assertEqual(self.run_cli("stats").stdout, "Total: 2\nOpen: 2\nDone: 0\n")
        self.run_cli("done", "1")
        # Compare persisted rows directly so a reporting command cannot silently
        # alter titles, IDs, or completion state while returning correct counts.
        with closing(sqlite3.connect(self.db)) as connection:
            before = connection.execute("SELECT * FROM tasks ORDER BY id").fetchall()
        self.assertEqual(self.run_cli("stats").stdout, "Total: 2\nOpen: 1\nDone: 1\n")
        with closing(sqlite3.connect(self.db)) as connection:
            self.assertEqual(connection.execute("SELECT * FROM tasks ORDER BY id").fetchall(), before)
        self.assertIn("already complete", self.run_cli("done", "1").stdout)
        self.assertEqual(self.run_cli("stats").stdout, "Total: 2\nOpen: 1\nDone: 1\n")
        self.run_cli("done", "2")
        self.assertEqual(self.run_cli("stats").stdout, "Total: 2\nOpen: 0\nDone: 2\n")

    def test_stats_uses_configured_database_and_reports_storage_errors(self):
        self.run_cli("add", "Fictional isolated count")
        other = Path(self.temp.name) / "other.sqlite3"
        self.assertEqual(self.run_cli("stats", db=other).stdout, "Total: 0\nOpen: 0\nDone: 0\n")
        self.assertEqual(self.run_cli("stats").stdout, "Total: 1\nOpen: 1\nDone: 0\n")
        self.run_cli("stats", db=Path(self.temp.name) / "missing" / "tasks.db", success=False)
        self.db.write_text("This is not SQLite", encoding="utf-8")
        self.run_cli("stats", success=False)

    def test_title_length_boundary_and_sql_text(self):
        self.run_cli("add", "a" * 500)
        title = "Fictional 'task'); DROP TABLE tasks; -- مثال"
        self.run_cli("add", title)
        self.assertIn(title, self.run_cli("list").stdout)

    def test_bad_ids_and_missing_task(self):
        for id_ in ("0", "-1", "abc", "1.5", "9223372036854775808"):
            self.run_cli("done", id_, success=False)
        self.assertIn("does not exist", self.run_cli("done", "77", success=False).stderr)

    def test_bad_syntax(self):
        for args in ((), ("add",), ("done",), ("show",), ("show", "1", "2"),
                     ("unknown",), ("list", "--status", "invalid")):
            self.run_cli(*args, success=False)

    def test_show_lifecycle_and_preserves_rows(self):
        title = "Fictional 'task'); DROP TABLE tasks; -- \u2603"
        self.run_cli("add", title)
        self.run_cli("add", "Fictional unrelated task")
        for status in ("open", "done"):
            with self.subTest(status=status):
                if status == "done":
                    self.run_cli("done", "1")
                with closing(sqlite3.connect(self.db)) as connection:
                    before = connection.execute("SELECT * FROM tasks ORDER BY id").fetchall()
                for _ in range(2):
                    result = self.run_cli("show", "1")
                    self.assertEqual(result.stdout, f"1\t{status}\t{title}\n")
                    self.assertEqual(result.stderr, "")
                with closing(sqlite3.connect(self.db)) as connection:
                    self.assertEqual(connection.execute("SELECT * FROM tasks ORDER BY id").fetchall(), before)
                self.assertEqual(self.run_cli("list", "--status", status).stdout.splitlines()[0],
                                 f"1\t{status}\t{title}")
        self.assertEqual(self.run_cli("stats").stdout, "Total: 2\nOpen: 1\nDone: 1\n")

    def test_show_invalid_ids_do_not_create_database(self):
        for id_ in ("0", "-1", "abc", "1.5", "9223372036854775808", "1 OR 1=1"):
            with self.subTest(id=id_):
                result = self.run_cli("show", id_, success=False)
                self.assertIn("task ID must be", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertFalse(self.db.exists())

    def test_show_missing_ids_and_database_isolation(self):
        self.run_cli("add", "Fictional first database task")
        other = Path(self.temp.name) / "other.sqlite3"
        for db in (self.db, other):
            for id_ in ("77", "9223372036854775807"):
                with self.subTest(db=db, id=id_):
                    result = self.run_cli("show", id_, db=db, success=False)
                    self.assertIn(f"task {id_} does not exist", result.stderr)
                    self.assertEqual(result.stdout, "")
        self.run_cli("add", "Fictional second database task", db=other)
        self.assertEqual(self.run_cli("show", "1", db=other).stdout,
                         "1\topen\tFictional second database task\n")
        self.assertEqual(self.run_cli("show", "1").stdout,
                         "1\topen\tFictional first database task\n")

    def test_show_storage_errors(self):
        for db in (Path(self.temp.name) / "missing" / "tasks.db", Path(self.temp.name)):
            result = self.run_cli("show", "1", db=db, success=False)
            self.assertIn("cannot use database", result.stderr)
            self.assertEqual(result.stdout, "")
        self.db.write_text("Fictional invalid database", encoding="utf-8")
        result = self.run_cli("show", "1", success=False)
        self.assertIn("cannot use database", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_show_json_lifecycle_and_preserves_database(self):
        title = 'Fictional "task" \\ SQL: DROP TABLE tasks; -- مثال'
        self.run_cli("add", title)
        self.run_cli("add", "Fictional unrelated task")
        for status in ("open", "done"):
            if status == "done":
                self.run_cli("done", "1")
            with closing(sqlite3.connect(self.db)) as connection:
                before = list(connection.iterdump())
            for args in (("show", "1", "--json"), ("show", "--json", "1")):
                result = self.run_cli(*args)
                payload = json.loads(result.stdout)
                self.assertIs(type(payload["id"]), int)
                self.assertEqual(payload,
                                 {"id": 1, "status": status, "title": title})
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout.count("\n"), 1)
                self.assertTrue(result.stdout.endswith("\n"))
                self.assertIn("مثال", result.stdout)
            self.assertEqual(self.run_cli("show", "1").stdout,
                             f"1\t{status}\t{title}\n")
            with closing(sqlite3.connect(self.db)) as connection:
                self.assertEqual(list(connection.iterdump()), before)
        self.assertEqual(self.run_cli("stats").stdout, "Total: 2\nOpen: 1\nDone: 1\n")

    def test_show_json_isolation_and_maximum_id(self):
        self.run_cli("add", "Fictional first database task")
        other = Path(self.temp.name) / "other.sqlite3"
        self.run_cli("add", "Fictional second database task", db=other)
        self.assertEqual(json.loads(self.run_cli("show", "1", "--json", db=other).stdout),
                         {"id": 1, "status": "open", "title": "Fictional second database task"})
        maximum = 9223372036854775807
        with closing(sqlite3.connect(self.db)) as connection:
            with connection:
                connection.execute("INSERT INTO tasks(id, title, done) VALUES (?, ?, ?)",
                                   (maximum, "Fictional maximum ID", 1))
        self.assertEqual(json.loads(self.run_cli("show", str(maximum), "--json").stdout),
                         {"id": maximum, "status": "done", "title": "Fictional maximum ID"})
        self.assertEqual(json.loads(self.run_cli("show", "1", "--json").stdout)["title"],
                         "Fictional first database task")

    def test_show_json_errors_and_flag_scope(self):
        for args in (("--json", "show", "1"), ("show", "--json"), ("show", "0", "--json"),
                     ("show", "abc", "--json"), ("show", "1 OR 1=1", "--json"),
                     ("show", "9223372036854775808", "--json"),
                     ("list", "--json"), ("stats", "--json"),
                     ("done", "1", "--json"), ("add", "Fictional task", "--json")):
            with self.subTest(args=args):
                self.assertEqual(self.run_cli(*args, success=False).stdout, "")
                self.assertFalse(self.db.exists())
        self.run_cli("add", "Fictional existing task")
        missing = self.run_cli("show", "77", "--json", success=False)
        self.assertEqual(missing.stdout, "")
        self.assertIn("task 77 does not exist", missing.stderr)
        for db in (Path(self.temp.name) / "missing" / "tasks.db", Path(self.temp.name)):
            self.assertEqual(self.run_cli("show", "1", "--json", db=db,
                                          success=False).stdout, "")
        self.db.write_text("Fictional invalid database", encoding="utf-8")
        self.assertEqual(self.run_cli("show", "1", "--json", success=False).stdout, "")

    def test_database_errors(self):
        self.run_cli("list", db=Path(self.temp.name) / "missing" / "tasks.db", success=False)
        self.run_cli("list", db=Path(self.temp.name), success=False)
        self.db.write_text("This is not SQLite", encoding="utf-8")
        self.run_cli("list", success=False)

    def test_configured_databases_are_isolated(self):
        self.run_cli("add", "Fictional isolated task")
        other = Path(self.temp.name) / "other.sqlite3"
        self.assertIn("No tasks", self.run_cli("list", db=other).stdout)
        self.assertIn("Fictional isolated task", self.run_cli("list").stdout)

    def assert_actionable_error(self, result):
        """Require usable recovery guidance without contaminating machine output."""
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        for label in ("error:", "Cause:", "Fix:", "Suggestion:"):
            self.assertIn(label, result.stderr)

    def load_cli_module(self):
        """Import only the CLI definitions without touching its default database."""
        spec = importlib.util.spec_from_file_location("taskboard_under_test", ROOT / "taskboard.py")
        module = importlib.util.module_from_spec(spec)
        # Keep even a plain `python -m unittest` run from creating source caches.
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(module)
        return module

    def test_parser_errors_include_recovery_guidance_without_creating_database(self):
        for args in (("show", "0", "--json"), ("show", "abc", "--json"),
                     ("show", "--json"), ("list", "--json"),
                     ("list", "--status", "fictional")):
            with self.subTest(args=args):
                self.assert_actionable_error(self.run_cli(*args, success=False))
                self.assertFalse(self.db.exists())

    def test_missing_id_recovery_uses_the_configured_database(self):
        self.run_cli("add", "Fictional existing recovery task")
        before = self.db.read_bytes()
        for args in (("show", "77", "--json"), ("done", "77")):
            with self.subTest(args=args):
                result = self.run_cli(*args, success=False)
                self.assert_actionable_error(result)
                self.assertIn("task 77 does not exist", result.stderr)
                self.assertIn(str(self.db), result.stderr)
                self.assertIn("list", result.stderr)
                self.assertEqual(self.db.read_bytes(), before)

    def test_storage_location_errors_are_actionable_and_do_not_create_parents(self):
        missing_parent = Path(self.temp.name) / "fictional_missing_parent"
        result = self.run_cli("show", "1", "--json", db=missing_parent / "tasks.db", success=False)
        self.assert_actionable_error(result)
        self.assertIn("parent", result.stderr.lower())
        self.assertFalse(missing_parent.exists())
        result = self.run_cli("show", "1", "--json", db=Path(self.temp.name), success=False)
        self.assert_actionable_error(result)
        self.assertIn("directory", result.stderr.lower())

    def test_corrupt_database_error_preserves_original_bytes(self):
        original = b"Fictional non-SQLite data that must never be replaced.\x00\xff"
        self.db.write_bytes(original)
        result = self.run_cli("show", "1", "--json", success=False)
        self.assert_actionable_error(result)
        self.assertTrue(any(word in result.stderr.lower() for word in ("corrupt", "sqlite", "format")))
        self.assertEqual(self.db.read_bytes(), original)

    def test_incompatible_schema_error_preserves_original_bytes(self):
        with closing(sqlite3.connect(self.db)) as connection:
            with connection:
                connection.execute("CREATE TABLE tasks(id INTEGER PRIMARY KEY, title TEXT)")
                connection.execute("INSERT INTO tasks VALUES (1, 'Fictional legacy schema task')")
        before = self.db.read_bytes()
        result = self.run_cli("show", "1", "--json", success=False)
        self.assert_actionable_error(result)
        self.assertIn("schema", result.stderr.lower())
        self.assertEqual(self.db.read_bytes(), before)

    def test_schema_errors_do_not_expose_external_object_names(self):
        # An external view can put arbitrary names into SQLite's raw diagnostics.
        private_name = "fictional_PRIVATE_API_TOKEN_123"
        with closing(sqlite3.connect(self.db)) as connection:
            with connection:
                connection.execute(
                    'CREATE VIEW tasks AS SELECT id, title, done FROM "fictional_PRIVATE_API_TOKEN_123"'
                )
        before = self.db.read_bytes()
        result = self.run_cli("show", "1", "--json", success=False)
        self.assert_actionable_error(result)
        self.assertNotIn(private_name, result.stderr)
        self.assertEqual(self.db.read_bytes(), before)

    def test_external_binary_title_is_rejected_without_mutating_database(self):
        self.run_cli("add", "Fictional external storage task")
        with closing(sqlite3.connect(self.db)) as connection:
            with connection:
                connection.execute("UPDATE tasks SET title = ? WHERE id = 1",
                                   (sqlite3.Binary(b"Fictional binary title"),))
        before = self.db.read_bytes()
        for args in (("show", "1", "--json"), ("show", "1"), ("list",)):
            with self.subTest(args=args):
                result = self.run_cli(*args, success=False)
                self.assert_actionable_error(result)
                self.assertIn("incompatible", result.stderr.lower())
                self.assertEqual(self.db.read_bytes(), before)

    def test_exclusive_lock_error_then_recovery_preserves_rows(self):
        self.run_cli("add", "Fictional task before lock")
        before = self.db.read_bytes()
        with closing(sqlite3.connect(self.db)) as connection:
            connection.execute("BEGIN EXCLUSIVE")
            try:
                started = time.monotonic()
                result = self.run_cli("add", "Fictional blocked task", success=False)
                elapsed = time.monotonic() - started
            finally:
                connection.rollback()
        self.assert_actionable_error(result)
        self.assertIn("lock", result.stderr.lower())
        # Confirm the real configured wait without a fragile upper time limit.
        self.assertGreaterEqual(elapsed, 4.0)
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(self.run_cli("list").stdout, "1\topen\tFictional task before lock\n")
        self.assertIn("Added task 2:", self.run_cli("add", "Fictional task after recovery").stdout)
        self.assertEqual(self.run_cli("stats").stdout, "Total: 2\nOpen: 2\nDone: 0\n")

    def test_storage_error_guidance_supports_exceptions_without_sqlite_errorcode(self):
        module = self.load_cli_module()
        # Python 3.10's sqlite3 exceptions do not provide sqlite_errorcode.
        for error, expected in ((sqlite3.OperationalError("database is locked"), "lock"),
                                (sqlite3.DatabaseError("file is not a database"), "sqlite")):
            with self.subTest(error=str(error)):
                self.assertFalse(hasattr(error, "sqlite_errorcode"))
                stderr, stdout = io.StringIO(), io.StringIO()
                with mock.patch.object(module.sqlite3, "connect", side_effect=error), \
                        mock.patch.object(module.sys, "stderr", stderr), \
                        mock.patch.object(module.sys, "stdout", stdout):
                    with self.assertRaises(SystemExit) as raised:
                        module.main(["--db", str(self.db), "show", "1", "--json"])
                self.assertEqual(raised.exception.code, 2)
                self.assert_actionable_error(subprocess.CompletedProcess([], 2, stdout.getvalue(),
                                                                        stderr.getvalue()))
                self.assertIn(expected, stderr.getvalue().lower())
                self.assertFalse(self.db.exists())

    def test_output_failures_report_committed_add_without_duplicate_rows(self):
        module = self.load_cli_module()
        for failure in ("write", "flush"):
            with self.subTest(failure=failure):
                db = Path(self.temp.name) / f"fictional_output_{failure}.sqlite3"
                stdout, stderr = io.StringIO(), io.StringIO()
                # A flush failure can happen after buffered text was accepted.
                with mock.patch.object(stdout, failure, side_effect=BrokenPipeError("Fictional closed pipe")), \
                        mock.patch.object(module.sys, "stdout", stdout), \
                        mock.patch.object(module.sys, "stderr", stderr):
                    with self.assertRaises(SystemExit) as raised:
                        module.main(["--db", str(db), "add", "Fictional committed once"])
                self.assertEqual(raised.exception.code, 2)
                diagnostic = stderr.getvalue()
                for label in ("error:", "Cause:", "Fix:", "Suggestion:"):
                    self.assertIn(label, diagnostic)
                self.assertNotIn("Traceback", diagnostic)
                self.assertNotIn("cannot use database", diagnostic)
                self.assertIn("committed", diagnostic.lower())
                self.assertIn("list", diagnostic)
                self.assertIn("show", diagnostic)
                self.assertIn(str(db), diagnostic)
                with closing(sqlite3.connect(db)) as connection:
                    self.assertEqual(connection.execute("SELECT id, title, done FROM tasks").fetchall(),
                                     [(1, "Fictional committed once", 0)])
                self.assertEqual(self.run_cli("list", db=db).stdout,
                                 "1\topen\tFictional committed once\n")
                self.assertEqual(json.loads(self.run_cli("show", "1", "--json", db=db).stdout),
                                 {"id": 1, "status": "open", "title": "Fictional committed once"})

    def test_real_closed_output_pipe_reports_committed_add_cleanly(self):
        # Unlike StringIO mocks, this exercises the original stdout and its
        # interpreter-shutdown flush after the receiving process has closed.
        reader, writer = os.pipe()
        os.close(reader)
        try:
            result = subprocess.run(
                [sys.executable, str(ROOT / "taskboard.py"), "--db", str(self.db),
                 "add", "Fictional closed pipe " + "x" * 450],
                stdout=writer, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                cwd=ROOT, timeout=20,
            )
        finally:
            os.close(writer)
        self.assertEqual(result.returncode, 2, result.stderr)
        for label in ("Cause:", "Fix:", "Suggestion:", "committed"):
            self.assertIn(label, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("Exception ignored", result.stderr)
        with closing(sqlite3.connect(self.db)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM tasks").fetchone(), (1,))
        self.assertEqual(json.loads(self.run_cli("show", "1", "--json").stdout)["id"], 1)

    def test_real_readonly_connection_explains_access_without_changing_data(self):
        self.run_cli("add", "Fictional read-only baseline")
        before = self.db.read_bytes()
        module = self.load_cli_module()
        # A URI is used only by the test's connection factory; CLI path syntax
        # stays unchanged and no OS permissions or account settings are altered.
        connection = sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)
        stderr, stdout = io.StringIO(), io.StringIO()
        with mock.patch.object(module.sqlite3, "connect", return_value=connection), \
                mock.patch.object(module.sys, "stderr", stderr), \
                mock.patch.object(module.sys, "stdout", stdout):
            with self.assertRaises(SystemExit) as raised:
                module.main(["--db", str(self.db), "add", "Fictional denied write"])
        self.assertEqual(raised.exception.code, 2)
        self.assert_actionable_error(subprocess.CompletedProcess([], 2, stdout.getvalue(), stderr.getvalue()))
        self.assertIn("read-only", stderr.getvalue())
        self.assertIn("parent directory", stderr.getvalue())
        self.assertEqual(self.db.read_bytes(), before)

    def test_full_and_constraint_failures_are_safe_on_old_and_new_runtimes(self):
        self.run_cli("add", "Fictional preserved storage baseline")
        before = self.db.read_bytes()
        module = self.load_cli_module()
        errors = (
            (sqlite3.OperationalError("database or disk is full"), 13, "space"),
            (sqlite3.IntegrityError("fictional_PRIVATE_CONSTRAINT_NAME"), 19, "constraints"),
        )
        for error, code, expected in errors:
            # Fault injection covers the two metadata paths without filling a
            # real disk or changing the schema of a user's database.
            for has_code in (False, True):
                with self.subTest(code=code, has_code=has_code):
                    if has_code:
                        error.sqlite_errorcode = code
                    stderr, stdout = io.StringIO(), io.StringIO()
                    with mock.patch.object(module.sqlite3, "connect", side_effect=error), \
                            mock.patch.object(module.sys, "stderr", stderr), \
                            mock.patch.object(module.sys, "stdout", stdout):
                        with self.assertRaises(SystemExit) as raised:
                            module.main(["--db", str(self.db), "add", "Fictional failed write"])
                    self.assertEqual(raised.exception.code, 2)
                    self.assert_actionable_error(subprocess.CompletedProcess(
                        [], 2, stdout.getvalue(), stderr.getvalue()))
                    self.assertIn(expected, stderr.getvalue())
                    self.assertNotIn("fictional_PRIVATE_CONSTRAINT_NAME", stderr.getvalue())
                    self.assertEqual(self.db.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
