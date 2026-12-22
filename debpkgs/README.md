# Custom packages

Each `debpkgs/<pkg>` builds one arm64 `.deb`. It is an ordinary directory or a git submodule; `docs/package-submodules.md` describes both.

```bash
./build-package-docker.sh <pkg>          # always rebuilds → overrides/
scp overrides/<pkg>_*_arm64.deb pistomp@pistomp.local:/tmp/
ssh pistomp@pistomp.local "sudo apt-get install -y /tmp/<pkg>_*_arm64.deb"
```

Most packages take effect at the next boot. `pi-stomp` has its own steps, in that repo's `docs/releasing.md`.

## How a package builds

If `build.sh` exists, it runs. Otherwise the package is a standard Debian source tree and `scripts/build-deb.sh` runs `dpkg-buildpackage`. A `build.sh` sources `scripts/build-common.sh`, which provides:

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
2. Pin the source: a submodule at `debpkgs/<pkg>/src`, or a URL and ref in `config.sh`.
3. To ship it in the image, add its name on its own line to `PISTOMP_PACKAGES` in `stage2/05-pistomp/02-run.sh`.
4. For third-party software, add a row to the core components table in `THIRD_PARTY_LICENSES.md`. If it replaces a plugin from `lv2plugins.tar.gz`, update the plugin section too.

**Merging a new package releases it.** Start at a `~` version, such as `1.0.0-1~pre1`, to keep it off stable pedals.
