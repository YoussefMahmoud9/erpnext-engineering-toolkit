"""A small, local SQLite task tracker using only the Python standard library."""

import argparse
import errno
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


DEFAULT_DB = Path(__file__).resolve().parent / "tasks.sqlite3"
MAX_TITLE_LENGTH = 500


class TaskboardParser(argparse.ArgumentParser):
    """Keep argparse's exit contract while providing safe recovery guidance."""

    def error(self, message, *, fix=None, suggestion=None):
        if fix is None:
            if "task ID must" in message:
                fix = "Use a whole-number ID between 1 and 9223372036854775807."
            elif "title must" in message:
                fix = "Provide a quoted title of 1-500 characters without control characters."
            else:
                fix = ("Check the command arguments. Place --db PATH before the command; "
                       "--json is available only for show.")
        suggestion = suggestion or (
            "Run taskboard.py --help or taskboard.py COMMAND --help for valid examples."
        )
        super().error(f"command failed.\nCause: {message}\nFix: {fix}\nSuggestion: {suggestion}")


class InvalidTaskDataError(ValueError):
    """An externally modified database contains a row the CLI cannot represent."""


def validate_task(row):
    """Reject incompatible stored types without changing or exposing the row.

    SQLite's TEXT declaration does not prohibit BLOB values. In particular,
    passing a BLOB to json.dumps would otherwise expose an uncaught TypeError.
    Normal databases created by Taskboard already satisfy these checks.
    """
    id_, title, done = row
    if (type(id_) is not int or not 1 <= id_ <= 9223372036854775807
            or not isinstance(title, str) or type(done) is not int or done not in (0, 1)):
        raise InvalidTaskDataError("incompatible task data")
    return row


def display_path(path):
    """Keep ordinary Unicode paths readable while escaping terminal controls."""
    return "".join(char if char.isprintable() else f"\\u{ord(char):04x}"
                   for char in str(path))


def database_error_details(error):
    """Return cause/fix/suggestion without echoing raw SQL or record contents.

    Python 3.10 lacks sqlite_errorcode. Match a small set of SQLite's standard
    messages there; newer runtimes can also classify extended numeric codes.
    Unknown errors receive cautious guidance rather than a guessed diagnosis.
    """
    code = getattr(error, "sqlite_errorcode", None)
    primary = code & 0xff if isinstance(code, int) else None
    text = str(error).lower()
    if primary in (11, 26) or "not a database" in text or "database disk image is malformed" in text:
        return (
            "The selected file is not a valid SQLite database or is damaged.",
            "Stop using this file and preserve a backup before investigating a separate copy.",
            "Confirm --db selects the intended database; restore a verified backup if needed. "
            "Do not delete or overwrite the original file.",
        )
    if isinstance(error, InvalidTaskDataError) or any(fragment in text for fragment in (
            "no such table", "no such column", "has no column named", "malformed database schema")):
        return (
            "The database schema or task data is incompatible with Taskboard.",
            "Use a dedicated Taskboard database, or have its owner inspect a backup copy.",
            "Check that --db selects the intended file. No automatic migration or repair is performed.",
        )
    if primary in (5, 6) or "database is locked" in text or "database table is locked" in text:
        return (
            "The database is locked by another connection; SQLite could not obtain the required lock.",
            "Wait for the other transaction to finish, or close the program holding the database.",
            "Retry after the lock is released. Do not delete SQLite journal or WAL files.",
        )
    if primary == 8 or "readonly" in text or "read-only" in text:
        return (
            "SQLite cannot write to the database or its required journal location because it is read-only.",
            "Check intended write access to both the database and its parent directory.",
            "Use a writable backup copy or ask the file owner for appropriate access; do not disable security controls.",
        )
    if primary == 13 or getattr(error, "errno", None) == errno.ENOSPC or "database or disk is full" in text:
        return (
            "The database or disk has no space available for this operation.",
            "Check free space and storage quotas on the database volume.",
            "Free space outside the database, then retry; never remove task data to make room automatically.",
        )
    if primary == 14 or "unable to open database file" in text or isinstance(error, (PermissionError, FileNotFoundError)):
        return (
            "SQLite could not open the selected path. Its parent may be missing, the path may be a directory, "
            "or access may be denied.",
            "Check --db PATH, ensure its parent directory exists, and verify appropriate file access.",
            "Choose a file path inside a writable directory. Taskboard does not create parent directories.",
        )
    if primary == 19 or isinstance(error, sqlite3.IntegrityError):
        return (
            "The operation conflicts with the database's data constraints.",
            "Check the supplied values and whether this is a compatible Taskboard database.",
            "Preserve the file and inspect a backup copy if its schema was changed by another tool.",
        )
    return (
        "A storage operation failed; the available error does not establish a more specific cause.",
        "Check the selected database, available disk space, and filesystem access.",
        "Keep the original file and ask its owner to inspect a separate backup copy before retrying mutations.",
    )


def task_title(value):
    """Normalize titles and reject blank, oversized, or multiline input."""
    title = value.strip()
    if not title:
        raise argparse.ArgumentTypeError("title must not be blank")
    if len(title) > MAX_TITLE_LENGTH:
        raise argparse.ArgumentTypeError("title must be at most 500 characters")
    if any(ord(char) < 32 or ord(char) == 127 for char in title):
        raise argparse.ArgumentTypeError("title must not contain control characters")
    return title


def task_id(value):
    """Accept positive IDs within SQLite's signed 64-bit integer range."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("task ID must be a positive integer") from None
    if not 1 <= number <= 9223372036854775807:
        raise argparse.ArgumentTypeError("task ID must be between 1 and 9223372036854775807")
    return number


def parser():
    result = TaskboardParser(description=__doc__)
    result.add_argument("--db", type=Path, default=DEFAULT_DB,
                        help="SQLite file path (place before the command)")
    commands = result.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add an open task")
    add.add_argument("title", type=task_title)
    listing = commands.add_parser("list", help="list tasks in ID order")
    listing.add_argument("--status", choices=("open", "done"))
    done = commands.add_parser("done", help="mark an existing task complete")
    done.add_argument("id", type=task_id)
    show = commands.add_parser("show", help="show an existing task's ID, status, and title")
    show.add_argument("id", type=task_id)
    show.add_argument("--json", action="store_true", help="print the task as a JSON object")
    commands.add_parser("stats", help="show total, open, and done task counts")
    return result


def main(argv=None):
    """Execute one command; return 0 on success or 2 for a CLI/storage error.

    Each mutation is committed atomically. SQL parameters keep task titles as
    data, including quotes. Parent directories are deliberately not created so
    a mistyped database location produces an actionable error.
    """
    cli = parser()
    args = cli.parse_args(argv)
    db_label = display_path(args.db)
    committed = False
    try:
        with closing(sqlite3.connect(args.db, timeout=5)) as connection:
            with connection:
                connection.execute("""CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 500),
                    done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0, 1))
                )""")
                if args.command == "add":
                    cursor = connection.execute("INSERT INTO tasks(title) VALUES (?)", (args.title,))
                    message = f"Added task {cursor.lastrowid}: {args.title}"
                elif args.command == "show":
                    row = connection.execute(
                        "SELECT id, title, done FROM tasks WHERE id = ?", (args.id,)
                    ).fetchone()
                    if row is None:
                        cli.error(f"task {args.id} does not exist in the configured database '{db_label}'.",
                                  fix="Check the ID and --db path.",
                                  suggestion="Run list with the same --db path to find existing IDs.")
                    id_, title, done = validate_task(row)
                    status = 'done' if done else 'open'
                    # Serialize titles as data while preserving the existing text contract.
                    message = (json.dumps({"id": id_, "status": status, "title": title},
                                          ensure_ascii=False) if args.json
                               else f"{id_}\t{status}\t{title}")
                elif args.command == "done":
                    row = connection.execute("SELECT done FROM tasks WHERE id = ?", (args.id,)).fetchone()
                    if row is None:
                        cli.error(f"task {args.id} does not exist in the configured database '{db_label}'.",
                                  fix="Check the ID and --db path.",
                                  suggestion="Run list with the same --db path to find existing IDs.")
                    if type(row[0]) is not int or row[0] not in (0, 1):
                        raise InvalidTaskDataError("incompatible task data")
                    connection.execute("UPDATE tasks SET done = 1 WHERE id = ?", (args.id,))
                    message = (f"Task {args.id} is already complete." if row[0]
                               else f"Completed task {args.id}.")
                elif args.command == "stats":
                    # One aggregate query gives consistent counts without loading
                    # titles or changing existing task rows. COUNT handles emptiness.
                    total, open_count, done_count = connection.execute("""
                        SELECT COUNT(*), COUNT(CASE WHEN done = 0 THEN 1 END),
                               COUNT(CASE WHEN done = 1 THEN 1 END)
                        FROM tasks
                    """).fetchone()
                    message = f"Total: {total}\nOpen: {open_count}\nDone: {done_count}"
                else:
                    query = "SELECT id, title, done FROM tasks"
                    values = ()
                    if args.status:
                        query += " WHERE done = ?"
                        values = (int(args.status == "done"),)
                    rows = [validate_task(row) for row in
                            connection.execute(query + " ORDER BY id", values).fetchall()]
                    message = "\n".join(f"{id_}\t{'done' if done else 'open'}\t{title}"
                                        for id_, title, done in rows) or "No tasks found."
            # Set this only after successful transaction exit; output can fail
            # later without undoing a committed add/done operation.
            committed = args.command in ("add", "done")
    except (sqlite3.Error, OSError, InvalidTaskDataError) as error:
        cause, fix, suggestion = database_error_details(error)
        cli.error(f"cannot use database '{db_label}': {cause}",
                  fix=fix, suggestion=suggestion)

    # Flush inside the handler so a failed pipe is caught before interpreter
    # shutdown. Keep output failures separate from storage failures.
    try:
        print(message, flush=True)
    except (OSError, UnicodeError):
        if sys.stdout is sys.__stdout__:
            try:
                with open(os.devnull, "w", encoding="utf-8") as sink:
                    os.dup2(sink.fileno(), sys.stdout.fileno())
            except (OSError, ValueError, AttributeError):
                # Best effort only: the primary failure is still reported below.
                pass
        cause = f"The output stream could not accept UTF-8 task output for database '{db_label}'."
        if committed:
            cause += " The database operation has already committed."
        cli.error(cause, fix="Check the receiving program, output path, or terminal encoding.",
                  suggestion="Run list or show with the same --db path to verify the saved state "
                  "before repeating add or done." if committed else
                  "Retry this read command after restoring a working UTF-8 output stream.")
    return 0


if __name__ == "__main__":
    # Redirected output on Windows can default to a legacy code page. Keep
    # persisted Unicode titles printable and make pipe encoding deterministic.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
