"""Core logic: create baselines and verify files against them."""
from dataclasses import dataclass
from pathlib import Path

from .hasher import hash_file

UNCHANGED = "UNCHANGED"
MODIFIED = "MODIFIED"
MISSING = "MISSING"
ERROR = "ERROR"


@dataclass
class Result:
    path: str
    status: str
    detail: str = ""


def create_baseline(db, files):
    """Hash and store each file. Return (saved_paths, error_results)."""
    saved, errors = [], []
    for file in files:
        path = str(Path(file).resolve())
        try:
            digest = hash_file(path)
            db.save(path, digest, Path(path).stat().st_size)
            saved.append(path)
        except (OSError, ValueError) as exc:
            # One bad file must not stop the others.
            errors.append(Result(path, ERROR, str(exc)))
    return saved, errors


def verify(db):
    """Compare every stored file with its current state.

    This never changes the baseline: otherwise a tampered file would
    silently become the new "trusted" version.
    """
    results = []
    for path, old_hash, _size, saved_at in db.all_records():
        try:
            new_hash = hash_file(path)
        except (FileNotFoundError, NotADirectoryError):
            results.append(Result(path, MISSING))
        except (OSError, ValueError) as exc:
            # Unreadable is NOT the same as unchanged or missing.
            results.append(Result(path, ERROR, str(exc)))
        else:
            if new_hash == old_hash:
                results.append(Result(path, UNCHANGED))
            else:
                results.append(Result(path, MODIFIED, f"baseline from {saved_at}"))
    return results
