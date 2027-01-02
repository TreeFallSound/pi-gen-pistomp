import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import channels  # noqa: E402

ORDERED = [
    "1.9.22-8",
    "1.9.22-8+snap202612141532",
    "1.9.22-8+snap202612150100",
    "1.9.22-9~pre1",
    "1.9.22-9~pre1+snap202612141532",
    "1.9.22-9~pre2",
    "1.9.22-9",
    "1.9.22-10",
    "1:0.1-1",
]


def rel(tag, prerelease=False, assets=(), published="2026-12-01T00:00:00Z"):
    return {
        "tag_name": tag,
        "prerelease": prerelease,
        "draft": False,
        "published_at": published,
        "assets": [{"name": a, "url": f"api://{a}", "browser_download_url": f"https://dl/{a}"} for a in assets],
    }


class VercmpTest(unittest.TestCase):
    def test_channel_ordering(self):
        for lo, hi in zip(ORDERED, ORDERED[1:]):
            self.assertEqual(channels.vercmp(lo, hi), -1, (lo, hi))
            self.assertEqual(channels.vercmp(hi, lo), 1, (hi, lo))

    def test_dpkg_cases(self):
        self.assertEqual(channels.vercmp("1.0", "1.0-0"), 0)
        self.assertEqual(channels.vercmp("1.0~", "1.0"), -1)
        self.assertEqual(channels.vercmp("0.1.0-pistomp3", "0.1.0-pistomp10"), -1)
        self.assertEqual(channels.vercmp("1.01", "1.1"), 0)
        self.assertEqual(channels.vercmp("1.0a", "1.0+"), -1)


class LayerTest(unittest.TestCase):
    def pkgs(self, build, runtime=None):
        runtime = runtime or {}
        names = set(build) | set(runtime) | {d for ds in [*build.values(), *runtime.values()] for d in ds}
        return {n: channels.Package(n, "1.0-1", {n}, set(build.get(n, ())), [], None, None, set(runtime.get(n, ()))) for n in names}

    def layers(self, pkgs):
        channels.assign_layers(pkgs)
        return {n: p.layer for n, p in pkgs.items()}

    def test_a_build_waits_for_what_its_build_dependency_installs(self):
        # pi-stomp builds against jack2, and jack2 Depends on splash, which builds against lg.
        pkgs = self.pkgs({"pi-stomp": {"jack2"}, "splash": {"lg"}}, {"jack2": {"splash"}})
        self.assertEqual(self.layers(pkgs), {"pi-stomp": 2, "jack2": 0, "splash": 1, "lg": 0})

    def test_runtime_dependencies_alone_do_not_order_builds(self):
        pkgs = self.pkgs({"splash": {"lg"}}, {"pi-stomp": {"splash"}, "jack2": {"splash"}})
        self.assertEqual(self.layers(pkgs), {"pi-stomp": 0, "jack2": 0, "splash": 1, "lg": 0})

    def test_runtime_cycles_are_followed_once(self):
        pkgs = self.pkgs({"app": {"a"}}, {"a": {"b"}, "b": {"a"}})
        self.assertEqual(self.layers(pkgs)["app"], 1)

    def test_a_build_that_installs_itself_is_not_a_cycle(self):
        pkgs = self.pkgs({"app": {"lib"}}, {"lib": {"app"}})
        self.assertEqual(self.layers(pkgs), {"app": 1, "lib": 0})

    def test_a_real_cycle_is_refused(self):
        pkgs = self.pkgs({"a": {"b"}, "b": {"c"}}, {"c": {"a"}})
        with self.assertRaises(SystemExit):
            channels.assign_layers(pkgs)


class PlanSelectTest(unittest.TestCase):
    def setUp(self):
        self.inputs = {}
        channels.fetch_inputs = lambda release, pkg, token: self.inputs.get((release or {}).get("tag_name"), {}).get(pkg)

    def pkg(self, name, version, h):
        p = channels.Package(name, version, {name}, set(), [], None, None)
        p.hash, p.record = h, {"upstream": None}
        return p

    def releases(self, rels, unstable_assets=()):
        u = rel("unstable", True, unstable_assets) if unstable_assets else None
        return channels.Releases({r["tag_name"]: r for r in rels}, u)

    def test_plan(self):
        pkgs = {p.name: p for p in [
            self.pkg("a", "1.0-1", "h-a"),        # released, inputs match -> skip
            self.pkg("b", "1.0-2", "h-b"),        # unreleased version -> release
            self.pkg("c", "2.0-1~pre1", "h-c"),   # released, inputs moved -> snapshot
            self.pkg("d", "1.0-1", "h-d"),        # existing snapshot still current -> keep
            self.pkg("e", "1.0-1", "h-e"),        # legacy release, no inputs.json -> snapshot
        ]}
        rels = self.releases(
            [rel("debpkg/a/1.0-1"), rel("debpkg/c/2.0-1_pre1", True), rel("debpkg/d/1.0-1"), rel("debpkg/e/1.0-1")],
            ["a.inputs.json", "d.inputs.json", "gone.inputs.json"],
        )
        self.inputs = {
            "debpkg/a/1.0-1": {"a": {"hash": "h-a"}},
            "debpkg/c/2.0-1_pre1": {"c": {"hash": "old"}},
            "debpkg/d/1.0-1": {"d": {"hash": "old"}},
            "unstable": {"a": {"hash": "old", "base_version": "1.0-1"}, "d": {"hash": "h-d", "base_version": "1.0-1"}},
        }
        out = channels.plan(pkgs, rels, "202612141532", None)
        got = {b["pkg"]: (b["kind"], b["version"], b["channel"]) for b in out["builds"]}
        self.assertEqual(got, {
            "b": ("release", "1.0-2", "stable"),
            "c": ("snapshot", "2.0-1~pre1+snap202612141532", "unstable"),
            "e": ("snapshot", "1.0-1+snap202612141532", "unstable"),
        })
        self.assertEqual(out["keep"], ["d"])
        self.assertEqual(out["drop"], ["a", "gone"])

    def test_a_failed_ci_holds_a_package_and_keeps_its_snapshot(self):
        conclusions = {"red": "failure", "green": "success", "running": None}
        pkgs = {}
        for name in conclusions:
            pkgs[name] = self.pkg(name, "1.0-1", "new")
            pkgs[name].record = {"upstream": {
                "repo": f"https://github.com/TreeFallSound/{name}.git", "ref": "main", "sha": name, "kind": "branch",
            }}
        rels = self.releases([rel(f"debpkg/{n}/1.0-1") for n in pkgs], ["red.inputs.json"])
        self.inputs = {"unstable": {"red": {"hash": "old", "base_version": "1.0-1"}}}

        def runs(url, token):
            return {"workflow_runs": [{"conclusion": conclusions[url.rsplit("=", 1)[1]]}]}

        with mock.patch.object(channels, "_get", runs):
            out = channels.plan(pkgs, rels, "202701010723", None)
        self.assertEqual([b["pkg"] for b in out["builds"]], ["green", "running"])
        self.assertEqual(out["held"], ["red 1.0-1+snap202701010723"])
        self.assertEqual((out["keep"], out["drop"]), (["red"], []))

    def test_adopted_release_drops_its_snapshot(self):
        p = self.pkg("e", "1.0-1", "h-e")
        rels = self.releases([rel("debpkg/e/1.0-1")], ["e.inputs.json"])
        with tempfile.TemporaryDirectory() as d:
            [(tag, path)] = channels.adopt({"e": p}, rels, ["e"], Path(d))
            self.assertEqual(tag, "debpkg/e/1.0-1")
            record = json.loads(path.read_text())
        self.assertEqual((record["kind"], record["version"], record["hash"]), ("release", "1.0-1", "h-e"))

        self.inputs = {"debpkg/e/1.0-1": {"e": record}, "unstable": {"e": {"hash": "h-e", "base_version": "1.0-1"}}}
        out = channels.plan({"e": p}, rels, "202612151800", None)
        self.assertEqual((out["builds"], out["drop"]), ([], ["e"]))

    def test_adopt_refuses_a_missing_or_recorded_release(self):
        p = self.pkg("e", "1.0-2", "h-e")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                channels.adopt({"e": p}, self.releases([rel("debpkg/e/1.0-1")]), ["e"], Path(d))
            recorded = self.releases([rel("debpkg/e/1.0-2", assets=["e.inputs.json"])])
            with self.assertRaises(SystemExit):
                channels.adopt({"e": p}, recorded, ["e"], Path(d))

    def test_select_prunes_dead_prereleases(self):
        rels = self.releases(
            [
                rel("debpkg/p/3.4.0-0", assets=["p_3.4.0-0_arm64.deb"]),
                rel("debpkg/p/3.2.1-0_pre10", True, ["p_3.2.1-0.pre10_arm64.deb"]),
                rel("debpkg/j/1.9.22-8", assets=["j_1.9.22-8_arm64.deb"]),
                rel("debpkg/j/1.9.22-9_pre1", True, ["j_1.9.22-9.pre1_arm64.deb"]),
            ],
            ["j.inputs.json", "j_1.9.22-9.pre1.snap1_arm64.deb", "p.inputs.json", "p_3.4.0-0.snap1_arm64.deb"],
        )
        self.inputs = {"unstable": {
            "j": {"version": "1.9.22-9~pre1+snap1"},
            "p": {"version": "3.2.1-0+snap1"},
        }}
        out = channels.select(rels, None)
        suites = {s: [(i["pkg"], i["version"]) for i in items] for s, items in out["suites"].items()}
        self.assertEqual(suites["trixie"], [("j", "1.9.22-8"), ("p", "3.4.0-0")])
        self.assertEqual(suites["trixie-testing"], [("j", "1.9.22-9~pre1")])
        self.assertEqual(suites["trixie-unstable"], [("j", "1.9.22-9~pre1+snap1")])
        self.assertEqual(len(out["pruned"]), 2)

    def test_report(self):
        rels = self.releases(
            [
                rel("debpkg/j/1.9.22-8"),
                rel("debpkg/j/1.9.22-9_pre1", True, published="2026-12-01T00:00:00Z"),
                rel("debpkg/p/3.4.0-0"),
                rel("debpkg/p/3.2.1-0_pre10", True),
                rel("debpkg/r/0.1.0-40"),
            ],
            ["j.inputs.json", "p.inputs.json", "r.inputs.json"],
        )
        up = lambda sha: {"inputs": {"upstream": {"repo": "https://github.com/o/r.git", "sha": sha}, "config": {"R_REF": "main"}}}
        self.inputs = {
            "unstable": {
                "j": {"version": "1.9.22-8+snap1"},           # below testing -> not pending
                "p": {"version": "3.4.0-0+snap1"},            # above stable -> pending
                "r": {"version": "0.1.0-40+snap1", **up("b" * 40)},
            },
            "debpkg/r/0.1.0-40": {"r": up("a" * 40)},
        }
        tags = {"debpkg/j/1.9.22-8": "1" * 40, "debpkg/j/1.9.22-9_pre1": "2" * 40, "debpkg/r/0.1.0-40": "3" * 40}
        seen = {}

        def commits(pkg, base, head, config_vars, since):
            seen[pkg] = (base, head, config_vars, since)
            return [("c" * 40, "r: fix the thing")] if pkg == "r" else []

        body = channels.report(rels, datetime(2026, 12, 15, tzinfo=timezone.utc), "o/sp", None, "f" * 40,
                               commits=commits, commit_of=tags.get,
                               upstream=lambda old, new, token: [("d" * 40, "r: upstream fix")])
        testing, unstable = body.split("## main → released")
        self.assertIn("| `j` | `1.9.22-9~pre1` | `1.9.22-8` | 14 d | [diff](https://github.com/o/sp/compare/111111111111...222222222222) · 0 commits |", testing)
        self.assertNotIn("`p`", testing)
        self.assertNotIn("`j`", unstable)
        # p's stable tag is not in the clone: no diff link, and no guessed commit list.
        self.assertIn("| `p` | `3.4.0-0+snap1` | `3.4.0-0` | — | commits unknown |", unstable)
        self.assertIn("[diff](https://github.com/o/sp/compare/333333333333...main)", unstable)
        self.assertIn("[upstream](https://github.com/o/r/compare/aaaaaaaaaaaa...bbbbbbbbbbbb)", unstable)
        self.assertIn("- [`cccccccc`](https://github.com/o/sp/commit/" + "c" * 40 + ") r: fix the thing", unstable)
        self.assertEqual(seen["r"], ("3" * 40, "f" * 40, {"R_REF"}, datetime(2026, 12, 1, tzinfo=timezone.utc)))
        self.assertIn("1 upstream commit · 1 commit |", unstable)
        self.assertIn("- [`dddddddd`](https://github.com/o/r/commit/" + "d" * 40 + ") r: upstream fix", unstable)


class SourceFileTest(unittest.TestCase):
    """Package discovery, hashing and planning through debpkgs/<pkg>/source."""

    # Fixed identity: CI runners have no global user.name/user.email, and the
    # cloned dependency repos below do not inherit the per-repo config.
    _GIT_ENV = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }

    def _git(self, cwd, *args):
        return subprocess.run(
            ["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
            env=self._GIT_ENV,
        ).stdout.strip()

    def _repo(self, path):
        path.mkdir(parents=True, exist_ok=True)
        self._git(path, "init", "-q")
        self._git(path, "config", "user.name", "Test")
        self._git(path, "config", "user.email", "test@example.com")
        return path

    def _write(self, path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def _commit(self, repo, message):
        self._git(repo, "add", "-A")
        self._git(repo, "commit", "-q", "-m", message)
        return self._git(repo, "rev-parse", "HEAD")

    def _package_files(self, repo, pkg, version="1.0-1"):
        self._write(
            repo / "debian/changelog",
            f"{pkg} ({version}) trixie; urgency=medium\n\n  * test.\n\n"
            " -- Test <test@example.com>  Mon, 01 Jan 2024 00:00:00 +0000\n",
        )
        self._write(
            repo / "debian/control",
            f"Source: {pkg}\nSection: misc\nPriority: optional\n\n"
            f"Package: {pkg}\nArchitecture: all\nDescription: test\n",
        )

    def _super(self, root):
        self._git(root, "init", "-q")
        self._git(root, "config", "user.name", "Test")
        self._git(root, "config", "user.email", "test@example.com")
        self._write(root / "config.sh", 'TEST_VAR="1"\n')
        self._write(root / "scripts/build-common.sh", "#!/bin/bash\n")
        old = channels.ROOT
        channels.ROOT = root
        self.addCleanup(setattr, channels, "ROOT", old)

    def _source_package(self, root, pkg, text):
        self._write(root / f"debpkgs/{pkg}/source", text)
        return self._commit(root, f"{pkg}: source")

    def _repos(self, base):
        dep = self._repo(base / "dep")
        self._git(dep, "checkout", "-q", "-b", "main")
        root = self._repo(base / "super")
        self._super(root)
        return dep, root

    def _plan(self, released):
        rels = channels.Releases({f"debpkg/{p}/{v}": rel(f"debpkg/{p}/{v}") for p, v in released}, None)
        old, channels.fetch_inputs = channels.fetch_inputs, lambda *a: None
        try:
            [build] = channels.plan(channels.compute_inputs("HEAD"), rels, "202612141532", None)["builds"]
        finally:
            channels.fetch_inputs = old
        return build

    def test_merging_to_a_followed_repo_is_the_release(self):
        with tempfile.TemporaryDirectory() as td:
            dep, root = self._repos(Path(td))
            self._package_files(dep, "app", "1.0-1")
            self._commit(dep, "v1")
            head = self._source_package(root, "app", f"git = {dep}\nbranch = main\n")

            self._write(dep / "f", "ordinary merge\n")
            tip = self._commit(dep, "work")
            build = self._plan([("app", "1.0-1")])
            self.assertEqual((build["version"], build["channel"], build["upstream_pin"]),
                             ("1.0-1+snap202612141532", "unstable", tip))

            self._package_files(dep, "app", "1.0-2")
            cut = self._commit(dep, "Release 1.0-2")
            build = self._plan([("app", "1.0-1")])
            self.assertEqual((build["version"], build["channel"], build["upstream_pin"]), ("1.0-2", "stable", cut))
            # Nothing was committed here for any of that.
            self.assertEqual(self._git(root, "rev-parse", "HEAD"), head)

    def test_a_release_leaves_out_what_merged_after_the_cut(self):
        with tempfile.TemporaryDirectory() as td:
            dep, root = self._repos(Path(td))
            self._package_files(dep, "app", "1.0-1")
            self._commit(dep, "v1")
            # The version arrives in a merge commit, which is what main holds.
            self._git(dep, "checkout", "-q", "-b", "cut")
            self._package_files(dep, "app", "1.0-2")
            self._commit(dep, "Release 1.0-2")
            self._git(dep, "checkout", "-q", "main")
            self._git(dep, "merge", "-q", "--no-ff", "-m", "Merge cut", "cut")
            merged = self._git(dep, "rev-parse", "HEAD")
            changelog = dep / "debian/changelog"
            self._write(changelog, changelog.read_text().replace("test.", "test, reworded."))
            self._commit(dep, "reword the notes")
            self._write(dep / "f", "late\n")
            tip = self._commit(dep, "late work")
            self._source_package(root, "app", f"git = {dep}\nbranch = main\n")

            build = self._plan([("app", "1.0-1")])
            self.assertEqual((build["version"], build["upstream_pin"]), ("1.0-2", merged))
            released = json.loads(build["provenance"])
            self.assertEqual(released["inputs"]["upstream"]["sha"], merged)
            self.assertEqual(released["hash"], build["hash"])
            self.assertEqual(channels.record_hash(released["inputs"]), build["hash"])

            # Once that is out, the late work is a snapshot.
            build = self._plan([("app", "1.0-2")])
            self.assertEqual((build["kind"], build["upstream_pin"]), ("snapshot", tip))

    def test_our_debian_over_a_pinned_commit(self):
        with tempfile.TemporaryDirectory() as td:
            dep, root = self._repos(Path(td))
            self._package_files(dep, "upstream", "9.9-9")
            sha = self._commit(dep, "v1")
            self._package_files(root / "debpkgs/app", "app", "1.0-1")
            self._source_package(root, "app", f"git = {dep}\ncommit = {sha}  # v1\n")

            p = channels.compute_inputs("HEAD", offline=True)["app"]
            self.assertEqual((p.version, p.record["upstream"]),
                             ("1.0-1", {"repo": str(dep), "ref": sha, "sha": sha, "kind": "commit"}))
            self._write(dep / "f", "moved\n")
            self._commit(dep, "v2")
            self.assertEqual(channels.compute_inputs("HEAD")["app"].hash, p.hash)

    def test_our_debian_over_a_branch_follows_it(self):
        with tempfile.TemporaryDirectory() as td:
            dep, root = self._repos(Path(td))
            self._write(dep / "f", "1\n")
            self._commit(dep, "v1")
            self._package_files(root / "debpkgs/app", "app", "1.0-1")
            self._source_package(root, "app", f"git = {dep}\nbranch = main\n")
            before = channels.compute_inputs("HEAD")["app"].hash
            self._write(dep / "f", "2\n")
            tip = self._commit(dep, "v2")
            after = channels.compute_inputs("HEAD")["app"]
            self.assertEqual(after.record["upstream"]["sha"], tip)
            self.assertNotEqual(after.hash, before)

    def test_bad_source_files_are_refused(self):
        for text in ("branch = main\n", "git = u\n", f"git = u\nbranch = main\ncommit = {'a' * 40}\n",
                     "git = u\ncommit = v1.0\n", "git = u\nbranch = main\ntrack = main\n", "git u\n"):
            with self.subTest(text), self.assertRaises(SystemExit):
                channels.parse_source("app", text)

    def test_a_followed_repo_must_build_the_package_it_is_filed_under(self):
        with tempfile.TemporaryDirectory() as td:
            dep, root = self._repos(Path(td))
            self._package_files(dep, "other")
            self._commit(dep, "v1")
            self._source_package(root, "app", f"git = {dep}\nbranch = main\n")
            with self.assertRaises(SystemExit) as cm:
                channels.load_packages("HEAD")
            self.assertIn("not app", str(cm.exception))

    def test_a_submodule_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            _, root = self._repos(Path(td))
            sha = self._commit(root, "v1")
            self._git(root, "update-index", "--add", "--cacheinfo", f"160000,{sha},debpkgs/app")
            self._git(root, "commit", "-q", "-m", "submodule")
            with self.assertRaises(SystemExit) as cm:
                channels.load_packages("HEAD")
            self.assertIn("debpkgs/app/source", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
