# Custom packages

Each `debpkgs/<pkg>` builds one arm64 `.deb`.

```bash
./build-package-docker.sh <pkg>          # always rebuilds → overrides/; --source <dir> builds your checkout of the repo in `source`
scp overrides/<pkg>_*_arm64.deb pistomp@pistomp.local:/tmp/
ssh pistomp@pistomp.local "sudo apt-get install -y /tmp/<pkg>_*_arm64.deb"
```

Most packages take effect at the next boot. `pi-stomp` has its own steps, in that repo's `docs/releasing.md`.

## Where the source comes from

`debpkgs/<pkg>/source` names a git repo and what to build from it:

```ini
git = https://github.com/BlokasLabs/amidithru.git
commit = e4b2527d0a297ee2abec762bac2613ead004d829
```

- **`commit`** pins it, for code other people publish. To update, change the SHA.
- **`branch`** follows it, for our own repos. Nothing here changes when it moves; the next `packages` run builds it.

**Where `debian/` is decides who owns the version.** If `debpkgs/<pkg>/debian/` exists, it is copied over the source's own: our files win, files only upstream has stay, and the version is bumped here. If it does not, the source repo must be a standard Debian source tree, and a new `debian/changelog` version on its `main` is a release. `pi-stomp` and `pistomp-recovery` work this way; `docs/source-repos.md` has the setup.

A package with no `source` file has its source here, or an older `build.sh` that fetches a URL and ref from `config.sh`.

## How a package builds

If `build.sh` exists, it runs. Otherwise `scripts/source-tree.sh` prepares the tree and `scripts/build-deb.sh` runs `dpkg-buildpackage` in it. A `build.sh` sources `scripts/build-common.sh`, which provides:

- every `config.sh` variable, `WORKDIR` and the output directory `CACHE_DIR`;
- `sync_upstream <repo> <ref> <dir>`: a clean checkout. CI pins it to the commit it planned;
- `move_to_cache [dir]`: moves the built `.deb` to the output directory;
- `stage_control <src> <dest>`: writes the binary control file, with the version from the changelog, for packages built with `dpkg-deb`.

mod-ui is the odd one out: it needs `tornado==4.3`, which does not run on the system Python 3.13, so it ships its own Python 3.11 venv.

## Rules

- The version lives in `debian/changelog` only. Change it with `scripts/bump-version.sh`; `docs/releasing.md` says when.
- Ship units and drop-ins in `/usr/lib/systemd/system` and data in `/usr/lib/pistomp`. A file under `/etc` can cause a conffile prompt, which hangs recovery's unattended upgrade, and it hides later versions of ours. `/etc` belongs to the pedal's owner. The exception is a file that must replace a distro file of the same name, such as `rpi-brcmfmac.conf` in `pistomp-wifi`.
- `postinst` must not restart audio services. Run `daemon-reload` and let the change take effect at the next boot. Enable a new unit with `ln -sf` in `postinst`, so that deployed pedals get it.
- When a package needs a new file or command from another, depend on the version that added it.

## Adding a package

1. Create `debpkgs/<pkg>/debian/` with `control`, `changelog` and `rules`. For a custom build, copy `docs/package-template/build.sh`.
2. Name the source in `debpkgs/<pkg>/source`, unless it is in this repo.
3. To ship it in the image, add its name on its own line to `PISTOMP_PACKAGES` in `stage2/05-pistomp/02-run.sh`.
4. For third-party software, add a row to the core components table in `THIRD_PARTY_LICENSES.md`. If it replaces a plugin from `lv2plugins.tar.gz`, update the plugin section too.

**Merging a new package releases it.** Start at a `~` version, such as `1.0.0-1~pre1`, to keep it off stable pedals.
