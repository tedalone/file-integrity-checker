"""Turn user input into a safe, de-duplicated list of files."""
from pathlib import Path


def clean_input(text):
    """Strip spaces and the quotes added by drag-and-drop."""
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1]
    return text


def expand_paths(raw_paths, exclude=()):
    """Return (files, errors). Folders are expanded recursively.

    Symbolic links found inside a folder are skipped so a link cannot
    pull in files from somewhere else.
    """
    excluded = {Path(p).resolve() for p in exclude}
    files, errors = set(), []

    for raw in raw_paths:
        text = clean_input(str(raw))
        if not text:
            errors.append("Empty path ignored.")
            continue
        try:
            path = Path(text).expanduser().resolve()
            if path.is_dir():
                found = [p for p in path.rglob("*")
                         if p.is_file() and not p.is_symlink()]
            elif path.is_file():
                found = [path]
            else:
                errors.append(f"Not found or not a regular file: {text!r}")
                continue
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append(f"Cannot use {text!r}: {exc}")
            continue
        files.update(p for p in found if p not in excluded)

    return sorted(files), errors


def pick_with_dialog():
    """Open the system file picker. Return None if no GUI is available."""
    try:
        import tkinter
        from tkinter import filedialog
        root = tkinter.Tk()
    except Exception:  # tkinter missing, or no display (e.g. SSH session)
        return None
    try:
        root.withdraw()
        root.attributes("-topmost", True)
        return list(filedialog.askopenfilenames(title="Select files"))
    finally:
        root.destroy()
