import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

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
                               commits=commits, commit_of=tags.get)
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
        self.assertIn("## Upstream → pinned\n", body)

    def test_report_lists_branches_past_their_pin(self):
        drift = [
            {"path": "debpkgs/r", "url": "https://github.com/o/r.git", "branch": "main", "pin": "a" * 40,
             "tip": "b" * 40, "ahead": 2, "commits": [("d" * 40, "Merge pull request #12"), ("e" * 40, "new renderer")],
             "error": None},
            {"path": "debpkgs/x/src", "url": "https://example.invalid/x.git", "branch": "main", "pin": "c" * 40,
             "tip": None, "ahead": None, "commits": [], "error": "could not resolve `main`: boom"},
        ]
        body = channels.report(self.releases([]), datetime(2026, 12, 15, tzinfo=timezone.utc), "o/sp", None, "f" * 40,
                               drift=drift, commits=lambda *a: [], commit_of=lambda tag: None)
        upstream = body.split("## Upstream → pinned")[1]
        self.assertIn("| `r` | `debpkgs/r` | `main` | `aaaaaaaaaaaa` | `bbbbbbbbbbbb` | "
                      "[upstream](https://github.com/o/r/compare/aaaaaaaaaaaa...bbbbbbbbbbbb) · 2 commits |", upstream)
        self.assertIn("- [`dddddddd`](https://github.com/o/r/commit/" + "d" * 40 + ") Merge pull request #12", upstream)
        self.assertIn("| `x` | `debpkgs/x/src` | `main` | `cccccccccccc` | — | could not resolve `main`: boom |", upstream)

        # The updater PR already pins r at the tip: link it, drop the commit list.
        pr = {"number": 7, "url": "https://github.com/o/sp/pull/7", "pins": {"debpkgs/r": "b" * 40}}
        body = channels.report(self.releases([]), datetime(2026, 12, 15, tzinfo=timezone.utc), "o/sp", None, "f" * 40,
                               drift=drift, pr=pr, commits=lambda *a: [], commit_of=lambda tag: None)
        upstream = body.split("## Upstream → pinned")[1]
        self.assertIn("Open update PR: [#7](https://github.com/o/sp/pull/7).", upstream)
        self.assertIn("2 commits · pinned at the tip in [#7](https://github.com/o/sp/pull/7) |", upstream)
        self.assertNotIn("dddddddd", upstream)

        # A stale PR (behind the tip) is linked, and the commits stay listed.
        pr["pins"]["debpkgs/r"] = "9" * 40
        body = channels.report(self.releases([]), datetime(2026, 12, 15, tzinfo=timezone.utc), "o/sp", None, "f" * 40,
                               drift=drift, pr=pr, commits=lambda *a: [], commit_of=lambda tag: None)
        upstream = body.split("## Upstream → pinned")[1]
        self.assertIn("[#7](https://github.com/o/sp/pull/7) pins `999999999999`, behind the tip |", upstream)
        self.assertIn("dddddddd", upstream)


class SubmoduleInputsTest(unittest.TestCase):
    """Package discovery and hashing through gitlinks."""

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

    def test_upstream_drift_lists_tracked_branches_past_their_pin(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            dep = self._repo(base / "dep")
            self._write(dep / "f", "1\n")
            sha1 = self._commit(dep, "v1")
            self._git(dep, "branch", "-M", "main")

            superproject = self._repo(base / "super")
            self._super(superproject)
            self._write(
                superproject / ".gitmodules",
                '[submodule "tracked"]\n\tpath = debpkgs/tracked\n'
                f"\turl = {dep}\n\tbranch = main\n"
                '[submodule "pinned"]\n\tpath = debpkgs/pinned\n'
                f"\turl = {dep}\n"
                '[submodule "gone"]\n\tpath = debpkgs/gone\n'
                f"\turl = {base / 'missing'}\n\tbranch = main\n",
            )
            self._git(superproject, "add", ".gitmodules", "config.sh", "scripts")
            for path in ("debpkgs/tracked", "debpkgs/pinned", "debpkgs/gone"):
                self._git(superproject, "update-index", "--add", "--cacheinfo", f"160000,{sha1},{path}")
            # Not _commit: `add -A` drops gitlinks that have no worktree.
            self._git(superproject, "commit", "-q", "-m", "pins")

            # Branch tip == pin: nothing pending; an unreachable remote is a row, not a crash.
            drift = channels.upstream_drift("HEAD", None)
            self.assertEqual([d["path"] for d in drift], ["debpkgs/gone"])
            self.assertIn("could not resolve", drift[0]["error"])

            self._write(dep / "f", "2\n")
            sha2 = self._commit(dep, "v2")
            drift = {d["path"]: d for d in channels.upstream_drift("HEAD", None)}
            # The untracked pin is never reported, however far its remote moves.
            self.assertEqual(set(drift), {"debpkgs/tracked", "debpkgs/gone"})
            self.assertEqual((drift["debpkgs/tracked"]["pin"], drift["debpkgs/tracked"]["tip"]), (sha1, sha2))
            self.assertIsNone(drift["debpkgs/tracked"]["error"])

    def test_submodule_package_pin_is_the_input(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            dep = self._repo(base / "dep")
            self._package_files(dep, "subpkg")
            sha1 = self._commit(dep, "v1")

            superproject = self._repo(base / "super")
            self._super(superproject)
            self._write(
                superproject / ".gitmodules",
                '[submodule "subpkg"]\n'
                "\tpath = debpkgs/subpkg\n"
                "\turl = https://example.invalid/dep.git\n"
                "\tbranch = main\n",
            )
            sub = superproject / "debpkgs/subpkg"
            sub.parent.mkdir(parents=True)
            self._git(base, "clone", "-q", str(dep), str(sub))
            self._git(superproject, "update-index", "--add", "--cacheinfo", f"160000,{sha1},debpkgs/subpkg")
            self._commit(superproject, "add submodule package")

            pkgs, _ = channels.load_packages("HEAD")
            self.assertEqual(set(pkgs), {"subpkg"})
            self.assertEqual(pkgs["subpkg"].version, "1.0-1")
            self.assertEqual(pkgs["subpkg"].gitlink, sha1)

            pinned = channels.compute_inputs("HEAD", offline=True)
            record = pinned["subpkg"].record
            self.assertEqual(record["tree"], sha1)
            self.assertEqual(record["upstream"]["sha"], sha1)
            self.assertEqual(record["upstream"]["kind"], "submodule")
            h1 = pinned["subpkg"].hash

            # A new commit in the dependency repo changes the pin and the hash.
            self._write(sub / "extra.txt", "changed\n")
            sha2 = self._commit(sub, "v2")
            self._git(superproject, "update-index", "--cacheinfo", f"160000,{sha2},debpkgs/subpkg")
            self._git(superproject, "commit", "-q", "-m", "advance submodule")
            moved = channels.compute_inputs("HEAD", offline=True)
            self.assertEqual(moved["subpkg"].record["upstream"]["sha"], sha2)
            self.assertNotEqual(moved["subpkg"].hash, h1)

    def test_uninitialized_submodule_is_an_error(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            dep = self._repo(base / "dep")
            self._package_files(dep, "subpkg")
            sha = self._commit(dep, "v1")

            superproject = self._repo(base / "super")
            self._super(superproject)
            self._write(
                superproject / ".gitmodules",
                '[submodule "subpkg"]\n\tpath = debpkgs/subpkg\n\turl = https://example.invalid/dep.git\n',
            )
            self._git(superproject, "update-index", "--add", "--cacheinfo", f"160000,{sha},debpkgs/subpkg")
            self._git(superproject, "add", ".gitmodules", "config.sh", "scripts/build-common.sh")
            self._git(superproject, "commit", "-q", "-m", "add uninitialized submodule")

            with self.assertRaises(SystemExit) as cm:
                channels.load_packages("HEAD")
            self.assertIn("not initialized", str(cm.exception))

    def test_source_only_dependency_pin_is_hashed_under_package(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            dep = self._repo(base / "dep")
            self._write(dep / "source.c", "int main(void){return 0;}\n")
            # An upstream debian/control inside src/ must not become a package.
            self._package_files(dep, "upstream")
            sha1 = self._commit(dep, "source v1")

            superproject = self._repo(base / "super")
            self._super(superproject)
            self._package_files(superproject / "debpkgs/srcpkg", "srcpkg")
            self._write(
                superproject / ".gitmodules",
                '[submodule "srcpkg-src"]\n'
                "\tpath = debpkgs/srcpkg/src\n"
                "\turl = https://example.invalid/dep.git\n",
            )
            src = superproject / "debpkgs/srcpkg/src"
            self._git(base, "clone", "-q", str(dep), str(src))
            self._git(superproject, "update-index", "--add", "--cacheinfo", f"160000,{sha1},debpkgs/srcpkg/src")
            self._commit(superproject, "packaging with source pin")

            pkgs, _ = channels.load_packages("HEAD")
            self.assertEqual(set(pkgs), {"srcpkg"})
            inputs = channels.compute_inputs("HEAD", offline=True)
            record = inputs["srcpkg"].record
            self.assertEqual(record["upstream"]["sha"], sha1)
            self.assertEqual(record["upstream"]["kind"], "submodule")
            self.assertEqual(
                record["submodules"],
                [{"path": "src", "sha": sha1, "url": "https://example.invalid/dep.git"}],
            )
            h1 = inputs["srcpkg"].hash

            self._write(src / "source.c", "int main(void){return 1;}\n")
            sha2 = self._commit(src, "source v2")
            self._git(superproject, "update-index", "--cacheinfo", f"160000,{sha2},debpkgs/srcpkg/src")
            self._commit(superproject, "advance source pin")
            moved = channels.compute_inputs("HEAD", offline=True)
            self.assertEqual(moved["srcpkg"].record["upstream"]["sha"], sha2)
            self.assertNotEqual(moved["srcpkg"].hash, h1)


if __name__ == "__main__":
    unittest.main()
