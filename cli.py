"""Menu-driven command-line interface."""
import sqlite3
from collections import Counter
from pathlib import Path

from . import checker
from .database import HashDatabase
from .selector import clean_input, expand_paths, pick_with_dialog

DB_FILE = Path(__file__).resolve().parent.parent / "integrity.db"

MENU = """
=== File Integrity Checker ===
1) Add files (type paths)
2) Add files (file dialog)
3) Verify files
4) List saved records
5) Remove a record
0) Exit"""


def safe(text):
    """Escape control characters so a crafted filename can't spoof output."""
    return text if text.isprintable() else repr(text)


def confirm(question):
    return input(f"{question} [y/N]: ").strip().lower() == "y"


def add_files(db, raw_paths):
    files, errors = expand_paths(raw_paths, exclude=[db.db_path])
    for message in errors:
        print("  !", message)
    if not files:
        print("No files to add.")
        return
    known = {record[0] for record in db.all_records()}
    replacing = [f for f in files if str(f) in known]
    if replacing:
        print(f"{len(replacing)} file(s) already have a baseline.")
        if not confirm("Overwrite them? Only do this if you trust the changes"):
            files = [f for f in files if str(f) not in known]
    saved, failed = checker.create_baseline(db, files)
    for result in failed:
        print(f"  ! {safe(result.path)}: {result.detail}")
    print(f"Saved {len(saved)} hash(es).")


def type_paths():
    print("Enter one file or folder per line. Blank line to finish.")
    paths = []
    while line := clean_input(input("path> ")):
        paths.append(line)
    return paths


def show_verification(db):
    results = checker.verify(db)
    if not results:
        print("Nothing to verify. Add some files first.")
        return
    for r in results:
        extra = f"  ({r.detail})" if r.detail else ""
        print(f"[{r.status:<9}] {safe(r.path)}{extra}")
    counts = Counter(r.status for r in results)
    print("\nSummary:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))


def list_records(db):
    records = db.all_records()
    if not records:
        print("No records saved.")
    for number, (path, digest, size, saved_at) in enumerate(records, 1):
        print(f"{number}. {safe(path)}\n   {digest}\n   {size} bytes, saved {saved_at}")
    return records


def remove_record(db):
    records = list_records(db)
    if not records:
        return
    choice = input("Number to remove (blank to cancel): ").strip()
    if not choice:
        return
    # isdecimal() rejects "-1", "abc" and "1.5" before int() is called.
    if not (choice.isdecimal() and 1 <= int(choice) <= len(records)):
        print("Invalid number.")
        return
    path = records[int(choice) - 1][0]
    if confirm(f"Remove record for {safe(path)}? (the file itself is kept)"):
        db.remove(path)
        print("Removed.")


def main(db_file=DB_FILE):
    try:
        db = HashDatabase(db_file)
    except sqlite3.Error as exc:
        print(f"Cannot open database {db_file}: {exc}")
        return 1

    while True:
        try:
            print(MENU)
            choice = input("Choose: ").strip()
            if choice == "1":
                add_files(db, type_paths())
            elif choice == "2":
                picked = pick_with_dialog()
                if picked is None:
                    print("No graphical display available. Use option 1.")
                else:
                    add_files(db, picked)
            elif choice == "3":
                show_verification(db)
            elif choice == "4":
                list_records(db)
            elif choice == "5":
                remove_record(db)
            elif choice == "0":
                return 0
            else:
                print("Please choose a number from the menu.")
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye.")
            return 0
        except sqlite3.Error as exc:
            print(f"Database error: {exc}")
