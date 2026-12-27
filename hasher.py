"""Compute SHA-256 fingerprints of files."""
import hashlib
from pathlib import Path

CHUNK_SIZE = 64 * 1024  # read 64 KiB at a time


def hash_file(path):
    """Return the SHA-256 hex digest of a regular file.

    Raises FileNotFoundError, PermissionError or OSError on failure,
    and ValueError if the path is not a regular file.
    """
    path = Path(path)
    # stat() raises if the file is missing. is_file() then rejects folders,
    # devices and pipes (reading a pipe could hang forever).
    path.stat()
    if not path.is_file():
        raise ValueError("not a regular file")

    digest = hashlib.sha256()
    # "rb" = raw bytes, so line endings and encodings are never altered.
    with path.open("rb") as handle:
        # Chunked reading keeps memory use small, even for huge files.
        while chunk := handle.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()
