import os
import shutil
import stat
import tempfile
import unittest
import zipfile
from datetime import datetime
from unittest.mock import patch

from updater import Updater


class TestUpdaterRollback(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.target_dir = os.path.join(self.temp_dir.name, "app")
        os.makedirs(self.target_dir, exist_ok=True)

        # Original files
        with open(os.path.join(self.target_dir, "file1.txt"), "w") as f:
            f.write("original 1")
        with open(os.path.join(self.target_dir, "config.json"), "w") as f:
            f.write("config unchanged")

        # Zip source files
        self.zip_source_dir = os.path.join(self.temp_dir.name, "zip_src")
        os.makedirs(self.zip_source_dir, exist_ok=True)
        with open(os.path.join(self.zip_source_dir, "file1.txt"), "w") as f:
            f.write("updated 1")
        with open(os.path.join(self.zip_source_dir, "file2.txt"), "w") as f:
            f.write("updated 2")

        # Create zip archive
        self.zip_path = os.path.join(self.temp_dir.name, "update.zip")
        with zipfile.ZipFile(self.zip_path, "w") as zf:
            zf.write(os.path.join(self.zip_source_dir, "file1.txt"), "file1.txt")
            zf.write(os.path.join(self.zip_source_dir, "file2.txt"), "file2.txt")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_apply_update_failure_triggers_rollback(self):
        logs = []
        updater = Updater(log_callback=lambda msg, level="INFO": logs.append((level, msg)))
        updater.exclude_on_apply = {"config.json"}

        original_copy_over = updater._copy_over
        call_count = {"n": 0}

        def copy_over_with_failure(src, dst):
            call_count["n"] += 1
            if call_count["n"] == 1:
                src_file1 = os.path.join(src, "file1.txt")
                dst_file1 = os.path.join(dst, "file1.txt")
                if os.path.exists(src_file1):
                    shutil.copy2(src_file1, dst_file1)
                raise OSError("Simulated disk error during copy")
            return original_copy_over(src, dst)

        with patch.object(updater, "_copy_over", side_effect=copy_over_with_failure):
            with self.assertRaises(RuntimeError) as ctx:
                updater.apply_update_from_zip(self.zip_path, self.target_dir)

            self.assertIn("Guncelleme uygulanamadi", str(ctx.exception))

        self.assertEqual(call_count["n"], 2)
        self.assertFalse(any(lvl == "CRITICAL" for lvl, _ in logs))

        with open(os.path.join(self.target_dir, "file1.txt"), "r") as f:
            self.assertEqual(f.read(), "original 1")

        with open(os.path.join(self.target_dir, "config.json"), "r") as f:
            self.assertEqual(f.read(), "config unchanged")

        self.assertFalse(os.path.exists(os.path.join(self.target_dir, "file2.txt")))

    def test_zip_rejects_symlink_entries(self):
        sym_zip = os.path.join(self.temp_dir.name, "symlink.zip")
        with zipfile.ZipFile(sym_zip, "w") as zf:
            info = zipfile.ZipInfo("evil_link")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            zf.writestr(info, "/etc/passwd")

        updater = Updater()
        with self.assertRaises(RuntimeError) as ctx:
            updater.apply_update_from_zip(sym_zip, self.target_dir)
        self.assertIn("symlink", str(ctx.exception).lower())

    def test_zip_rejects_path_traversal_and_subdir_escape(self):
        slip_zip = os.path.join(self.temp_dir.name, "slip.zip")
        with zipfile.ZipFile(slip_zip, "w") as zf:
            zf.writestr("../evil.txt", "pwned")

        updater = Updater()
        with self.assertRaises(RuntimeError):
            updater.apply_update_from_zip(slip_zip, self.target_dir)

        updater.app_subdir_in_zip = "../../etc"
        with self.assertRaises(RuntimeError):
            updater.apply_update_from_zip(self.zip_path, self.target_dir)


if __name__ == "__main__":
    unittest.main()
