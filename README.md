# File Integrity Checker

A small command-line tool that detects changes to files using SHA-256.
Python 3.8+, standard library only.

## Quick start
    python main.py                      # use python3 on Linux/macOS
    python -m unittest discover -v      # run the tests

Run both from the project folder.

## Try it
1. Create `demo.txt` containing some text.
2. Choose **1**, enter `demo.txt`, then press Enter on a blank line.
3. Choose **3**: it shows `UNCHANGED`.
4. Edit and save the file, choose **3**: `MODIFIED`.
5. Delete it, choose **3**: `MISSING`.

| Status | Meaning |
|---|---|
| UNCHANGED | Current hash equals the saved hash |
| MODIFIED | Content differs from the baseline |
| MISSING | Nothing exists at the saved path |
| ERROR | Could not be checked (permissions, replaced by a folder, etc.) |

## Structure
    main.py             entry point
    fic/hasher.py       SHA-256 hashing
    fic/database.py     SQLite storage
    fic/selector.py     file selection and input validation
    fic/checker.py      baseline and verification logic
    fic/cli.py          menus and output
    tests/              unit tests

Flow: cli -> selector -> checker -> (hasher, database)

## How it works, module by module
**hasher.py.** SHA-256 turns any content into a 64-character fingerprint;
changing one byte gives a completely different one. `hash_file` opens in binary
mode and feeds 64 KiB chunks to `digest.update()`, so a 4 GB file does not need
4 GB of RAM. It refuses non-regular files.

**database.py.** One table, with the absolute path as primary key, so each file
has one record. `_execute` commits on success, rolls back on error and always
closes the connection. `?` placeholders stop a filename being run as SQL.

**selector.py.** Input is untrusted. It strips quotes, resolves `~` and relative
paths, expands folders, removes duplicates, skips symlinks found inside folders
and excludes the database itself (which changes whenever you save).
The file dialog uses `tkinter` and is optional.

**checker.py.** `create_baseline` records the trusted state. `verify` re-hashes
and compares. It is read-only on purpose. Exceptions are separated so that
"cannot read" is never reported as "unchanged". Each file is handled on its own.

**cli.py.** The only module that talks to the user, which keeps the logic
testable. It confirms before overwriting a baseline, validates menu numbers,
handles Ctrl+C, and `safe()` escapes control characters in filenames.

**Tests.** Each test works in a temporary folder and checks one behaviour,
including edge cases: empty and large files, same-size edits, odd filenames.

## Security limitations
- **The database is not protected.** Anyone who can edit a file and also edit
  `integrity.db` can hide the change. Keep a copy on read-only or separate media.
- The baseline is only as trustworthy as the files were when you saved them.
- It detects changes; it does not prevent them or say who made them.
- Checks run on demand, not in real time. New files in a folder are not reported.
- Renamed or moved files show as MISSING.

## Future improvements
1. Protect each record with an HMAC (`hmac` module) and a key kept elsewhere.
2. Report NEW files inside monitored folders.
3. Export a verification report to CSV.
