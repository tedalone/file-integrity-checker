import hashlib
import tempfile
import unittest
from pathlib import Path

from fic import checker
from fic.database import HashDatabase
from fic.hasher import hash_file
from fic.selector import clean_input, expand_paths


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        # Every test gets a fresh folder, so real files are never touched.
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.db = HashDatabase(self.root / "test.db")
        self.file = self.root / "notes.txt"
        self.file.write_bytes(b"hello")

    def tearDown(self):
        self.tmp.cleanup()

    def status(self):
        return checker.verify(self.db)[0].status

    def test_hash_matches_known_value(self):
        self.assertEqual(hash_file(self.file), hashlib.sha256(b"hello").hexdigest())

    def test_empty_and_large_files(self):
        for data in (b"", b"x" * 200_000):
            self.file.write_bytes(data)
            self.assertEqual(hash_file(self.file), hashlib.sha256(data).hexdigest())

    def test_folder_is_rejected(self):
        with self.assertRaises(ValueError):
            hash_file(self.root)

    def test_unchanged(self):
        checker.create_baseline(self.db, [self.file])
        self.assertEqual(self.status(), checker.UNCHANGED)

    def test_modified_same_size(self):
        checker.create_baseline(self.db, [self.file])
        self.file.write_bytes(b"jello")
        self.assertEqual(self.status(), checker.MODIFIED)
        # Verifying twice must not accept the change.
        self.assertEqual(self.status(), checker.MODIFIED)

    def test_missing(self):
        checker.create_baseline(self.db, [self.file])
        self.file.unlink()
        self.assertEqual(self.status(), checker.MISSING)

    def test_replaced_by_folder_is_error(self):
        checker.create_baseline(self.db, [self.file])
        self.file.unlink()
        self.file.mkdir()
        self.assertEqual(self.status(), checker.ERROR)

    def test_bad_file_does_not_stop_others(self):
        saved, errors = checker.create_baseline(self.db, [self.root / "no", self.file])
        self.assertEqual((len(saved), len(errors)), (1, 1))

    def test_resave_and_remove(self):
        checker.create_baseline(self.db, [self.file, self.file])
        self.assertEqual(len(self.db.all_records()), 1)
        self.db.remove(str(self.file))
        self.assertEqual(self.db.all_records(), [])

    def test_quote_in_filename(self):
        odd = self.root / "it's; DROP TABLE files.txt"
        odd.write_bytes(b"1")
        checker.create_baseline(self.db, [odd])
        self.assertEqual(self.status(), checker.UNCHANGED)

    def test_input_validation(self):
        self.assertEqual(clean_input('  "a b.txt" '), "a b.txt")
        files, errors = expand_paths(["", "nope", str(self.root)],
                                     exclude=[self.db.db_path])
        self.assertEqual(files, [self.file])
        self.assertEqual(len(errors), 2)


if __name__ == "__main__":
    unittest.main()
