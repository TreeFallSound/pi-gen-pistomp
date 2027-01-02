# The apt repository

Pedals update from an apt repository on GitHub Pages. `.github/workflows/packages.yml` builds and publishes it on every push to `main` and every night. To release something, read `releasing.md`; this page is how the pipeline works.

## Release channels

| Suite | Fed by | Example | Who follows it |
| --- | --- | --- | --- |
| `trixie` | a changelog bump to a plain version | `1.9.22-8` | every pedal |
| `trixie-testing` | a changelog bump to a `~` version | `1.9.22-9~pre1` | testers and testing images |
| `trixie-unstable` | `main`, automatically | `1.9.22-9~pre1+snap202612141532` | opt-in only; no image ships it |

A pedal lists its suite and every suite above it in this table, and apt installs the highest version. `~` sorts below the release it precedes, and a snapshot sorts between the entry it extends and the next bump:

```
1.9.22-8 < 1.9.22-8+snap… < 1.9.22-9~pre1 < 1.9.22-9~pre1+snap… < 1.9.22-9
```

So each release supersedes the pre-releases and snapshots before it, and test pedals return to stable packages without help. Versions that a more stable suite has passed are pruned when the repo is published.

### Changing a pedal's channel

Use the Channel menu in `pistomp-recovery`. It offers all three, and going down a channel also reinstalls the packages the lower one offers. Over SSH, or on an older recovery, `sudo ~/extras/set-release-channel.sh testing|stable|status` handles the first two.

A channel is only a file: `pistomp.list`, plus `pistomp-testing.list`, plus `pistomp-unstable.list` in `/etc/apt/sources.list.d/`. Unstable needs all three. Deleting a file by hand leaves the channel but keeps its packages until a release passes them, because apt never downgrades on its own.

A pedal flashed before OTA existed has no `/etc/apt/sources.list.d/pistomp.list`. Create it with `deb [arch=arm64 trusted=yes] https://treefallsound.github.io/pi-gen-pistomp trixie main`.

## Pipeline

```
plan        channels.py: release, snapshot, skip or held, per package
build-0/1   build-package.yml, in build-dependency order
release     publish-builds.sh: debpkg/<pkg>/<ver> Releases; snapshots go to the rolling `unstable` Release
publish     publish-apt-repo.yml: rebuild all three suites, force-push gh-pages
promotion   rewrite the pinned "Pending promotion" issue
```

**`pi-stomp` and `pistomp-recovery` release without a commit here.** Their `debian/` is in their own repo, and CI there starts this workflow when it passes on `main` (`source-repos.md`). A release builds the commit that added the version, so later merges stay out of it. Every run, whatever started it, publishes what it finds on those branches, except a commit whose CI failed.

**A failed CI holds a package back.** This covers every package that follows a branch of one of our own repos. Its last snapshot stays up, and the run's summary names it. CI that is still running doesn't hold it, because **Publish** starts this workflow from inside that run.

Pull requests run `plan` and `build` only. A failed build publishes nothing for that package, and the next run plans it again. To rebuild the index alone, run `publish-apt-repo.yml` by hand.

**What gets rebuilt.** `scripts/channels.py` hashes each package's inputs, and builds a snapshot when the hash differs from both its release and its current snapshot. The inputs are:

- the git tree of `debpkgs/<pkg>`;
- `scripts/build-common.sh`;
- the value of each `config.sh` variable the package's files mention;
- the commit its source points at now, which is how a run notices a branch that moved;
- the hashes of its build dependencies in this repo. The workflow has two build layers, so a longer chain is an error.

The hash does not see Debian's own packages, or PyPI packages installed without a pin. To pick those up, bump the package.

**Build dependencies** come from the same run, or from our apt repo in the same channel or a more stable one. A release never links against a snapshot.

**Provenance.** `apt show <pkg>` on a pedal prints `Pistomp-Inputs`, `Pistomp-Source-Commit` and, for git sources, `Pistomp-Upstream-Commit`. The Release carries the full record as `<pkg>.inputs.json`. Never read a version from an asset's file name, because GitHub rewrites `~`. Release tags write `~` as `_`.

**`gh-pages` is rebuilt from the GitHub Releases each time and force-pushed as one commit.** Keeping history would add gigabytes of `.deb`s a month. `imager/` is carried forward. The Imager manifest deploy in `build-image.yml` shares the `gh-pages` concurrency group, so neither job drops the other's push.

**Changelogs.** `scripts/publish-changelogs.sh` copies each published `.deb`'s changelog to `changelogs/` and adds a `Changelogs:` line to every `Release`. That is all `apt-get changelog <pkg>` needs, and it is how recovery shows what an update changes. Every publish covers every package in the suites, so old ones need no rebuild.

Suite names are in both `config.sh` and `SUITES` in `scripts/channels.py`; keep them the same.

## Apt sources in an image

`stage2/00-dummy-packages/01-run.sh` writes `pistomp.list`, the same source pedals use. A testing build adds `pistomp-testing.list`, which stays in the image on purpose. If `overrides/` has packages, the build adds a local source at priority 1001, and `stage2/05-pistomp/05-run.sh` removes it before the image is finished.

The repo is not signed: sources use `trusted=yes`.
