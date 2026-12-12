"""Black-box tests: every case drives the real script against a real git repo."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map")
# Keep the developer's own git config (signing, global ignores, hooks) out.
ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.invalid",
}
ENV.pop("CLAUDE_PROJECT_DIR", None)


class MapTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.realpath(tmp.name)
        self.git("init", "-q", "-b", "main")
        self.write("src/a.py", "a = 1\n")
        self.write("src/b.py", "b = 1\n")
        self.commit("first")
        self.assertEqual(self.map("init").returncode, 0)

    def git(self, *args, check=True):
        return subprocess.run(
            ["git", *args], cwd=self.root, env=ENV, check=check, capture_output=True, text=True
        )

    def map(self, *args, stdin="", cwd=None, env=ENV):
        return subprocess.run(
            [sys.executable, SCRIPT, *args],
            cwd=cwd or self.root, env=env, input=stdin, capture_output=True, text=True,
        )

    def write(self, path, text, mode="w"):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, mode, newline="") as handle:
            handle.write(text)

    def read(self, path):
        with open(os.path.join(self.root, path), newline="") as handle:
            return handle.read()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def block(self, *rows):
        """Write map/core.md with these rows and make MAP.md point at it."""
        self.write("map/core.md", "# Core\n\n" + "".join(row + "\n" for row in rows))
        if "(map/core.md)" not in self.read("MAP.md"):
            self.write("MAP.md", "- [map/core.md](map/core.md): core\n", mode="a")

    def finding(self, kind, subject, *flags):
        """The check line for this kind and subject, or None."""
        for line in self.map("check", "--all", *flags).stdout.splitlines():
            parts = line.split()
            if len(parts) > 1 and parts[0] == kind and parts[1] == subject:
                return line
        return None

    def listed(self, path):
        """The path@hash that diff prints for this changed or new file."""
        for line in self.map("diff", path).stdout.splitlines():
            parts = line.split()
            if len(parts) > 1 and parts[0] in ("changed", "new") and parts[1].partition("@")[0] == path:
                return parts[1]
        self.fail("diff printed no path@hash for %s" % path)

    def test_only_files_with_a_row_are_tracked(self):
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

        self.block("- `src/a.py`: holds a")
        self.assertIn("map/core.md:3", self.finding("new", "src/a.py"))
        self.assertEqual(self.map("stamp", self.listed("src/a.py")).returncode, 0)

        # b.py and c.py have no row, so nothing about them can go stale.
        self.write("src/b.py", "b = 2\n")
        self.write("src/c.py", "c = 1\n")
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")
        refused = self.map("stamp", "src/b.py")
        self.assertEqual(refused.returncode, 2)
        self.assertIn("src/b.py", refused.stderr)

    def test_init_never_overwrites(self):
        self.write("MAP.md", "mine\n")
        self.assertEqual(self.map("init").returncode, 0)
        self.assertEqual(self.read("MAP.md"), "mine\n")

    def test_init_brings_the_rules_between_its_markers_up_to_date(self):
        current = self.read("MAP.md")
        begin = current.index("<!-- map:rules:begin")
        end = current.index("<!-- map:rules:end -->")
        # What an older script wrote, in a map its author has since filled in.
        old = (
            "# Mine\n\nAbout the project.\n\n"
            + current[begin:current.index("\n", begin)]
            + "\nrules from an older script\n"
            + current[end:]
            + "\n- [map/core.md](map/core.md): core\n"
        )
        self.write("MAP.md", old)

        result = self.map("init")
        self.assertEqual(result.returncode, 0)
        self.assertIn("MAP.md", result.stdout)
        updated = self.read("MAP.md")
        self.assertNotIn("rules from an older script", updated)
        self.assertIn(current[begin:end], updated)
        self.assertTrue(updated.startswith("# Mine\n\nAbout the project.\n\n"))
        self.assertTrue(updated.endswith("\n- [map/core.md](map/core.md): core\n"))

        # Nothing left to do, so nothing is written the second time.
        self.assertEqual(self.map("init").stdout.strip(), "map: already initialised")
        self.assertEqual(self.read("MAP.md"), updated)

    def test_init_refuses_when_a_file_named_map_is_in_the_way(self):
        shutil.rmtree(os.path.join(self.root, "map"))
        os.remove(os.path.join(self.root, "MAP.md"))
        self.write("map", "#!/bin/sh\n")

        result = self.map("init")
        self.assertEqual(result.returncode, 2)
        self.assertIn("scripts/map", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        # Nothing is left half-created for the next command to trip over.
        self.assertFalse(os.path.exists(os.path.join(self.root, "MAP.md")))

    def test_uncommitted_edit_is_changed_and_points_at_its_row(self):
        self.block("- `src/a.py`: holds a")
        self.assertEqual(self.map("stamp", "src").returncode, 0)
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

        self.write("src/a.py", "a = 2\n")
        result = self.map("check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("map/core.md:3", self.finding("changed", "src/a.py"))
        self.assertIsNone(self.finding("changed", "src/b.py"))

        self.assertEqual(self.map("stamp", self.listed("src/a.py")).returncode, 0)
        self.assertEqual(self.map("check").returncode, 0)

    def test_rewriting_history_does_not_make_rows_stale(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        self.commit("map")
        self.git("commit", "-q", "--amend", "-m", "reworded")
        self.git("checkout", "-q", "-b", "other")
        self.assertEqual(self.map("check").returncode, 0)

    def test_deleted_file_needs_only_its_row_removed(self):
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b")
        self.map("stamp", ".")
        os.remove(os.path.join(self.root, "src/b.py"))
        self.assertIsNotNone(self.finding("orphan", "map/core.md:4"))

        self.block("- `src/a.py`: holds a")
        self.assertEqual(self.map("check").returncode, 0)

        # The entry left behind goes with the next stamp, whatever that is for.
        self.assertIn("\tsrc/b.py\n", self.read("map/lock.tsv"))
        self.assertIn("dropped 1", self.map("stamp", "src").stdout)
        self.assertNotIn("src/b.py", self.read("map/lock.tsv"))

    def test_row_must_point_at_a_file_git_tracks_or_would_track(self):
        self.write(".gitignore", "build/\n")
        self.write("build/out.js", "x\n")
        self.write("src/untracked.py", "u = 1\n")
        self.block(
            "- `build/out.js`: generated",
            "- `src/untracked.py`: not added yet",
            "- `src/gone.py`: never existed",
        )
        self.assertIsNotNone(self.finding("orphan", "map/core.md:3"))
        self.assertIsNotNone(self.finding("new", "src/untracked.py"))
        self.assertIsNotNone(self.finding("orphan", "map/core.md:5"))

    def test_the_maps_own_files_cannot_have_rows(self):
        self.block("- `MAP.md`: the overview", "- `map/core.md`: this block", "- `src/a.py`: holds a")
        self.assertIsNotNone(self.finding("orphan", "map/core.md:3"))
        self.assertIsNotNone(self.finding("orphan", "map/core.md:4"))
        self.assertIsNotNone(self.finding("new", "src/a.py"))

    def test_malformed_rows_are_reported(self):
        self.block("- `src/a.py`: holds a", "- `src/b.py` holds b")
        self.map("stamp", ".")
        self.assertEqual(self.map("check").returncode, 1)
        self.assertIsNotNone(self.finding("malformed", "map/core.md:4"))

    def test_a_file_may_have_a_row_for_each_claim(self):
        self.block(
            "- `src/a.py`: holds a",
            "- `src/a.py`, `src/b.py`: a relies on b",
            "- `src/a.py`: a is read once at start-up",
        )
        self.assertEqual(self.map("stamp", ".").returncode, 0)
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

        # Only the claim that rests on b.py has to be looked at again.
        self.write("src/b.py", "b = 2\n")
        self.assertTrue(self.finding("changed", "src/b.py").endswith("[map/core.md:4]"))
        self.assertIsNone(self.finding("changed", "src/a.py"))

        # A change to a.py puts every one of its rows in doubt, and diff shows them all.
        self.write("src/a.py", "a = 2\n")
        self.assertTrue(
            self.finding("changed", "src/a.py").endswith("[map/core.md:3, map/core.md:4, map/core.md:5]")
        )
        shown = self.map("diff", "src/a.py").stdout
        for row in ("holds a", "a relies on b", "a is read once at start-up"):
            self.assertIn(row, shown)

    def test_a_row_in_another_list_style_is_malformed_not_skipped(self):
        # Skipped in silence, each would leave its file untracked and check clean.
        self.block(
            "* `src/a.py`: starred",
            "1. `src/b.py`: numbered",
            "  - `src/a.py`: indented",
            "-\t`src/b.py`: tabbed",
        )
        self.assertEqual(self.map("check").returncode, 1)
        for number in (3, 4, 5, 6):
            self.assertIsNotNone(self.finding("malformed", "map/core.md:%d" % number), number)

    def test_a_row_goes_stale_with_any_file_it_names(self):
        self.write("src/c.py", "c = 1\n")
        self.block("- `src/a.py`, `src/b.py`: a relies on b", "- `src/b.py`: holds b")
        # c.py is named by nothing, so it stays out of sight as before.
        self.assertIsNone(self.finding("new", "src/c.py"))
        self.assertEqual(self.map("stamp", "src").returncode, 0)
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

        # a.py has not moved, but what its row says about b.py may no longer hold.
        self.write("src/b.py", "b = 2\n")
        self.assertIsNone(self.finding("changed", "src/a.py"))
        listed = self.finding("changed", "src/b.py")
        # b.py's own row leads, then the row that rests on it.
        self.assertIn("[map/core.md:4, map/core.md:3]", listed)

        self.assertEqual(self.map("stamp", self.listed("src/b.py")).returncode, 0)
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

    def test_a_file_named_only_by_another_files_row_is_tracked(self):
        self.block("- `src/a.py`, `src/b.py`, `src/gone.py`: a relies on b and on gone")
        self.assertIn("map/core.md:3", self.finding("new", "src/b.py"))
        orphan = self.finding("orphan", "map/core.md:3")
        self.assertIn("src/gone.py", orphan)

        self.block("- `src/a.py`, `src/b.py`: a relies on b")
        self.map("stamp", ".")
        self.write("src/b.py", "b = 2\n")
        self.assertIn("map/core.md:3", self.finding("changed", "src/b.py"))

    def test_a_list_of_files_in_any_other_shape_is_malformed(self):
        self.block(
            "- `src/a.py` and `src/b.py`: joined by a word",
            "- `src/a.py`,`src/b.py`: no space after the comma",
            "- `src/a.py`, src/b.py: second path not quoted",
        )
        for number in (3, 4, 5):
            self.assertIsNotNone(self.finding("malformed", "map/core.md:%d" % number), number)

    def invariants(self, *items):
        """Put these list items in MAP.md's Invariants section."""
        text = self.read("MAP.md")
        start = text.index("## Invariants\n") + len("## Invariants\n")
        self.write("MAP.md", text[:start] + "\n" + "".join(item + "\n" for item in items) + "\n" + text[text.index("## Blocks"):])

    def test_an_invariant_that_opens_with_files_goes_stale_with_them(self):
        self.invariants(
            "- `src/a.py`, `src/b.py`: a and b agree on the value,",
            "  whatever else changes.",
            "- No file is named here, so nothing tracks this one.",
        )
        place = "MAP.md:%d" % (self.read("MAP.md").split("\n").index("- `src/a.py`, `src/b.py`: a and b agree on the value,") + 1)
        self.assertIn(place, self.finding("new", "src/a.py"))
        self.assertEqual(self.map("stamp", "src").returncode, 0)
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

        self.write("src/b.py", "b = 2\n")
        self.assertIn(place, self.finding("changed", "src/b.py"))
        # diff shows the whole invariant, not only the line it opens on.
        shown = self.map("diff", "src/b.py").stdout
        self.assertIn("a and b agree on the value,\n  whatever else changes.\n", shown)
        self.assertIn("-b = 1\n+b = 2\n", shown)

        # Any number of invariants may name a file that also has a row.
        self.invariants("- `src/b.py`: one rule", "- `src/b.py`: another rule")
        self.block("- `src/b.py`: holds b")
        listed = self.finding("changed", "src/b.py")
        self.assertIn("map/core.md:3", listed)
        self.assertEqual(listed.count("MAP.md:"), 2)

    def test_only_the_invariants_section_of_the_map_is_read_for_rows(self):
        # The rules show a row as an example, and a list elsewhere in MAP.md
        # may open with a code span for reasons of its own.
        self.write("MAP.md", "\n## Notes\n\n- `src/a.py`: not an invariant\n* `src/b.py`: nor is this\n", mode="a")
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

        # Inside the section a near miss is reported, as it is in a block file.
        self.invariants("* `src/a.py`: starred", "### Sub-heading", "- `src/b.py`: still inside the section")
        lines = self.read("MAP.md").split("\n")
        self.assertIsNotNone(self.finding("malformed", "MAP.md:%d" % (lines.index("* `src/a.py`: starred") + 1)))
        self.assertIsNotNone(self.finding("new", "src/b.py"))
        self.assertIsNone(self.finding("new", "src/a.py"))

    def test_block_file_must_be_reachable_from_the_map(self):
        self.write("map/lost.md", "# Lost\n")
        self.assertIsNotNone(self.finding("unlinked", "map/lost.md"))
        os.remove(os.path.join(self.root, "map/lost.md"))

        self.write("MAP.md", "- [map/gone.md](map/gone.md): gone\n", mode="a")
        self.assertIn("map/gone.md", self.finding("dangling", "MAP.md"))

    def test_a_longer_path_is_not_a_link_to_a_block_file(self):
        self.write("MAP.md", "See docs/map/intro.md and https://example.invalid/map/x.md.\n", mode="a")
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

        self.write("map/core.md", "# Core\n")
        self.write("MAP.md", "- [core](./map/core.md)\n", mode="a")
        self.assertEqual(self.map("check").stdout.strip(), "map: clean")

    def test_cached_check_judges_what_is_staged(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        self.commit("map")

        # An edit that stays out of the commit is not the commit's problem.
        self.write("src/a.py", "a = 2\n")
        self.assertEqual(self.map("check").returncode, 1)
        self.assertEqual(self.map("check", "--cached").stdout.strip(), "map: clean")

        self.git("add", "src/a.py")
        self.assertIsNotNone(self.finding("changed", "src/a.py", "--cached"))

        # Stamped, but the stamp is still only in the working tree: the commit
        # would carry the new a.py beside the old lock.
        self.map("stamp", self.listed("src/a.py"))
        self.assertEqual(self.map("check").returncode, 0)
        stale = self.map("check", "--cached")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("git add", stale.stdout)

        self.git("add", "map/lock.tsv")
        self.assertEqual(self.map("check", "--cached").returncode, 0)

    def test_cached_check_wants_the_map_and_the_files_it_names_staged(self):
        self.write("src/fresh.py", "f = 1\n")
        self.block("- `src/a.py`: holds a", "- `src/fresh.py`: not added yet")
        self.map("stamp", ".")
        self.assertEqual(self.map("check").returncode, 0)

        unstaged = self.map("check", "--cached")
        self.assertEqual(unstaged.returncode, 2)
        self.assertIn("git add MAP.md map", unstaged.stderr)

        self.git("add", "MAP.md", "map")
        self.assertIn("not staged", self.finding("orphan", "map/core.md:4", "--cached"))
        self.git("add", "src/fresh.py")
        self.assertEqual(self.map("check", "--cached").returncode, 0)

    def test_cached_check_as_a_pre_commit_hook_sees_the_commit_being_made(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        self.commit("map")
        hook = os.path.join(self.root, ".git", "hooks", "pre-commit")
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, "w") as handle:
            handle.write('#!/bin/sh\nexec "%s" "%s" check --cached\n' % (sys.executable, SCRIPT))
        os.chmod(hook, 0o755)

        # a.py is edited but left out, so a commit of b.py alone goes through.
        self.write("src/a.py", "a = 2\n")
        self.write("src/b.py", "b = 2\n")
        self.git("add", "src/b.py")
        self.assertEqual(self.git("commit", "-qm", "b only", check=False).returncode, 0)

        # `commit -a` builds the commit in an index of its own, which is the
        # one the hook has to read: the usual index still holds the old a.py.
        blocked = self.git("commit", "-qam", "a without its stamp", check=False)
        self.assertEqual(blocked.returncode, 1)
        self.assertIn("src/a.py", blocked.stdout + blocked.stderr)

        self.map("stamp", self.listed("src/a.py"))
        self.assertEqual(self.git("commit", "-qam", "a with its stamp", check=False).returncode, 0)
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_line_ending_conversion_is_not_a_change(self):
        self.write(".gitattributes", "* text=auto\n")
        self.commit("attributes")
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        self.write("src/a.py", "a = 1\r\n")
        self.assertEqual(self.map("check").returncode, 0)

    def test_union_merge_keeps_both_branches_stamps(self):
        self.write(".gitattributes", "map/lock.tsv merge=union\n")
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b")
        self.map("stamp", ".")
        self.commit("map")

        self.git("checkout", "-q", "-b", "side")
        self.write("src/a.py", "a = 2\n")
        self.map("stamp", self.listed("src/a.py"))
        self.commit("side changes a")

        self.git("checkout", "-q", "main")
        self.write("src/b.py", "b = 2\n")
        self.map("stamp", self.listed("src/b.py"))
        self.commit("main changes b")

        merge = self.git("merge", "-q", "--no-edit", "side", check=False)
        self.assertEqual(merge.returncode, 0, merge.stdout + merge.stderr)
        self.assertEqual(self.map("check").returncode, 0)

        # The merge left the losing hash for a.py beside the winning one; the
        # next stamp must drop it so reverting to the old content shows up.
        self.assertEqual(self.read("map/lock.tsv").count("\tsrc/a.py\n"), 2)
        self.map("stamp", "src/b.py")
        self.assertEqual(self.read("map/lock.tsv").count("\tsrc/a.py\n"), 1)
        self.write("src/a.py", "a = 1\n")
        self.assertIsNotNone(self.finding("changed", "src/a.py"))

    def test_conflict_markers_in_the_lock_fail_loudly(self):
        self.write("map/lock.tsv", "<<<<<<< HEAD\n")
        result = self.map("check")
        self.assertEqual(result.returncode, 2)
        self.assertIn("map/lock.tsv:1", result.stderr)

    def test_stamp_rejects_a_path_that_matches_nothing(self):
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b")
        self.map("stamp", self.listed("src/a.py"))
        before = self.read("map/lock.tsv")
        result = self.map("stamp", self.listed("src/b.py"), "src/typo.py")
        self.assertEqual(result.returncode, 2)
        self.assertIn("src/typo.py", result.stderr)
        self.assertEqual(self.read("map/lock.tsv"), before)

    def test_check_gives_no_hash_so_that_a_stamp_has_to_follow_a_diff(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        self.write("src/a.py", "a = 2\n")
        digest = self.git("hash-object", "src/a.py").stdout[:12]

        check = self.map("check")
        self.assertEqual(check.returncode, 1)
        self.assertNotIn(digest, check.stdout)
        # What it does give is the command that shows the rows and the change.
        self.assertIn(" diff src/a.py", check.stdout)
        # A stop hook hands Claude the same list, and must not hand it the hash either.
        stop = self.map("hook", stdin=json.dumps({"hook_event_name": "Stop", "cwd": self.root}))
        self.assertEqual(stop.returncode, 2)
        self.assertIn("src/a.py", stop.stderr)
        self.assertNotIn(digest, stop.stderr)

        shown = self.map("diff", "src/a.py").stdout
        self.assertIn("src/a.py@" + digest, shown)
        self.assertEqual(self.map("stamp", "src/a.py@" + digest).returncode, 0)
        self.assertEqual(self.map("check").returncode, 0)

    def test_stamp_refuses_a_file_that_changed_after_diff_showed_it(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        self.write("src/a.py", "a = 2\n")
        seen = self.listed("src/a.py")
        before = self.read("map/lock.tsv")

        self.write("src/a.py", "a = 3\n")
        result = self.map("stamp", seen)
        self.assertEqual(result.returncode, 2)
        self.assertIn("src/a.py", result.stderr)
        self.assertEqual(self.read("map/lock.tsv"), before)

        current = self.listed("src/a.py")
        self.assertNotEqual(current, seen)
        self.assertEqual(self.map("stamp", current).returncode, 0)
        self.assertEqual(self.map("check").returncode, 0)

    def test_stamp_refuses_a_single_file_given_without_its_hash(self):
        self.block("- `src/a.py`: holds a")
        seen = self.listed("src/a.py")
        result = self.map("stamp", "src/a.py")
        self.assertEqual(result.returncode, 2)
        self.assertIn("src/a.py", result.stderr)
        # Handing the hash over here would let a file be stamped without its diff.
        self.assertNotIn(seen.rpartition("@")[2], result.stderr)
        self.assertEqual(self.read("map/lock.tsv"), "")

        # A directory has no hash to give, and an unchanged file needs none.
        self.assertEqual(self.map("stamp", "src").returncode, 0)
        self.assertEqual(self.map("stamp", "src/a.py").returncode, 0)

        self.write("src/a.py", "a = 2\n")
        self.assertEqual(self.map("stamp", "src/a.py").returncode, 2)
        self.assertEqual(self.map("stamp", self.listed("src/a.py")).returncode, 0)
        self.assertEqual(self.map("check").returncode, 0)

    def test_stamping_a_directory_refuses_a_file_changed_under_its_row(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", "src")
        self.write("src/a.py", "a = 2\n")
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b")
        seen = self.listed("src/a.py")
        before = self.read("map/lock.tsv")

        result = self.map("stamp", "src")
        self.assertEqual(result.returncode, 2)
        self.assertIn("src/a.py", result.stderr)
        self.assertNotIn(seen.rpartition("@")[2], result.stderr)
        self.assertEqual(self.read("map/lock.tsv"), before)

        # Once a.py is stamped by its hash, the directory brings in b.py's new row.
        self.assertEqual(self.map("stamp", seen).returncode, 0)
        self.assertEqual(self.map("stamp", "src").returncode, 0)
        self.assertEqual(self.map("check").returncode, 0)

    def test_diff_shows_a_row_beside_what_changed_since_its_stamp(self):
        # A name git would read as pathspec magic has to reach it as plain text.
        magic = ":(top)m.py"
        self.write(magic, "m = 1\n")
        self.write("src/a.py", "a = 1\nkept = True\n")
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b", "- `%s`: odd name" % magic)
        self.map("stamp", ".")
        # The stamped a.py was never committed or added: stamp has to keep it.
        self.write("src/a.py", "a = 2\nkept = True\n")
        self.write(magic, "m = 2\n")
        seen = "src/a.py@" + self.git("hash-object", "src/a.py").stdout[:12]

        result = self.map("diff", ".")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("- `src/a.py`: holds a\n", result.stdout)
        self.assertIn("-a = 1\n+a = 2\n kept = True\n", result.stdout)
        self.assertIn("-m = 1\n+m = 2\n", result.stdout)
        # b.py still matches its stamp, so there is nothing to show for it.
        self.assertNotIn("src/b.py", result.stdout)

        # The file is printed the way stamp takes it, so the stamp can follow the diff.
        self.assertIn(seen, result.stdout)
        self.assertEqual(self.map("stamp", seen).returncode, 0)
        after = self.map("diff", "src/a.py")
        self.assertEqual(after.returncode, 0)
        self.assertNotIn("holds a", after.stdout)

    def test_diff_says_so_when_there_is_nothing_to_compare_with(self):
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b")
        fresh = self.map("diff", "src/a.py")
        self.assertEqual(fresh.returncode, 0)
        self.assertIn("- `src/a.py`: holds a\n", fresh.stdout)
        self.assertIn("never stamped", fresh.stdout)

        # A stamp made in another clone, whose content never reached this one.
        self.write("map/lock.tsv", "0123456789ab\tsrc/b.py\n")
        lost = self.map("diff", "src/b.py")
        self.assertEqual(lost.returncode, 0)
        self.assertIn("0123456789ab", lost.stdout)
        self.assertIn("re-read the file", lost.stdout)

        unknown = self.map("diff", "src/none.py")
        self.assertEqual(unknown.returncode, 2)
        self.assertIn("src/none.py", unknown.stderr)

    def test_stamp_accepts_relative_and_absolute_paths_from_a_subdirectory(self):
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b")
        src = os.path.join(self.root, "src")
        hash_a = self.listed("src/a.py").rpartition("@")[2]
        hash_b = self.listed("src/b.py").rpartition("@")[2]
        self.assertEqual(self.map("stamp", "a.py@" + hash_a, cwd=src).returncode, 0)
        self.assertEqual(self.map("stamp", os.path.join(src, "b.py@" + hash_b), cwd=src).returncode, 0)
        self.assertEqual(self.map("check").returncode, 0)

    def test_diff_and_stamp_accept_a_path_as_check_lists_it_from_a_subdirectory(self):
        self.block("- `src/a.py`: holds a")
        src = os.path.join(self.root, "src")
        # check names files from the repository root wherever it runs, and an
        # agent pastes that into diff, and what diff prints into stamp,
        # without leaving the directory it is in.
        self.assertIn(" src/a.py ", self.map("check", cwd=src).stdout)
        listed = self.listed("src/a.py")
        self.assertIn(listed, self.map("diff", "src/a.py", cwd=src).stdout)
        self.assertEqual(self.map("stamp", listed, cwd=src).returncode, 0)
        self.assertEqual(self.map("check").returncode, 0)

    def test_hook_blocks_until_clean_but_never_twice_in_a_row(self):
        self.block("- `src/a.py`: holds a")
        stale = self.map("hook", stdin="{}")
        self.assertEqual(stale.returncode, 2)
        self.assertIn("src/a.py", stale.stderr)
        self.assertEqual(self.map("hook", stdin='{"stop_hook_active": true}').returncode, 0)

        self.map("stamp", ".")
        self.assertEqual(self.map("hook", stdin="{}").returncode, 0)

    def pre_tool(self, path, tool="Edit", tool_input=None, **fields):
        """Run the hook as Claude Code does before a tool call on this file."""
        payload = {
            "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": {"file_path": path, **(tool_input or {})}, **fields,
        }
        return self.map("hook", stdin=json.dumps(payload))

    def context(self, result):
        """What the hook handed Claude, or "" when it said nothing."""
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"] if result.stdout else ""

    def test_hook_shows_the_row_of_the_file_a_tool_call_names(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        target = os.path.join(self.root, "src/a.py")

        fresh = self.pre_tool(target)
        self.assertEqual(fresh.returncode, 0)
        output = json.loads(fresh.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PreToolUse")
        self.assertNotIn("permissionDecision", output)
        # Nothing to warn about, so only where the row is and the row itself.
        self.assertEqual(
            output["additionalContext"], "Map row for this file (map/core.md:3):\n- `src/a.py`: holds a"
        )

        # A stale map blocks a stop, but must never block the tool call.
        self.write("src/a.py", "a = 2\n")
        stale = self.pre_tool(target)
        self.assertEqual(stale.returncode, 0)
        context = json.loads(stale.stdout)["hookSpecificOutput"]["additionalContext"]
        # The row is still shown, but the caveat has to reach Claude before it.
        self.assertLess(context.index("Stale"), context.index("- `src/a.py`: holds a"))

    def test_hook_does_not_call_a_never_stamped_row_changed(self):
        self.block("- `src/a.py`: holds a")
        shown = self.pre_tool(os.path.join(self.root, "src/a.py"))
        self.assertEqual(shown.returncode, 0)
        context = json.loads(shown.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertLess(context.index("no stamp is recorded"), context.index("- `src/a.py`: holds a"))
        self.assertNotIn("changed", context)

    def test_hook_shows_all_the_rows_of_a_file_that_has_several(self):
        self.block("- `src/a.py`: first", "- `src/b.py`, `src/a.py`: b relies on a", "- `src/a.py`: second")
        self.map("stamp", ".")

        # The file's own rows come first, in the order they are written.
        shown = self.pre_tool(os.path.join(self.root, "src/a.py"))
        context = json.loads(shown.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(context, "\n".join((
            "Map row for this file (map/core.md:3):",
            "- `src/a.py`: first",
            "Map row for this file (map/core.md:5):",
            "- `src/a.py`: second",
            "Map row that also names this file (map/core.md:4):",
            "- `src/b.py`, `src/a.py`: b relies on a",
        )))

        # b.py is named by one row only, so a.py's others are not its business.
        single = self.pre_tool(os.path.join(self.root, "src/b.py"))
        context = json.loads(single.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(
            context, "Map row for this file (map/core.md:4):\n- `src/b.py`, `src/a.py`: b relies on a"
        )

    def test_hook_shows_every_row_that_names_the_file(self):
        self.write("src/c.py", "c = 1\n")
        self.invariants("- `src/b.py`: a rule MAP.md already puts in front of the agent")
        self.block("- `src/a.py`, `src/b.py`: a relies on b", "- `src/b.py`: holds b", "- `src/c.py`: holds c")
        self.map("stamp", ".")

        # Whoever edits b.py is the one who can break what a.py's row says.
        shown = self.pre_tool(os.path.join(self.root, "src/b.py"))
        context = json.loads(shown.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(context, "\n".join((
            "Map row for this file (map/core.md:4):",
            "- `src/b.py`: holds b",
            "Map row that also names this file (map/core.md:3):",
            "- `src/a.py`, `src/b.py`: a relies on b",
        )))

        # A row is as stale as any file it names: a.py itself has not changed.
        self.write("src/b.py", "b = 2\n")
        shown = self.pre_tool(os.path.join(self.root, "src/a.py"))
        context = json.loads(shown.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertTrue(context.startswith("Stale map row for this file (map/core.md:3): `src/b.py`"), context)
        self.assertNotIn("`src/a.py` changed", context)
        self.assertIn("- `src/a.py`, `src/b.py`: a relies on b", context)

        # c.py's row names nothing that changed.
        shown = self.pre_tool(os.path.join(self.root, "src/c.py"))
        context = json.loads(shown.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(context, "Map row for this file (map/core.md:5):\n- `src/c.py`: holds c")

    def test_hook_calls_a_row_an_orphan_whenever_check_does(self):
        self.write("src/gen.py", "g = 1\n")
        self.block(
            "- `src/gen.py`: generated",
            "- `src/b.py`: holds b",
            "- `src/gone.py`: never existed",
            "- `SRC/a.py`: wrong case",
        )
        self.assertEqual(self.map("stamp", ".").returncode, 0)
        # gen.py stays stamped and unchanged; only git's ignore rules turn on it.
        self.write(".gitignore", "src/gen.py\n")
        os.remove(os.path.join(self.root, "src/b.py"))

        # gone.py has no stamp either, and being an orphan has to win. SRC/a.py
        # opens src/a.py where the filesystem ignores case; asked about that
        # one path, git walks the directory as spelled and echoes the spelling.
        for path, where in (
            ("src/gen.py", "map/core.md:3"),
            ("src/b.py", "map/core.md:4"),
            ("src/gone.py", "map/core.md:5"),
            ("SRC/a.py", "map/core.md:6"),
        ):
            self.assertIsNotNone(self.finding("orphan", where), path)
            shown = self.pre_tool(os.path.join(self.root, path))
            self.assertEqual(shown.returncode, 0, path)
            context = json.loads(shown.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertTrue(context.startswith("Orphan map row"), context)
            self.assertIn("- `%s`: " % path, context)

    def test_hook_asks_git_about_exactly_the_file_named(self):
        # Without its own literal magic the hook would hand git this name as
        # magic plus `x.py`, a file that does not exist.
        name = ":(literal)x.py"
        self.write(name, "x = 1\n")
        self.block("- `%s`: reads as pathspec magic" % name)
        self.assertEqual(self.map("stamp", ".").returncode, 0)
        payload = json.dumps({
            "hook_event_name": "PreToolUse", "tool_name": "Read",
            "tool_input": {"file_path": os.path.join(self.root, name)},
        })
        # The variable makes git read every pathspec as plain text, magic included.
        for env in (ENV, {**ENV, "GIT_LITERAL_PATHSPECS": "1"}):
            shown = self.map("hook", stdin=payload, env=env)
            context = json.loads(shown.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertEqual(
                context, "Map row for this file (map/core.md:3):\n- `%s`: reads as pathspec magic" % name
            )

    def test_hook_says_nothing_about_a_file_without_a_row(self):
        self.block("- `src/a.py`: holds a")
        with tempfile.TemporaryDirectory() as elsewhere:
            for path in ("src/b.py", "src/not_written_yet.py", os.path.join(elsewhere, "x.py")):
                result = self.pre_tool(os.path.join(self.root, path))
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""), path)

    def test_hook_reports_a_broken_lock_without_blocking_the_tool_call(self):
        self.block("- `src/a.py`: holds a")
        self.write("map/lock.tsv", "<<<<<<< HEAD\n")
        result = self.pre_tool(os.path.join(self.root, "src/a.py"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("map/lock.tsv:1", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_hook_finds_the_project_from_the_environment_and_ignores_unmapped_repos(self):
        self.block("- `src/a.py`: holds a")
        with tempfile.TemporaryDirectory() as elsewhere:
            env = {**ENV, "CLAUDE_PROJECT_DIR": self.root}
            self.assertEqual(self.map("hook", stdin="{}", cwd=elsewhere, env=env).returncode, 2)
            # Claude having stepped outside the project must not hide its map.
            outside = json.dumps({"cwd": elsewhere})
            self.assertEqual(self.map("hook", stdin=outside, cwd=elsewhere, env=env).returncode, 2)
            self.assertEqual(self.map("hook", stdin="{}", cwd=elsewhere).returncode, 0)

        os.remove(os.path.join(self.root, "MAP.md"))
        self.assertEqual(self.map("hook", stdin="{}").returncode, 0)

    def test_hook_follows_claude_into_a_git_worktree(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        self.commit("map")
        worktree = os.path.join(self.root, "wt")
        self.git("worktree", "add", "-q", "-b", "feature", worktree)
        target = os.path.join(worktree, "src", "a.py")
        with open(target, "w") as handle:
            handle.write("a = 2\n")

        # The variable still names the first checkout, where nothing is stale;
        # only the payload's cwd says that Claude is working in the worktree.
        env = {**ENV, "CLAUDE_PROJECT_DIR": self.root}
        stop = self.map("hook", stdin=json.dumps({"hook_event_name": "Stop", "cwd": worktree}), env=env)
        self.assertEqual(stop.returncode, 2)
        self.assertIn("src/a.py", stop.stderr)

        read = {
            "hook_event_name": "PreToolUse", "cwd": worktree,
            "tool_name": "Read", "tool_input": {"file_path": target},
        }
        shown = self.map("hook", stdin=json.dumps(read), env=env)
        context = json.loads(shown.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("- `src/a.py`: holds a", context)
        self.assertIn("Stale", context)

    def test_hook_gives_a_row_in_full_once_in_a_session(self):
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b")
        self.map("stamp", ".")
        a, b = os.path.join(self.root, "src/a.py"), os.path.join(self.root, "src/b.py")

        first = self.context(self.pre_tool(a, "Read", session_id="one"))
        self.assertIn("- `src/a.py`: holds a", first)
        # The edits that follow a read get the row's place, not the row again.
        again = self.context(self.pre_tool(a, session_id="one"))
        self.assertNotIn("holds a", again)
        self.assertIn("map/core.md:3", again)
        self.assertNotIn("Confirm", again)
        # A row not given yet is not held back by the one that was.
        self.assertIn("- `src/b.py`: holds b", self.context(self.pre_tool(b, session_id="one")))

        # Another conversation has not seen it, and neither has a subagent of this one.
        self.assertIn("holds a", self.context(self.pre_tool(a, session_id="two")))
        self.assertIn("holds a", self.context(self.pre_tool(a, session_id="one", agent_id="agent-1")))
        self.assertNotIn("holds a", self.context(self.pre_tool(a, session_id="one", agent_id="agent-1")))
        # With no session to tell conversations apart by, nothing is held back.
        self.assertIn("holds a", self.context(self.pre_tool(a)))
        self.assertIn("holds a", self.context(self.pre_tool(a)))

    def test_hook_gives_a_row_again_once_it_is_rewritten(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        target = os.path.join(self.root, "src/a.py")
        self.assertIn("holds a", self.context(self.pre_tool(target, session_id="one")))
        self.block("- `src/a.py`: holds the first letter")
        self.assertIn("holds the first letter", self.context(self.pre_tool(target, session_id="one")))

    def post_read(self, path, reply, tool_input=None, session_id="one"):
        """Run the hook as Claude Code does after a Read of this file returned."""
        payload = {
            "hook_event_name": "PostToolUse", "tool_name": "Read", "session_id": session_id,
            "tool_input": {"file_path": path, **(tool_input or {})}, "tool_response": reply,
        }
        result = self.map("hook", stdin=json.dumps(payload))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_hook_counts_a_block_file_as_given_only_once_it_was_read_whole(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        block, target = os.path.join(self.root, "map/core.md"), os.path.join(self.root, "src/a.py")
        whole = {"type": "text", "file": {"filePath": block, "numLines": 3, "startLine": 1, "totalLines": 3}}

        def given_in_full(session):
            return "holds a" in self.context(self.pre_tool(target, "Read", session_id=session))

        # Being about to read it is not having read it: the call may yet be
        # refused or fail, and the row would then never reach Claude.
        before = self.pre_tool(block, "Read", session_id="about-to")
        self.assertEqual((before.returncode, before.stdout), (0, ""))
        self.assertTrue(given_in_full("about-to"))
        # A failed call answers with the error's text.
        self.post_read(block, "File does not exist.", session_id="failed")
        self.assertTrue(given_in_full("failed"))
        # Part of the file may not hold the row.
        self.post_read(block, whole, {"offset": 1, "limit": 2}, session_id="range")
        self.assertTrue(given_in_full("range"))
        cut = {"type": "text", "file": {"filePath": block, "numLines": 2, "startLine": 1, "totalLines": 3}}
        self.post_read(block, cut, session_id="cut")
        self.assertTrue(given_in_full("cut"))
        # Reading the source file itself is not reading the block.
        self.post_read(target, whole, session_id="other")
        self.assertTrue(given_in_full("other"))

        self.post_read(block, whole, session_id="whole")
        again = self.context(self.pre_tool(target, session_id="whole"))
        self.assertNotIn("holds a", again)
        self.assertIn("map/core.md:3", again)

    def test_hook_remembers_a_row_once_however_often_it_is_given(self):
        self.block("- `src/a.py`: holds a", "- `src/b.py`: holds b")
        self.map("stamp", ".")
        block = os.path.join(self.root, "map/core.md")
        record = os.path.join(self.root, ".git", "map-seen", "one")
        for _ in range(3):
            self.post_read(block, {"type": "text"})
            self.pre_tool(os.path.join(self.root, "src/a.py"), session_id="one")
        with open(record) as handle:
            self.assertEqual(len(handle.read().split()), 2)

    def test_hook_repeats_the_caveat_for_a_row_given_earlier(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        block, target = os.path.join(self.root, "map/core.md"), os.path.join(self.root, "src/a.py")
        # Read in its block file, the row came without a word on whether it still holds.
        self.post_read(block, {"type": "text"})
        self.write("src/a.py", "a = 2\n")

        again = self.context(self.pre_tool(target, session_id="one"))
        self.assertNotIn("holds a", again)
        self.assertIn("Confirm them in the source", again)
        self.assertIn("`src/a.py`", again)

    def test_hook_gives_rows_again_after_the_conversation_was_compacted(self):
        self.block("- `src/a.py`: holds a")
        self.map("stamp", ".")
        target = os.path.join(self.root, "src/a.py")

        def start(source):
            payload = {"hook_event_name": "SessionStart", "session_id": "one", "source": source}
            result = self.map("hook", stdin=json.dumps(payload))
            # Whatever a SessionStart hook prints is added to the conversation.
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

        self.assertIn("holds a", self.context(self.pre_tool(target, session_id="one")))
        # A resumed conversation still holds what it was shown.
        start("resume")
        self.assertNotIn("holds a", self.context(self.pre_tool(target, session_id="one")))
        start("compact")
        self.assertIn("holds a", self.context(self.pre_tool(target, session_id="one")))

        # A stale map must not make the start of a session look like a blocked stop.
        self.write("src/a.py", "a = 2\n")
        start("startup")

    def test_check_notes_a_crowded_row_without_failing(self):
        self.block(
            "- `src/a.py`: holds a. \u26a0 one trap. \u26a0 another trap.",
            "- `src/b.py`: holds b. \u26a0 one trap.",
        )
        self.map("stamp", ".")

        result = self.map("check")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.splitlines()[0], "map: clean")
        notes = [line for line in result.stdout.splitlines() if line.startswith("note: ")]
        self.assertEqual(len(notes), 1)
        self.assertIn("map/core.md:3", notes[0])
        # Advice is no reason to keep Claude from stopping, or a commit from being made.
        self.assertEqual(self.map("hook", stdin="{}").returncode, 0)
        self.git("add", "-A")
        cached = self.map("check", "--cached")
        self.assertEqual(cached.returncode, 0)
        self.assertIn("note: map/core.md:3", cached.stdout)

        # Beside a real finding the note is still given, and the finding still fails.
        self.write("src/b.py", "b = 2\n")
        stale = self.map("check")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("1 need attention (1 changed)", stale.stdout)
        self.assertIn("note: map/core.md:3", stale.stdout)

    def test_diff_notes_a_file_a_row_speaks_of_without_naming_it(self):
        self.block(
            "- `src/a.py`: relies on `src/b.py`, on `helper()` and on `src/gone.py`",
            "- `src/a.py`, `src/b.py`: a calls b",
        )
        output = self.map("diff", "src/a.py").stdout
        notes = [line for line in output.splitlines() if line.startswith("note: ")]
        # Only a file that exists can change under the row; a file the row
        # opens with is already watched.
        self.assertEqual(len(notes), 1, output)
        self.assertIn("`src/b.py`", notes[0])
        self.assertLess(output.index("relies on"), output.index(notes[0]))
        self.assertLess(output.index(notes[0]), output.index("a calls b"))

    def test_guide_prints_what_the_rules_in_the_map_leave_out(self):
        rules = self.read("MAP.md")
        guide = self.map("guide")
        self.assertEqual(guide.returncode, 0)
        # The steps and the shape of a row are needed only to change the map,
        # so the file every session loads points at them instead of holding them.
        for needed in ("stamp", "@hash", "- `path/from/repo/root`:", "## Invariants"):
            self.assertIn(needed, guide.stdout)
        self.assertIn("guide`", rules)
        self.assertNotIn("@hash", rules)
        self.assertNotIn("path/from/repo/root", rules)
        # It names the script as it was called, like every other message.
        self.assertIn("%s check" % SCRIPT, guide.stdout)


if __name__ == "__main__":
    unittest.main()
