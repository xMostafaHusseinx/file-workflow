import io
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import backup
import clean
import cli
import organize


def write(path, content="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)


def run_cli(*argv):
    out = io.StringIO()
    with redirect_stdout(out):
        code = cli.main(list(argv))
    return code, out.getvalue()


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def p(self, *parts):
        return os.path.join(self.dir, *parts)


class TestOrganize(TempDirCase):
    def test_categories(self):
        self.assertEqual(organize.category_for("photo.JPG"), "Images")
        self.assertEqual(organize.category_for("notes.txt"), "Documents")
        self.assertEqual(organize.category_for("main.py"), "Code")
        self.assertEqual(organize.category_for("mystery.xyz"), "Other")
        self.assertEqual(organize.category_for("README"), "Other")

    def test_preview_moves_nothing(self):
        write(self.p("a.png"))
        code, out = run_cli("organize", self.dir)
        self.assertEqual(code, 0)
        self.assertIn("would move", out)
        self.assertTrue(os.path.exists(self.p("a.png")))

    def test_apply_moves_files(self):
        write(self.p("a.png"))
        write(self.p("b.pdf"))
        run_cli("organize", self.dir, "--apply")
        self.assertTrue(os.path.exists(self.p("Images", "a.png")))
        self.assertTrue(os.path.exists(self.p("Documents", "b.pdf")))
        self.assertFalse(os.path.exists(self.p("a.png")))

    def test_name_collisions_never_overwrite(self):
        write(self.p("Images", "a.png"), "old")
        write(self.p("a.png"), "new")
        run_cli("organize", self.dir, "--apply")
        with open(self.p("Images", "a.png")) as f:
            self.assertEqual(f.read(), "old")
        self.assertTrue(os.path.exists(self.p("Images", "a_1.png")))

    def test_hidden_files_and_folders_are_left_alone(self):
        write(self.p(".hidden.png"))
        os.makedirs(self.p("subfolder"))
        self.assertEqual(organize.plan_organize(self.dir), [])


class TestBackup(TempDirCase):
    def test_first_run_copies_everything_second_run_copies_nothing(self):
        write(self.p("src", "a.txt"), "hello")
        write(self.p("src", "sub", "b.txt"), "world")
        first = backup.backup(self.p("src"), self.p("bak"))
        self.assertEqual(sorted(first["copied"]), ["a.txt", "sub/b.txt"])
        second = backup.backup(self.p("src"), self.p("bak"))
        self.assertEqual((second["copied"], len(second["skipped"])), ([], 2))

    def test_changed_file_is_copied_again(self):
        write(self.p("src", "a.txt"), "v1")
        backup.backup(self.p("src"), self.p("bak"))
        write(self.p("src", "a.txt"), "v2 is longer")
        result = backup.backup(self.p("src"), self.p("bak"))
        self.assertEqual(result["copied"], ["a.txt"])

    def test_verify_ok_missing_and_corrupted(self):
        write(self.p("src", "a.txt"), "aaa")
        write(self.p("src", "b.txt"), "bbb")
        write(self.p("src", "c.txt"), "ccc")
        backup.backup(self.p("src"), self.p("bak"))
        self.assertEqual(run_cli("verify", self.p("bak"))[0], 0)

        write(self.p("bak", "files", "b.txt"), "tampered")
        os.remove(self.p("bak", "files", "c.txt"))
        report = backup.verify(self.p("bak"))
        self.assertEqual((report["ok"], report["corrupted"], report["missing"]), (["a.txt"], ["b.txt"], ["c.txt"]))

        code, out = run_cli("verify", self.p("bak"))
        self.assertEqual(code, 1)
        self.assertIn("CORRUPTED: b.txt", out)

    def test_destination_inside_source_is_refused(self):
        write(self.p("src", "a.txt"))
        with self.assertRaises(ValueError):
            backup.backup(self.p("src"), self.p("src", "backup"))


class TestClean(TempDirCase):
    def make_old(self, path, days):
        write(path)
        stamp = time.time() - days * 86400
        os.utime(path, (stamp, stamp))

    def test_only_old_matching_files_are_found(self):
        self.make_old(self.p("old.log"), 40)
        self.make_old(self.p("old.txt"), 40)
        self.make_old(self.p("new.log"), 1)
        found = clean.find_old_files(self.dir, 30, "*.log")
        self.assertEqual([os.path.basename(f) for f in found], ["old.log"])

    def test_preview_does_not_delete_and_apply_does(self):
        self.make_old(self.p("old.log"), 40)
        run_cli("clean", self.dir, "--older-than", "30")
        self.assertTrue(os.path.exists(self.p("old.log")))
        run_cli("clean", self.dir, "--older-than", "30", "--apply")
        self.assertFalse(os.path.exists(self.p("old.log")))

    def test_negative_days_rejected(self):
        with self.assertRaises(ValueError):
            clean.find_old_files(self.dir, -1)


class TestSafety(TempDirCase):
    def test_missing_folder_and_root_are_refused(self):
        with self.assertRaises(SystemExit):
            run_cli("organize", self.p("does-not-exist"))
        with self.assertRaises(SystemExit):
            cli.require_folder(os.path.abspath(os.sep))


if __name__ == "__main__":
    unittest.main()
