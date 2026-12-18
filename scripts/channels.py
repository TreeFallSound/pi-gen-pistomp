#!/usr/bin/env python3
"""Input hashes, build plans and suite contents for the three apt channels.

  trixie           stable    changelog bumps with a plain version
  trixie-testing   testing   changelog bumps with a '~' version
  trixie-unstable  unstable  main HEAD, rebuilt whenever a package's inputs change

Subcommands:
  inputs   [--offline] [pkg...]       print each package's input record and hash
  plan     --stamp YYYYMMDDHHMM       decide release / snapshot / skip per package
  select                              pick the .debs each suite serves
  report                              markdown for the "awaiting promotion" issue
  adopt    --out DIR pkg...           write .inputs.json for releases that predate them
  vercmp   A B                        compare two Debian versions (-1, 0, 1)

Stdlib only, so it runs on a bare runner and on macOS.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO = "TreeFallSound/pi-gen-pistomp"
UNSTABLE_TAG = "unstable"
SUITES = {"stable": "trixie", "testing": "trixie-testing", "unstable": "trixie-unstable"}
MAX_LAYERS = 2


# --- Debian version comparison (dpkg's verrevcmp) ---------------------------


def _order(c: str) -> int:
    if c == "~":
        return -1
    if c.isdigit():
        return 0
    if c.isalpha():
        return ord(c)
    return ord(c) + 256


def _verrevcmp(a: str, b: str) -> int:
    i = j = 0
    while i < len(a) or j < len(b):
        while (i < len(a) and not a[i].isdigit()) or (j < len(b) and not b[j].isdigit()):
            ac = _order(a[i]) if i < len(a) else 0
            bc = _order(b[j]) if j < len(b) else 0
            if ac != bc:
                return ac - bc
            i += 1
            j += 1
        while i < len(a) and a[i] == "0":
            i += 1
        while j < len(b) and b[j] == "0":
            j += 1
        first_diff = 0
        while i < len(a) and a[i].isdigit() and j < len(b) and b[j].isdigit():
            if not first_diff:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1
        if i < len(a) and a[i].isdigit():
            return 1
        if j < len(b) and b[j].isdigit():
            return -1
        if first_diff:
            return first_diff
    return 0


def _split(v: str) -> tuple[int, str, str]:
    epoch = 0
    if ":" in v:
        e, v = v.split(":", 1)
        epoch = int(e)
    upstream, _, revision = v.rpartition("-")
    if not upstream:
        upstream, revision = revision, ""
    return epoch, upstream, revision


def vercmp(a: str, b: str) -> int:
    ea, ua, ra = _split(a)
    eb, ub, rb = _split(b)
    if ea != eb:
        return -1 if ea < eb else 1
    for x, y in ((ua, ub), (ra, rb)):
        r = _verrevcmp(x, y)
        if r:
            return -1 if r < 0 else 1
    return 0


def vmax(versions):
    best = None
    for v in versions:
        if v is not None and (best is None or vercmp(v, best) > 0):
            best = v
    return best


# --- Reading the repo at a revision -----------------------------------------


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout


def show(rev: str, path: str) -> str | None:
    try:
        return git("show", f"{rev}:{path}")
    except subprocess.CalledProcessError:
        return None


def object_id(rev: str, path: str) -> str:
    return git("rev-parse", f"{rev}:{path}").strip()


def git_at(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def ls_tree_entries(text: str) -> list[tuple[str, str, str, str]]:
    """Parse `git ls-tree` output into (mode, type, oid, path) tuples."""
    entries = []
    for line in text.splitlines():
        meta, sep, path = line.partition("\t")
        if not sep:
            continue
        mode, kind, oid = meta.split()
        entries.append((mode, kind, oid, path))
    return entries


def gitmodules(rev: str) -> dict[str, dict[str, str]]:
    """Parse .gitmodules at rev, keyed by submodule path."""
    text = show(rev, ".gitmodules") or ""
    sections: dict[str, dict[str, str]] = {}
    cur = None
    for line in text.splitlines():
        s = line.strip()
        m = re.fullmatch(r'\[submodule\s+"([^"]+)"\]', s)
        if m:
            cur = sections.setdefault(m.group(1), {})
        elif cur is not None and "=" in s and not s.startswith("#"):
            k, v = s.split("=", 1)
            cur[k.strip()] = v.strip()
    return {v["path"]: {"name": name, **v} for name, v in sections.items() if "path" in v}


def config_values(rev: str) -> dict[str, str]:
    text = show(rev, "config.sh") or ""
    names = sorted(set(re.findall(r"^\s*([A-Z][A-Z0-9_]*)=", text, re.M)))
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
        f.write(text)
        path = f.name
    try:
        out = subprocess.run(
            ["bash", "-c", 'source "$1"; shift; for n; do printf "%s=%s\\0" "$n" "${!n}"; done', "_", path, *names],
            check=True, capture_output=True, text=True, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        ).stdout
    finally:
        os.unlink(path)
    return dict(item.split("=", 1) for item in out.split("\0") if item)


def control_paragraphs(text: str) -> list[dict[str, str]]:
    paras, cur, key = [], {}, None
    for line in text.splitlines():
        if not line.strip():
            if cur:
                paras.append(cur)
            cur, key = {}, None
        elif line[0] in " \t" and key:
            cur[key] += " " + line.strip()
        elif ":" in line:
            key, val = line.split(":", 1)
            cur[key] = val.strip()
    if cur:
        paras.append(cur)
    return paras


def dep_names(field_value: str) -> set[str]:
    names = set()
    for clause in field_value.split(","):
        for alt in clause.split("|"):
            name = re.sub(r"[\(\[<].*", "", alt).strip().split(":")[0]
            if name and not name.startswith("$"):
                names.add(name)
    return names


def changelog_version(text: str) -> str:
    m = re.match(r"^\S+ \(([^)]+)\)", text)
    if not m:
        raise SystemExit("unparseable debian/changelog first line")
    return m.group(1)


@dataclass
class Package:
    name: str
    version: str
    binaries: set[str]
    build_deps: set[str]
    config_refs: list[str]
    repo_var: str | None
    ref_var: str | None
    runtime_deps: set[str] = field(default_factory=set)
    gitlink: str | None = None
    gitlinks: list[dict] = field(default_factory=list)
    upstream: dict | None = None
    record: dict = field(default_factory=dict)
    hash: str = ""
    layer: int = 0


@dataclass
class PackageTree:
    """Where a package's files are read from.

    `repo`/`rev`/`prefix` read the superproject tree for a normal directory;
    a submodule package reads its own git object store at the pinned commit.
    """

    name: str
    repo: Path
    rev: str
    prefix: str
    submodule: bool = False
    pin: str | None = None

    def show(self, path: str) -> str | None:
        rel = f"{self.prefix}{path}"
        try:
            if self.submodule:
                return git_at(self.repo, "show", f"{self.pin}:{rel}")
            return show(self.rev, rel)
        except subprocess.CalledProcessError:
            return None

    def grep_words(self, pattern: str) -> str:
        try:
            if self.submodule:
                return git_at(self.repo, "grep", "-I", "-h", "-o", "-E", pattern, self.pin, "--", ".")
            return git("grep", "-I", "-h", "-o", "-E", pattern, self.rev, "--", self.prefix.rstrip("/"))
        except subprocess.CalledProcessError:
            return ""


def load_packages(rev: str) -> tuple[dict[str, Package], dict[str, str]]:
    config = config_values(rev)
    modules = gitmodules(rev)
    pkgs = {}
    entries = ls_tree_entries(git("ls-tree", rev, "debpkgs/"))
    for mode, _kind, oid, path in entries:
        if not path.startswith("debpkgs/") or path.count("/") != 1:
            continue
        d = path.split("/", 1)[1]
        gitlink = None
        gitlinks: list[dict] = []
        pkg_upstream = None

        if mode == "160000":
            sub = ROOT / "debpkgs" / d
            if not (sub / ".git").exists():
                raise SystemExit(
                    f"{d}: submodule at debpkgs/{d} is not initialized; "
                    "run git submodule update --init --recursive"
                )
            try:
                git_at(sub, "cat-file", "-e", f"{oid}^{{commit}}")
            except subprocess.CalledProcessError:
                raise SystemExit(
                    f"{d}: gitlink {oid} is not present in debpkgs/{d}; "
                    f"fetch it with: git -C debpkgs/{d} fetch origin {oid}"
                )
            tree = PackageTree(d, sub, rev, "", submodule=True, pin=oid)
            if tree.show("debian/changelog") is None:
                raise SystemExit(f"{d}: submodule at debpkgs/{d} has no debian/changelog")
            gitlink = oid
            url = modules.get(f"debpkgs/{d}", {}).get("url")
            pkg_upstream = {"repo": url, "ref": oid, "sha": oid, "kind": "submodule"}
        elif mode == "040000":
            tree = PackageTree(d, ROOT, rev, f"debpkgs/{d}/")
            if tree.show("debian/changelog") is None:
                if tree.show("build.sh") is not None or tree.show("debian/control") is not None:
                    raise SystemExit(f"{d}: no debian/changelog — it is the only version source")
                continue
            for lmode, _lkind, loid, lpath in ls_tree_entries(
                git("ls-tree", "-r", rev, f"debpkgs/{d}")
            ):
                if lmode == "160000":
                    relp = lpath[len(f"debpkgs/{d}/"):]
                    url = modules.get(f"debpkgs/{d}/{relp}", {}).get("url")
                    gitlinks.append({"path": relp, "sha": loid, "url": url})
            if gitlinks:
                primary = next((g for g in gitlinks if g["path"] == "src"), gitlinks[0])
                pkg_upstream = {
                    "repo": primary["url"],
                    "ref": primary["sha"],
                    "sha": primary["sha"],
                    "kind": "submodule",
                }
        else:
            continue

        control = tree.show("debian/control") or ""
        paras = control_paragraphs(control)
        binaries = {p["Package"] for p in paras if "Package" in p}
        bdeps, rdeps = set(), set()
        for p in paras:
            for k in ("Build-Depends", "Build-Depends-Arch", "Build-Depends-Indep"):
                if k in p:
                    bdeps |= dep_names(p[k])
            if "Package" in p:
                for k in ("Depends", "Pre-Depends"):
                    if k in p:
                        rdeps |= dep_names(p[k])
        words = tree.grep_words(r"[A-Z][A-Z0-9_]+")
        refs = sorted({w.split(":")[-1] for w in words.split()} & config.keys())
        repo_vars = [v for v in refs if v.endswith("_REPO")]
        ref_vars = [v for v in refs if re.search(r"_(REF|BRANCH|TAG)$", v)]
        if len(repo_vars) > 1 or len(ref_vars) > 1 or bool(repo_vars) != bool(ref_vars):
            raise SystemExit(f"{d}: expected one *_REPO and one *_REF/_BRANCH/_TAG, found {repo_vars + ref_vars}")
        if pkg_upstream is not None and repo_vars:
            raise SystemExit(f"{d}: has both a source submodule and config upstream refs {repo_vars + ref_vars}")
        pkgs[d] = Package(
            name=d,
            version=changelog_version(tree.show("debian/changelog") or ""),
            binaries=binaries,
            build_deps=bdeps,
            config_refs=refs,
            repo_var=repo_vars[0] if repo_vars else None,
            ref_var=ref_vars[0] if ref_vars else None,
            runtime_deps=rdeps,
            gitlink=gitlink,
            gitlinks=gitlinks,
            upstream=pkg_upstream,
        )
    by_binary = {b: p.name for p in pkgs.values() for b in p.binaries}
    for p in pkgs.values():
        p.build_deps = {by_binary[b] for b in p.build_deps if b in by_binary} - {p.name}
        p.runtime_deps = {by_binary[b] for b in p.runtime_deps if b in by_binary} - {p.name}
    return pkgs, config


def resolve_ref(repo: str, ref: str) -> tuple[str, str]:
    if re.fullmatch(r"[0-9a-f]{40}", ref):
        return ref, "commit"
    refs = {}
    for line in git("ls-remote", repo, ref).splitlines():
        sha, name = line.split("\t")
        refs[name] = sha
    for name, kind in ((f"refs/heads/{ref}", "branch"), (f"refs/tags/{ref}^{{}}", "tag"), (f"refs/tags/{ref}", "tag")):
        if name in refs:
            return refs[name], kind
    raise SystemExit(f"could not resolve {ref} on {repo}")


def installed_with(pkgs: dict[str, Package], name: str) -> set[str]:
    """name and every in-repo package apt installs with it."""
    seen, todo = set(), [name]
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n)
            todo.extend(pkgs[n].runtime_deps)
    return seen


def assign_layers(pkgs: dict[str, Package]) -> None:
    """A build runs after every in-repo package its build installs: each build
    dependency and that dependency's Depends, so this run's copy is there to install."""
    done: set[str] = set()

    def visit(name: str, stack: tuple[str, ...]) -> int:
        if name in done:
            return pkgs[name].layer
        if name in stack:
            raise SystemExit(f"build order cycle: {' -> '.join(stack + (name,))}")
        needs = set().union(*(installed_with(pkgs, d) for d in pkgs[name].build_deps)) - {name}
        pkgs[name].layer = 1 + max((visit(n, stack + (name,)) for n in sorted(needs)), default=-1)
        done.add(name)
        return pkgs[name].layer

    for name in pkgs:
        visit(name, ())


def compute_inputs(rev: str = "HEAD", offline: bool = False) -> dict[str, Package]:
    pkgs, config = load_packages(rev)
    build_common = object_id(rev, "scripts/build-common.sh")
    done: dict[str, str] = {}

    def visit(name: str, stack: tuple[str, ...]) -> str:
        if name in done:
            return done[name]
        if name in stack:
            raise SystemExit(f"build-dependency cycle: {' -> '.join(stack + (name,))}")
        p = pkgs[name]
        deps = {d: visit(d, stack + (name,)) for d in sorted(p.build_deps)}
        upstream = p.upstream
        if p.repo_var:
            repo, ref = config[p.repo_var], config[p.ref_var]
            sha, kind = (None, None) if offline else resolve_ref(repo, ref)
            upstream = {"repo": repo, "ref": ref, "sha": sha, "kind": kind}
        p.record = {
            "tree": object_id(rev, f"debpkgs/{name}"),
            "build_common": build_common,
            "config": {k: config[k] for k in p.config_refs},
            "upstream": upstream,
            "build_deps": deps,
        }
        if p.gitlinks:
            p.record["submodules"] = p.gitlinks
        blob = json.dumps(p.record, sort_keys=True, separators=(",", ":")).encode()
        p.hash = hashlib.sha256(blob).hexdigest()[:16]
        done[name] = p.hash
        return p.hash

    for name in pkgs:
        visit(name, ())
    assign_layers(pkgs)
    deepest = max((p.layer for p in pkgs.values()), default=0)
    if deepest >= MAX_LAYERS:
        raise SystemExit(f"build order is {deepest + 1} layers deep (build dependencies and what they install); packages.yml builds {MAX_LAYERS}")
    return pkgs


# --- GitHub state -----------------------------------------------------------


def _get(url: str, token: str | None):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    if token:
        req.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def fetch_releases(repo: str, token: str | None) -> list[dict]:
    out, page = [], 1
    while True:
        batch = _get(f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}", token)
        if not batch:
            return out
        out.extend(batch)
        page += 1


def asset(release: dict | None, name: str) -> dict | None:
    for a in (release or {}).get("assets", []):
        if a["name"] == name:
            return a
    return None


def fetch_inputs(release: dict | None, pkg: str, token: str | None) -> dict | None:
    a = asset(release, f"{pkg}.inputs.json")
    if not a:
        return None
    req = urllib.request.Request(a["url"], headers={"Accept": "application/octet-stream"})
    if token:
        req.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def deb_asset(release: dict | None, pkg: str) -> dict | None:
    for a in (release or {}).get("assets", []):
        if a["name"].startswith(f"{pkg}_") and a["name"].endswith(".deb"):
            return a
    return None


def tag_for(pkg: str, version: str) -> str:
    return f"debpkg/{pkg}/{version.replace('~', '_')}"


@dataclass
class Releases:
    by_tag: dict[str, dict]
    unstable: dict | None

    def versions(self, pkg: str, prerelease: bool) -> list[tuple[str, dict]]:
        prefix = f"debpkg/{pkg}/"
        return [
            (r["tag_name"][len(prefix):].replace("_", "~"), r)
            for r in self.by_tag.values()
            if r["tag_name"].startswith(prefix) and bool(r["prerelease"]) == prerelease and not r["draft"]
        ]


def load_releases(repo: str, token: str | None) -> Releases:
    rels = fetch_releases(repo, token)
    return Releases(
        by_tag={r["tag_name"]: r for r in rels if r["tag_name"].startswith("debpkg/")},
        unstable=next((r for r in rels if r["tag_name"] == UNSTABLE_TAG), None),
    )


def provenance(p: Package, kind: str, version: str) -> dict:
    return {
        "package": p.name,
        "version": version,
        "kind": kind,
        "hash": p.hash,
        "base_version": p.version,
        "inputs": p.record,
    }


# --- plan -------------------------------------------------------------------


def plan(pkgs: dict[str, Package], rels: Releases, stamp: str, token: str | None) -> dict:
    builds, keep, drop = [], [], []
    for name in sorted(pkgs):
        p = pkgs[name]
        release = rels.by_tag.get(tag_for(name, p.version))
        snap = fetch_inputs(rels.unstable, name, token)
        if release is None:
            kind, version = "release", p.version
        else:
            released = fetch_inputs(release, name, token)
            if released and released["hash"] == p.hash:
                if snap:
                    drop.append(name)
                continue
            if snap and snap["hash"] == p.hash and snap["base_version"] == p.version:
                keep.append(name)
                continue
            kind, version = "snapshot", f"{p.version}+snap{stamp}"
        builds.append(
            {
                "pkg": name,
                "kind": kind,
                "version": version,
                "channel": "unstable" if kind == "snapshot" else ("testing" if "~" in version else "stable"),
                "layer": p.layer,
                "hash": p.hash,
                # Only a branch can move between this plan and the build's fetch.
                # Tags and commits are fetched by name, which keeps the tags
                # sfizz's `git describe` needs.
                "upstream_pin": upstream["sha"] if (upstream := p.record["upstream"] or {}).get("kind") == "branch" else "",
                "provenance": json.dumps(provenance(p, kind, version), sort_keys=True),
            }
        )
    current = {a["name"].split(".inputs.json")[0] for a in (rels.unstable or {}).get("assets", []) if a["name"].endswith(".inputs.json")}
    drop += sorted(current - set(pkgs))
    return {"stamp": stamp, "builds": builds, "keep": keep, "drop": sorted(set(drop))}


# --- select -----------------------------------------------------------------


def select(rels: Releases, token: str | None) -> dict:
    names = set()
    for tag in rels.by_tag:
        names.add(tag.split("/")[1])
    for a in (rels.unstable or {}).get("assets", []):
        if a["name"].endswith(".inputs.json"):
            names.add(a["name"][: -len(".inputs.json")])
    chosen = {s: [] for s in SUITES}
    pruned = []
    for name in sorted(names):
        stable = max(rels.versions(name, False), key=lambda vr: _Key(vr[0]), default=None)
        testing = max(rels.versions(name, True), key=lambda vr: _Key(vr[0]), default=None)
        floor = stable[0] if stable else None
        if stable:
            chosen["stable"].append((name, stable[0], deb_asset(stable[1], name)))
        if testing:
            if floor and vercmp(testing[0], floor) <= 0:
                pruned.append(f"{name} {testing[0]} (testing, not above stable {floor})")
            else:
                chosen["testing"].append((name, testing[0], deb_asset(testing[1], name)))
                floor = testing[0]
        snap = fetch_inputs(rels.unstable, name, token)
        if snap:
            if floor and vercmp(snap["version"], floor) <= 0:
                pruned.append(f"{name} {snap['version']} (unstable, not above {floor})")
            else:
                chosen["unstable"].append((name, snap["version"], deb_asset(rels.unstable, name)))
    out = {"suites": {}, "pruned": pruned, "missing": []}
    for suite, items in chosen.items():
        out["suites"][SUITES[suite]] = []
        for name, version, a in items:
            if a is None:
                out["missing"].append(f"{name} {version} ({suite}): release has no .deb asset")
                continue
            out["suites"][SUITES[suite]].append({"pkg": name, "version": version, "url": a["browser_download_url"]})
    return out


class _Key:
    def __init__(self, v: str):
        self.v = v

    def __lt__(self, other: "_Key") -> bool:
        return vercmp(self.v, other.v) < 0


# --- report -----------------------------------------------------------------


REPORT_MAX_COMMITS = 20


def _published(release: dict) -> datetime:
    return datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))


def tag_commit(tag: str) -> str | None:
    """The commit a release's tag points at, from the local clone.

    Release `target_commitish` is no use here: older releases recorded a
    branch name (`main`, `pistomp-v3`), not a commit.
    """
    try:
        return git("rev-parse", "--verify", "-q", f"refs/tags/{tag}^{{commit}}").strip() or None
    except subprocess.CalledProcessError:
        return None


def package_commits(pkg: str, base: str | None, head: str, config_vars: set[str], since: datetime | None) -> list[tuple[str, str]]:
    """Commits on main since the base release that changed what `pkg` is built from.

    That is its debpkgs/<pkg> tree (a submodule pin move counts) and the
    config.sh lines for the variables its files mention. Changes to
    scripts/build-common.sh touch every package and are left out.

    First-parent history, so a merged PR is one line. `since` (the base
    release's publish time) drops what landed on main before the release:
    old releases were tagged on the pistomp-v3 branch, so base..head alone
    also lists main's own copies of work that release already carried.
    """
    rng = [f"{base}..{head}" if base else head, "--first-parent"]
    if since:
        rng.append(f"--since={since.isoformat()}")
    shas = set(git("log", "--format=%H", *rng, "--", f"debpkgs/{pkg}").split())
    if config_vars:
        pattern = r"^(" + "|".join(sorted(config_vars)) + r")="
        shas |= set(git("log", "--format=%H", "-E", "-G", pattern, *rng, "--", "config.sh").split())
    if not shas:
        return []
    out = git("log", "--no-walk=sorted", "--format=%H %s", *shas)
    return [tuple(line.split(" ", 1)) for line in out.splitlines() if line]  # type: ignore[misc]


def _github_repo(url: str | None) -> str | None:
    m = re.match(r"^(?:https://github\.com/|git@github\.com:)([^/]+/[^/]+?)(?:\.git)?/?$", url or "")
    return m.group(1) if m else None


def _upstream_compare(old: dict | None, new: dict | None) -> str | None:
    a = ((old or {}).get("inputs") or {}).get("upstream") or {}
    b = ((new or {}).get("inputs") or {}).get("upstream") or {}
    gh = _github_repo(b.get("repo"))
    if not gh or a.get("repo") != b.get("repo") or not a.get("sha") or not b.get("sha") or a["sha"] == b["sha"]:
        return None
    return f"[upstream](https://github.com/{gh}/compare/{a['sha'][:12]}...{b['sha'][:12]})"


def upstream_drift(rev: str, token: str | None) -> list[dict]:
    """Branch-tracked submodules whose branch has moved past the pin at rev.

    A submodule follows a branch when its .gitmodules entry has `branch =`.
    Its new commits reach no apt channel until the pin moves (the
    update-submodules workflow, or scripts/update-submodules.sh), so they are
    invisible to the channel sections. A lookup that fails is reported in
    the row, not raised: one unreachable remote must not block the report.
    """
    out = []
    for path, sub in sorted(gitmodules(rev).items()):
        if not sub.get("branch"):
            continue
        row = {"path": path, "url": sub.get("url", ""), "branch": sub["branch"], "pin": object_id(rev, path),
               "tip": None, "ahead": None, "commits": [], "error": None}
        try:
            row["tip"] = resolve_ref(row["url"], row["branch"])[0]
        except (SystemExit, subprocess.CalledProcessError) as e:
            row["error"] = f"could not resolve `{row['branch']}`: {e}"
            out.append(row)
            continue
        if row["tip"] == row["pin"]:
            continue
        if gh := _github_repo(row["url"]):
            try:
                cmp = _get(f"https://api.github.com/repos/{gh}/compare/{row['pin']}...{row['tip']}", token)
                row["ahead"] = cmp["ahead_by"]
                row["commits"] = [(c["sha"], c["commit"]["message"].split("\n", 1)[0]) for c in reversed(cmp["commits"])]
            except (OSError, KeyError, ValueError) as e:  # URLError/HTTPError/timeout, or a malformed reply
                row["error"] = f"compare failed: {e}"
        out.append(row)
    return out


# The rolling branch .github/workflows/update-submodules.yml pushes its PR from.
UPDATER_BRANCH = "chore/update-submodules"


def updater_pr(repo: str, paths: list[str], token: str | None) -> dict | None:
    """The open update-submodules PR, with the pin it sets for each of paths.

    None when there is no open PR, or when GitHub cannot be asked: the
    report then lists every unpinned commit itself, which is the safe side.
    """
    owner = repo.split("/")[0]
    try:
        prs = _get(f"https://api.github.com/repos/{repo}/pulls?state=open&head={owner}:{UPDATER_BRANCH}", token)
        if not prs:
            return None
        pr = prs[0]
        pins = {}
        for path in paths:
            entry = _get(f"https://api.github.com/repos/{repo}/contents/{path}?ref={pr['head']['sha']}", token)
            if isinstance(entry, dict) and entry.get("type") == "submodule":
                pins[path] = entry["sha"]
        return {"number": pr["number"], "url": pr["html_url"], "pins": pins}
    except (OSError, KeyError, ValueError) as e:
        print(f"warning: could not read the {UPDATER_BRANCH} PR: {e}", file=sys.stderr)
        return None


def report(rels: Releases, now: datetime, repo: str, token: str | None, main_sha: str,
           drift: list[dict] = (), pr: dict | None = None, commits=package_commits, commit_of=tag_commit) -> str:
    """The pinned "pending" issue: what each stage has that the next one does not.

    Section 1: testing pre-releases above stable. Section 2: unstable
    snapshots (main) above both. Each row links the superproject commits
    between the two (`commit_of` resolves a release tag) and, for git-backed
    packages, the upstream compare between the two pinned commits.
    Section 3: tracked submodule branches ahead of their pin (`drift`, from
    upstream_drift), which no channel carries yet. A row the open updater
    PR (`pr`, from updater_pr) already pins at the tip links that PR instead
    of repeating its commits.
    """
    names = {t.split("/")[1] for t in rels.by_tag}
    names |= {a["name"][: -len(".inputs.json")] for a in (rels.unstable or {}).get("assets", []) if a["name"].endswith(".inputs.json")}
    testing_rows, unstable_rows = [], []
    for name in sorted(names):
        stable = max(rels.versions(name, False), key=lambda vr: _Key(vr[0]), default=None)
        testing = max(rels.versions(name, True), key=lambda vr: _Key(vr[0]), default=None)
        if testing and stable and vercmp(testing[0], stable[0]) <= 0:
            testing = None
        if testing:
            testing_rows.append((name, testing, stable))
        snap = fetch_inputs(rels.unstable, name, token)
        base = testing or stable
        if snap and (not base or vercmp(snap["version"], base[0]) > 0):
            unstable_rows.append((name, snap, base))

    def section(rows, head_label, base_label, render):
        if not rows:
            return ["Nothing pending.", ""]
        table = [f"| Package | {head_label} | {base_label} | Age | Changes |", "| :--- | :--- | :--- | ---: | :--- |"]
        details = []
        for row in rows:
            cells, detail = render(*row)
            table.append("| " + " | ".join(cells) + " |")
            details += detail
        return table + [""] + details

    def links(name, base, head_sha, head_label, old_inputs, new_inputs):
        base_sha = commit_of(tag_for(name, base[0])) if base else None
        config_vars = set(((old_inputs or {}).get("inputs") or {}).get("config") or {})
        config_vars |= set(((new_inputs or {}).get("inputs") or {}).get("config") or {})
        since = _published(base[1]) if base else None
        found = commits(name, base_sha, head_sha, config_vars, since) if head_sha and (base_sha or not base) else None
        parts = []
        if base_sha and head_sha:
            parts.append(f"[diff](https://github.com/{repo}/compare/{base_sha[:12]}...{head_label})")
        if up := _upstream_compare(old_inputs, new_inputs):
            parts.append(up)
        detail = []
        if found is None:
            parts.append("commits unknown")
        else:
            parts.append(f"{len(found)} commit{'s' * (len(found) != 1)}")
            if found:
                detail.append(f"<details><summary><code>{name}</code>: {len(found)} commit{'s' * (len(found) != 1)}</summary>\n")
                for sha, subject in found[:REPORT_MAX_COMMITS]:
                    detail.append(f"- [`{sha[:8]}`](https://github.com/{repo}/commit/{sha}) {subject}")
                if len(found) > REPORT_MAX_COMMITS:
                    detail.append(f"- … {len(found) - REPORT_MAX_COMMITS} more in the diff")
                detail += ["", "</details>", ""]
        return " · ".join(parts), detail

    def testing_row(name, testing, stable):
        tag = tag_for(name, testing[0])
        head_sha = commit_of(tag)
        old = fetch_inputs(stable[1], name, token) if stable else None
        new = fetch_inputs(testing[1], name, token)
        changes, detail = links(name, stable, head_sha, head_sha[:12] if head_sha else "", old, new)
        days = (now - _published(testing[1])).days
        return [f"`{name}`", f"`{testing[0]}`", f"`{stable[0]}`" if stable else "—", f"{days} d", changes], detail

    def unstable_row(name, snap, base):
        old = fetch_inputs(base[1], name, token) if base else None
        changes, detail = links(name, base, main_sha, "main", old, snap)
        asset_ = asset(rels.unstable, f"{name}.inputs.json")
        days = (now - datetime.fromisoformat(asset_["updated_at"].replace("Z", "+00:00"))).days if asset_ and asset_.get("updated_at") else None
        return [f"`{name}`", f"`{snap['version']}`", f"`{base[0]}`" if base else "—", f"{days} d" if days is not None else "—", changes], detail

    lines = [
        "What each apt channel carries that the next one up does not. "
        "**diff** compares pi-gen-pistomp between the two builds; **upstream** compares the pinned source commits. "
        "The commit lists cover `debpkgs/<pkg>` and the package's `config.sh` variables.",
        "",
        "_Maintained by `packages.yml`; edits are overwritten._",
        "",
        "## Testing → stable",
        "",
        "Pre-releases on `trixie-testing` not yet in `trixie`. "
        "Promote with `./scripts/bump-version.sh <pkg> \"...\"`, or supersede with a new `--pre` bump.",
        "",
    ]
    lines += section(testing_rows, "Testing", "Stable", testing_row)
    lines += [
        "## main → released",
        "",
        "Snapshots of `main` on `trixie-unstable` that no release carries yet. "
        "Release with `./scripts/bump-version.sh [--pre] <pkg> \"...\"`.",
        "",
    ]
    lines += section(unstable_rows, "Unstable", "Released", unstable_row)
    lines += [
        "## Upstream → pinned",
        "",
        "Submodules that follow a branch (`branch =` in `.gitmodules`) whose branch has moved past the pin on `main`. "
        "No channel carries these commits until the pin moves: `./scripts/update-submodules.sh <path>`, "
        "or the daily `update-submodules` workflow's PR.",
        "",
    ]
    if pr:
        lines += [f"Open update PR: [#{pr['number']}]({pr['url']}).", ""]
    if not drift:
        lines += ["Nothing pending.", ""]
    else:
        lines += ["| Package | Submodule | Branch | Pinned | Tip | Changes |", "| :--- | :--- | :--- | :--- | :--- | :--- |"]
        details = []
        for d in drift:
            pkg = d["path"].split("/")[1] if d["path"].startswith("debpkgs/") else d["path"]
            gh = _github_repo(d["url"])
            parts = []
            if gh and d["tip"]:
                parts.append(f"[upstream](https://github.com/{gh}/compare/{d['pin'][:12]}...{d['tip'][:12]})")
            if d["ahead"] is not None:
                parts.append(f"{d['ahead']} commit{'s' * (d['ahead'] != 1)}")
            if d["error"]:
                parts.append(d["error"])
            pr_pin = (pr or {}).get("pins", {}).get(d["path"])
            in_pr = bool(pr_pin) and pr_pin == d["tip"]
            if in_pr:
                parts.append(f"pinned at the tip in [#{pr['number']}]({pr['url']})")
            elif pr_pin and pr_pin != d["pin"]:
                parts.append(f"[#{pr['number']}]({pr['url']}) pins `{pr_pin[:12]}`, behind the tip")
            tip = f"`{d['tip'][:12]}`" if d["tip"] else "—"
            lines.append(f"| `{pkg}` | `{d['path']}` | `{d['branch']}` | `{d['pin'][:12]}` | {tip} | {' · '.join(parts)} |")
            if d["commits"] and gh and not in_pr:
                n = len(d["commits"])
                details.append(f"<details><summary><code>{pkg}</code>: {n} commit{'s' * (n != 1)} not pinned</summary>\n")
                for sha, subject in d["commits"][:REPORT_MAX_COMMITS]:
                    details.append(f"- [`{sha[:8]}`](https://github.com/{gh}/commit/{sha}) {subject}")
                if n > REPORT_MAX_COMMITS:
                    details.append(f"- … {n - REPORT_MAX_COMMITS} more in the compare")
                details += ["", "</details>", ""]
        lines += [""] + details
    return "\n".join(lines).rstrip() + "\n"


# --- adopt ------------------------------------------------------------------


def adopt(pkgs: dict[str, Package], rels: Releases, names: list[str], out: Path) -> list[tuple[str, Path]]:
    """Record main's inputs on each package's current release.

    For releases made before .inputs.json existed: without one, plan() cannot
    tell the release is current and keeps a snapshot of it on unstable. Only
    adopt a package whose release really is what main builds today.
    """
    out.mkdir(parents=True, exist_ok=True)
    done = []
    for name in names:
        if name not in pkgs:
            raise SystemExit(f"{name}: no debpkgs/{name}")
        p = pkgs[name]
        tag = tag_for(name, p.version)
        release = rels.by_tag.get(tag)
        if release is None:
            raise SystemExit(f"{name}: {p.version} has no release ({tag}); nothing to adopt")
        if asset(release, f"{name}.inputs.json"):
            raise SystemExit(f"{name}: {tag} already has {name}.inputs.json")
        path = out / f"{name}.inputs.json"
        path.write_text(json.dumps(provenance(p, "release", p.version), indent=2, sort_keys=True) + "\n")
        done.append((tag, path))
    return done


# --- CLI --------------------------------------------------------------------


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPO))
    ap.add_argument("--rev", default="HEAD")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("inputs")
    s.add_argument("--offline", action="store_true", help="skip git ls-remote; validates structure only")
    s.add_argument("pkgs", nargs="*")
    s = sub.add_parser("plan")
    s.add_argument("--stamp", default=datetime.now(timezone.utc).strftime("%Y%m%d%H%M"))
    sub.add_parser("select")
    sub.add_parser("report")
    s = sub.add_parser("adopt")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("pkgs", nargs="+")
    s = sub.add_parser("vercmp")
    s.add_argument("a")
    s.add_argument("b")
    args = ap.parse_args(argv)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")

    if args.cmd == "vercmp":
        print(vercmp(args.a, args.b))
        return 0
    if args.cmd == "inputs":
        pkgs = compute_inputs(args.rev, args.offline)
        wanted = args.pkgs or sorted(pkgs)
        json.dump({n: provenance(pkgs[n], "inputs", pkgs[n].version) | {"layer": pkgs[n].layer} for n in wanted}, sys.stdout, indent=2, sort_keys=True)
        print()
        return 0
    rels = load_releases(args.repo, token)
    if args.cmd == "plan":
        json.dump(plan(compute_inputs(args.rev), rels, args.stamp, token), sys.stdout, indent=2)
    elif args.cmd == "select":
        json.dump(select(rels, token), sys.stdout, indent=2)
    elif args.cmd == "report":
        drift = upstream_drift(args.rev, token)
        pr = updater_pr(args.repo, [d["path"] for d in drift], token) if drift else None
        sys.stdout.write(report(rels, datetime.now(timezone.utc), args.repo, token, git("rev-parse", "HEAD").strip(),
                                drift=drift, pr=pr))
        return 0
    elif args.cmd == "adopt":
        for tag, path in adopt(compute_inputs(args.rev), rels, args.pkgs, args.out):
            print(f"{tag}\t{path}")
        return 0
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
