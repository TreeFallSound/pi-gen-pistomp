# OTA Updates via GitHub Pages apt Repository

pistompOS devices receive package updates via a GitHub Pages-hosted apt
repository. `.github/workflows/packages.yml` builds every `debpkgs/<pkg>`
whose inputs changed, publishes GitHub Releases, and rebuilds the apt index
on `gh-pages` — on every push to `main` and nightly.

## Pipeline

```
push to main / nightly
  → plan      scripts/channels.py: per package, release | snapshot | skip
  → build     build-package.yml, in build-dependency layers
  → release   debpkg/<pkg>/<ver> Releases (trixie / trixie-testing)
              rolling `unstable` Release (trixie-unstable)
  → publish   publish-apt-repo.yml: rebuild 3 suites, force-push gh-pages
  → promotion pinned "Pending promotion" issue

device /etc/apt/sources.list.d/pistomp*.list  →  apt update  →  apt upgrade
```

## Release channels

The apt repository serves three suites from the same gh-pages site:

| Suite | Fed by | Who follows it |
| :--- | :--- | :--- |
| `trixie` | changelog bump to a plain version | Every flashed device (production) |
| `trixie-testing` | changelog bump to a `~` version | Test devices that opt in; testing images |
| `trixie-unstable` | `main` HEAD, automatically | Devices that opt in by hand; no image |

Stable and testing are decided entirely by the **version in
`debian/changelog`**: a `~` anywhere in the version (Debian's pre-release
marker — `1.2-4~pre1` sorts *below* `1.2-4`) publishes the GitHub Release with
`prerelease: true`, and the publish step routes it into `trixie-testing`.

```bash
./scripts/bump-version.sh --pre <pkg> "What changed."   # 1.2-3 → 1.2-4~pre1
./scripts/bump-version.sh --pre <pkg> "More changes."   # → 1.2-4~pre2
./scripts/bump-version.sh <pkg> "Release."              # → 1.2-4 (promote)
```

Promoting to production is a plain (non-`--pre`) bump to the final version,
which supersedes every `~preN` build on both channels.

### Unstable: main HEAD

Anything merged to `main` without a bump is built as a snapshot: the top
changelog entry plus `+snap<UTC YYYYMMDDHHMM>`. That sorts above the entry it
extends and below the next bump of either kind:

```
1.9.22-8 < 1.9.22-8+snap… < 1.9.22-9~pre1 < 1.9.22-9~pre1+snap… < 1.9.22-9
```

so the next `~preN` or release supersedes the snapshots without anyone
cleaning up. A package is snapshotted only when its **input hash** differs
from its release's and from its current snapshot's. `scripts/channels.py`
computes the hash from:

- the git tree of `debpkgs/<pkg>` and of `scripts/build-common.sh`;
- for a submodule package, its pinned commit SHA (or the pins of source
  gitlinks under the package directory); see `docs/package-submodules.md`;
- the values of the `config.sh` variables the package's files mention,
  scraped, so nobody maintains a list;
- the upstream commit its ref resolves to (`git ls-remote`), so the nightly run
  catches upstream branches that moved;
- the hashes of its in-repo build dependencies, so a `hylia` change rebuilds
  `mod-host-pistomp` and an `lg-pistomp` change rebuilds `lcd-splash`,
  `pi-stomp` and `pistomp-recovery`.

What the hash does not see: Debian's own build dependencies, and PyPI
packages that `debian/rules` installs without a pin. A package whose inputs
did not change is never rebuilt to pick those up; bump it, or change it.

Snapshots live on one rolling GitHub prerelease tagged `unstable`, one `.deb`
and one `<pkg>.inputs.json` per package, replaced in place. A package drops
off `trixie-unstable` when its inputs match its release again (typically the
run that releases it).

### Provenance

Every `.deb` built by `packages.yml` carries three control fields, so
`apt show <pkg>` on a device says what it was built from:

| Field | Value |
| :--- | :--- |
| `Pistomp-Inputs` | input hash |
| `Pistomp-Source-Commit` | pi-gen-pistomp commit |
| `Pistomp-Upstream-Commit` | upstream commit (git-backed packages) |

Its GitHub Release carries the full input record as `<pkg>.inputs.json`, which
is also what the next run's plan compares against. Releases published before
this pipeline have no `.inputs.json`; those packages stay on `trixie-unstable`
until their next release.

GitHub rewrites characters such as `~` in asset filenames
(`jack2-pistomp_1.9.22-9.pre1_arm64.deb`), so versions are always read from
the release tag or the `.inputs.json`, never an asset name. Release **tags**
encode `~` as `_` (git forbids `~` in refnames: `debpkg/pi-stomp/3.3.0_rc1-1`);
the release name, the `.deb` and the apt repo keep the real version.

### Stale pre-releases

A `~` version that stable has already passed, or a snapshot that a release has
passed, is **pruned** when the repo is published: no device would install it.
The pinned GitHub issue **"Pending promotion"**, which every `packages.yml`
run rewrites, lists what is waiting:

- each `~` version still above stable, with its age;
- each `trixie-unstable` snapshot above every release of its package, i.e.
  what `main` has that no release carries;
- each submodule that follows a branch (`branch =` in `.gitmodules`) whose
  branch has moved past its pin: commits no channel carries until the pin
  moves.

Each row links a pi-gen-pistomp compare between the two builds, an upstream
compare when the pinned source commit moved, and the commits that touched
`debpkgs/<pkg>` or the package's `config.sh` variables. Promote or supersede;
nothing does that automatically.

### Opting a device into testing or unstable

Add the suite *alongside* the production line. Unstable needs testing too:
a snapshot of a package whose latest release is a `~` version extends that
version, and a device on unstable should get the release when its inputs
catch up.

```bash
URL=https://treefallsound.github.io/pi-gen-pistomp
echo "deb [arch=arm64 trusted=yes] $URL trixie-testing main" \
  | sudo tee /etc/apt/sources.list.d/pistomp-testing.list
echo "deb [arch=arm64 trusted=yes] $URL trixie-unstable main" \
  | sudo tee /etc/apt/sources.list.d/pistomp-unstable.list    # unstable only
sudo apt-get update
```

`pistomp-recovery` refreshes every `pistomp*.list`, so its Update packages
menu follows the same channels.

With several sources, apt picks the highest version — and since `~` versions
sort below their final release, a test device automatically converges back
onto the production package the moment the real release ships. To leave
the channel, delete `pistomp-testing.list`; already-installed pre-release
packages are replaced at the next production release (apt won't downgrade
on its own).

### Pre-release images

Images follow the stable and testing apt channels, selected by `IMG_CHANNEL`
(`stable`/`testing`). No image ships `trixie-unstable`:

| How you build | Channel |
| :--- | :--- |
| `./build-docker.sh -f` | stable |
| `./build-docker.sh -f --pre` (or `IMG_CHANNEL=testing`) | testing |
| CI tag `release/3.4.0` | stable |
| CI tag `release/3.4.0-rc1` | stable |
| CI tag `release/3.4.0-pre1` (`-testing`/`-pre`/`-beta`/`-alpha` suffix) | testing |

A testing-channel image build (a) enables `trixie-testing` during the build so
pre-release packages land in the rootfs, (b) ships `pistomp-testing.list` so
the flashed device stays on the pre-release channel, and (c) marks the output
name (`<date>-pistompOS-pre.img` locally, the tag version in CI).

CI has a third *image* track that is not an apt channel: `-rc<N>` builds from
the stable suite, so a release candidate installs exactly what the release it
precedes will install. It is published as a GitHub **prerelease** all the same,
under its own `imager/pistomp-rc.json` manifest. A prerelease is ignored by
`releases/latest`, so download links and the stable imager manifest stay
production-only automatically. Full table in `docs/RELEASE.md`.

**Promotion is a rebuild, not a re-upload**: CI builds from source on every
tag, so a `release/<version>` tag on the same commit as a `-pre1` tag produces
a genuine stable image — that build reads `trixie` alone. Only the built
testing `.img.xz` holds `~` packages and the testing sources line; never rename
or re-upload that file. The rebuild does install different package versions
from the image you tested, so promote the packages first (plain
`bump-version.sh` drops the `~preN` suffix) if a package is what you tested.

## Workflows

| File | Trigger | What it does |
| :--- | :--- | :--- |
| `.github/workflows/packages.yml` | push to `main`, nightly cron, PRs, dispatch | Orchestrator: plan, build, release, publish, promotion issue. PRs run plan and build only, so a PR shows what its merge would build. One queued run at a time on `main`. |
| `.github/workflows/build-package.yml` | `workflow_call` | Builds one package and uploads it as an artifact. In-repo build deps come from earlier layers of the same run or from our apt repo, restricted to the build's own channel or a more stable one. Snapshots get a generated changelog entry; branch upstreams are fetched at the hashed commit (`UPSTREAM_PIN`). Checks the built version and stamps provenance. |
| `.github/workflows/publish-apt-repo.yml` | called by `packages.yml`, or dispatch | `scripts/channels.py select` picks each suite's `.deb`s from the releases; reprepro builds the repo from scratch; `imager/` is carried forward; one orphan commit is force-pushed to `gh-pages`. |

### Why gh-pages is force-pushed

Each publish used to commit the changed `.deb`s on top of gh-pages history,
and git cannot delta-compress `.deb`s. That was slow growth while releases
were rare; nightly snapshots of `mod-ui` (43 MB), `pi-stomp` (32 MB) and
`pistomp-recovery` (22 MB) would add gigabytes a month to a repo GitHub
already counted at 1.4 GB. The repo is now rebuilt from the GitHub Releases
(the real store) every time and pushed as a single commit, so gh-pages holds
only the current ~250 MB. `build-image.yml`'s manifest deploy shares the
`gh-pages` concurrency group, so its push never lands between a publish's read
of `imager/` and its force-push.

## Build-time vs runtime apt sources

The image build installs custom packages directly from the GitHub Pages apt
repo — no local package building required. `stage2/00-dummy-packages/01-run.sh`
writes `pistomp.list` pointing at `APT_REPO_URL` (defined in `config.sh`) as
the primary source.

A testing-channel build (`./build-docker.sh --pre`, or `IMG_CHANNEL=testing`)
also writes `pistomp-testing.list` for the `trixie-testing` suite — used at
build time *and* deliberately shipped in the image, so devices flashed from a
pre-release image keep following the pre-release channel over OTA.

If `overrides/` contains locally-built `.deb` overrides (produced by
`build-package-docker.sh`), `build-docker.sh` runs `scripts/setup-apt-repo.sh`
first to generate `cache/apt-repo/`, and `01-run.sh` adds it as a
higher-priority source (`Pin-Priority: 1001`) via `pistomp-local.list`. This
lets you test a locally-modified package without publishing a release.
`build-docker.sh` refuses to build a **production** image while `overrides/`
contains a pre-release (`~` version) package — pass `--pre` or remove it.

`stage2/05-pistomp/05-run.sh` removes the local override files
(`pistomp-local.list` and the preferences pin) before the image is
finalized. A production image carries only `pistomp.list` pointing at
`APT_REPO_URL` — no dead `file://` source, OTA works out of the box.

## Releasing: `debian/changelog` is the only trigger

A package is released when the top `debian/changelog` version has no
`debpkg/<pkg>/<ver>` release yet. Nothing else releases anything.

```bash
./scripts/bump-version.sh <pkg> "Description of change."          # production
./scripts/bump-version.sh --pre <pkg> "Description of change."    # pre-release channel
```

A PR that changes a package without a bump is normal: the change goes to
`trixie-unstable` only. `validate-packages.sh` fails a PR whose new version
does not sort above the old one.

## Packages

`packages.yml` builds and publishes every `debpkgs/<pkg>` — an ordinary
directory or a git submodule checked out at the same path (see
`docs/package-submodules.md`):

| Package | Notes |
| :--- | :--- |
| `hylia` | Plain make; no pistomp deps |
| `jack2-pistomp` | waf, libdb5.3-dev, quilt |
| `mod-host-pistomp` | Build-dep on `hylia` (fetched from Releases automatically) |
| `amidithru` | libasound2-dev |
| `mod-midi-merger` | cmake, libjack-dev |
| `mod-ttymidi` | libjack-dev, libasound2-dev |
| `sfizz-pistomp` | cmake, lv2-dev, libsamplerate0-dev |
| `fluidsynth-headless` | cmake, many audio libs |
| `lcd-splash` | Binary-only (`dpkg-deb`); build-dep on `lg` (fetched from Releases) |
| `lg` | lgpio; needed at compile time by `lcd-splash` |
| `jack-capture` | libjack-dev, libsndfile1-dev, liblo-dev |
| `libfluidsynth2-compat` | Symlink shim (`dpkg-deb`); no build deps |
| `browsepy` | python3, uv |
| `touchosc2midi` | python3, uv, Cython<3.1, pyliblo3 |
| `mod-ui` | python3, uv, make, libjack-dev |
| `pi-stomp` | python3, uv |
| `pistomp-recovery` | python3, uv, swig, SDL2/freetype headers |
| `rpi-preseed` | Pure shell; upstream `dpkg-buildpackage` |
| `jackbridge` | Shell scripts only; git |
| `ffmpeg-pistomp` | cmake, many codec libs |
| `cabsim-lv2` | cmake, lv2-dev |
| `veja-bass-cab-lv2` | cmake, lv2-dev |
| `veja-1960-cab-lv2` | cmake, lv2-dev |
| `ratatouille-lv2` | Repackages the upstream arm64 release; curl, xz-utils |
| `pistomp-usb-automount` | udev rule + shell script; no compilation |
| `pistomp-bluetooth` | systemd drop-in only; no compilation |
| `pistomp-wifi` | modprobe.d conf file; no compilation |
| `pistomp-memory` | zram swap unit, rpi-swap drop-in, and spidev buffer holder unit; no compilation |
| `pistomp-audio` | resolver + systemd unit; no compilation |

## Adding a new package to OTA

1. Create `debpkgs/<pkg>/` with `build.sh`, `debian/`, and a `debian/changelog` entry. `packages.yml` discovers it.
2. Add the package to `stage2/05-pistomp/02-run.sh`'s `apt-get install` list (factory baseline).

The first changelog entry has no release, so merging releases it — to
`trixie-testing` if the version has a `~`, else `trixie`. A stable image skips
a package with no stable release.

## Testing a local package build

```bash
./build-package-docker.sh <pkg>
# .deb lands in overrides/
./build-docker.sh -f
# image build uses it via the high-priority local override
```

Remove the `.deb` from `overrides/` to revert to the published version.

## One-time setup (GitHub Pages)

The `publish-apt-repo.yml` workflow creates the `gh-pages` branch on first
run. After the first workflow run, enable Pages:

> Repo Settings → Pages → Source → Deploy from a branch → `gh-pages` / `/(root)`

## Upgrading a pre-OTA device

Devices flashed before `pistomp.list` was baked in need the source added once:

```bash
ssh pistomp@pistomp.local
echo "deb [arch=arm64 trusted=yes] https://treefallsound.github.io/pi-gen-pistomp trixie main" \
  | sudo tee /etc/apt/sources.list.d/pistomp.list
sudo apt-get update
sudo apt-get install --only-upgrade pistomp-recovery
```

If a stale `file:/pistomp-cache/apt-repo` source is present, remove it first:

```bash
sudo rm -f /etc/apt/sources.list.d/pistomp-local.list
```

## GPG signing (future)

The `trusted=yes` flag skips signature verification. To sign the repo later:

1. Generate a GPG key and export the public key to `pistomp-archive-keyring.gpg`.
2. Install the keyring during image build (`stage2/05-pistomp/01-run.sh`).
3. Change the source line to `signed-by=/usr/share/keyrings/pistomp-archive-keyring.gpg`.
4. Sign `dists/*/Release` (all three suites) in `publish-apt-repo.yml` with `gpg --detach-sign`.
