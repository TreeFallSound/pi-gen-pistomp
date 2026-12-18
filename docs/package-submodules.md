# Submodule-backed packages

A package lives at `debpkgs/<pkg>`. That entry can be an ordinary directory in
this repo, or a git submodule checked out at the same path. The release
pipeline treats both the same way: one package per `debpkgs/<pkg>` entry,
never recursive package discovery.

## The model

Three primitives, only one of which is a real branch in the pipeline:

1. **Package boundary: `debpkgs/<pkg>` is the package.** A gitlink below a
   package (for example `debpkgs/<pkg>/src`) is an input, not a package. A
   package's files live in whichever repo owns `debpkgs/<pkg>`'s tree: this
   repo for an ordinary directory, or the submodule repo for a gitlink.
2. **Recipe: default or `build.sh`.** If `debpkgs/<pkg>/build.sh` exists
   (wherever the packaging repo is), the build runs it. Otherwise the default
   standard-Debian recipe runs:
   - source root = the package root, except `src/` when `src` is a gitlink;
   - packaging = `debian/` from the source root, or `debian/` from
     `debpkgs/<pkg>/debian` copied over a copy of a `src/` pin (our files win;
     files only upstream ships, such as `copyright`, stay), as every
     `cp -r debian <upstream>` `build.sh` already does;
   - `dpkg-buildpackage -b -us -uc` in a temp copy under `$WORKDIR`.
3. **Version owner: derived from git.** The changelog is always
   `debpkgs/<pkg>/debian/changelog`. The git repository that owns that file
   owns the bump: the superproject for a directory package, the submodule for
   a gitlink package.

No source-mode flag or maturity field is stored anywhere. All forms are just
files in different places:

| Form | Layout | Recipe | Bump owner |
| :--- | :--- | :--- | :--- |
| Local/in-tree | ordinary dir with source + `debian/` | default or `build.sh` | superproject |
| Source-only dependency | ordinary dir with `debian/` + gitlink `src/` | default (or `build.sh`) | superproject |
| Upstream Debian repo | gitlink at `debpkgs/<pkg>` with `debian/` | default | dependency repo |
| Upstream custom build | gitlink at `debpkgs/<pkg>` with `build.sh` | `build.sh` | dependency repo |
| Unpinned external | ordinary dir with `debian/` + config URL/ref + `build.sh` | `build.sh` (fetches) | superproject |

`src/` is special only when it is a gitlink (a submodule); an ordinary `src/`
directory in a source tree is not a source-root signal. A fully-packaged
submodule's own internal submodules are checked out recursively by Git and
built from the pinned commit like any other source tree.

## Input hashing and provenance

`scripts/channels.py` hashes the package tree with `git rev-parse <rev>:debpkgs/<pkg>`:

- For a directory package, that is a recursive tree object, so a changed file
  or a changed nested gitlink SHA changes the hash.
- For a submodule package, that is the pinned commit SHA. Any commit in the
  dependency repo changes the hash and rebuilds that one package.
- Config fetch pins still hash the values of the `config.sh` variables the
  package's files reference, plus the resolved upstream commit.
- Build dependencies are hashed recursively, as before.

Package discovery reads `debpkgs/*` entries from Git's tree modes, not from
`find`:

- mode `160000` is a submodule package. Its metadata and build files are read
  from the submodule's git object store at the pinned commit; an uninitialized
  submodule or missing pin is a hard error.
- mode `040000` is a directory package.
- gitlinks *inside* a directory package are recorded in the input record under
  `submodules` and the primary one (preferring `src`) sets `upstream` with
  `kind: "submodule"`.

`scripts/stamp-deb.sh` writes `Pistomp-Upstream-Commit` from
`inputs.upstream.sha`, so both submodule forms carry the pinned source commit
on the `.deb` with no extra control fields. Direct packages keep the existing
input-record shape and hashes.

## Bumping and advancing pins

`scripts/bump-version.sh <pkg>` resolves the repo that owns
`debpkgs/<pkg>/debian/changelog`:

- packaging in the superproject: edits the changelog in place, as before;
- packaging in a submodule: edits the changelog inside the submodule and
  prints the two commits needed (submodule commit, then superproject gitlink
  commit).
- a repo with its own `tools/release.py` (pi-stomp): refuses, since that
  repo generates its `debian/changelog` and its CI rejects a hand-written entry.

`scripts/update-submodules.sh` handles pins, for both fully-packaged
`debpkgs/<pkg>` gitlinks and source-only `debpkgs/<pkg>/src` gitlinks:

```bash
./scripts/update-submodules.sh debpkgs/pistomp-recovery          # tracked branch tip
./scripts/update-submodules.sh debpkgs/pistomp-recovery 0a1b2c3  # explicit ref
./scripts/update-submodules.sh --all                             # every tracked branch
```

A `.gitmodules` entry with `branch = <name>` is auto-tracked; no branch means
a manual pin. The `update-submodules` workflow runs `--all` daily and keeps a
single PR (branch `chore/update-submodules`) up to date with the moved pins.
Merging it goes through the normal plan/build/release pipeline.

PRs opened with the default `GITHUB_TOKEN` do not trigger other workflows, so
that PR would get no `validate` or `plan` run. Set the repository secret
`SUBMODULE_UPDATE_TOKEN` (a fine-grained token or GitHub App token with
contents and pull-requests write) and the workflow uses it instead.

Release semantics:

- if the new submodule commit carries a bumped `debian/changelog`, merging
  releases that version;
- if the changelog version is unchanged, merging produces a `trixie-unstable`
  snapshot;
- for source-only dependencies, the superproject's `debian/changelog` remains
  the release gate.

`scripts/pin-releases.sh` lists the releases the staged pins would publish (a
fully packaged gitlink whose top `debian/changelog` version changed), and
`update-submodules.sh` prints them. The updater PR's title starts with
`Release <pkg> <ver>` when its pins include one, so a release never passes for
a routine pin bump. To release on purpose, pin the dependency's release tag in a
PR of its own (pi-stomp tags `vX.Y.Z` on its `main`), which also keeps commits
that landed after the release out of it.

## CI and tooling

- Every checkout that reads `debpkgs/` uses `actions/checkout` with
  `submodules: recursive`: `packages.yml` plan and release, `build-package.yml`,
  `validate-packages.yml`, and `build-image.yml`.
- `build-package.yml` and `build-package-docker.sh` run
  `scripts/build-deb.sh <pkg>` instead of assuming `debpkgs/<pkg>/build.sh`.
- Jobs that run in a container (`build-package.yml` uses `debian:trixie`)
  must install `git` before `actions/checkout`. Without it, checkout falls
  back to the REST API tarball, which cannot fetch submodules.
- `build-docker.sh` and `build-package-docker.sh` initialize submodules before
  using the package tree or starting Docker.
- `scripts/check-packages.sh` and `validate-packages.sh` discover package
  controls with the package-depth glob `debpkgs/*/debian/control`, so an
  upstream repo's internal `debian/control` inside a `src` submodule is never
  treated as our package.
- `validate-packages.sh` check 2 extracts package names from both bare gitlink
  paths (`debpkgs/<pkg>`) and changed files below them, and reads the base
  changelog through the base gitlink SHA (fetching the base pin into the
  checked-out submodule when needed). If that pin cannot be read, the check
  fails rather than reporting the package as new.

## Migration path

Promotion between forms does not change the package name, release tags,
channels, or the `02-run.sh` install list:

1. Move only the source into a dependency repo: `git submodule add <url>
   debpkgs/<pkg>/src`, remove the `sync_upstream` call/config refs and let the
   default recipe overlay `debian/` (or keep `build.sh`).
2. Move packaging into the dependency repo: replace the `debpkgs/<pkg>`
   directory with a gitlink to that repo; leave the package's `debian/` and
   optional `build.sh` at the repo root.
3. Unpinned third-party deps can stay on `config.sh` fetching until they are
   worth pinning; nothing forces a migration.

A migration changes the package's input hash (its tree becomes a pin, its
upstream record gains `kind: "submodule"`), so the merge produces one
`trixie-unstable` snapshot of the same version. `trixie` and `trixie-testing`
do not change until the next changelog bump. For `pistomp-recovery`, the old
and new builds had identical control fields, maintainer scripts and file
lists. The only content differences came from the build directory's name:
the venv paths in shebangs, `activate` and `direct_url.json`, the `RECORD`
hashes of those scripts, and the debug-link build IDs of two compiled
extensions. `postinst` rewrites the shebangs on the device.

Limits: one package per `debpkgs/<pkg>` entry (no submodule containing
multiple `debpkgs/*`), and the updater only advances gitlinks listed in the
superproject's `.gitmodules`; an internal submodule of a dependency repo is
that repo's responsibility.
