# Building an image

You need Docker and about 20 GB of free disk. The build runs in an arm64 container, so Apple Silicon and arm64 Linux need nothing else. On x86_64 Linux, install `qemu-user-static` and `binfmt-support`.

```bash
./build-docker.sh -f      # → deploy/<date>-pistompOS.img
./compress-img.sh         # → the same name with .img.xz
```

| Option | Effect |
| --- | --- |
| `-f` | Remove a stopped build container left by an earlier run. Without it the build aborts. Old files in `deploy/` stay |
| `--pre` | Build a testing image: adds the `trixie-testing` suite to the build and to the flashed pedal |
| `IMG_VERSION=3.4.0` | Name the image `pistompOS-3.4.0.img`, as CI does |
| `CONTINUE=1` | Resume the existing container |
| `PRESERVE_CONTAINER=1` | Keep the container afterwards |
| `CONTAINER_NAME` | Default `pigen_work` |

The build installs our packages from the published apt repo, not from `debpkgs/`. To test a package change in an image, build it first with `./build-package-docker.sh <pkg>`: the `.deb` lands in `overrides/`, which outranks the published version. A stable build refuses to start while `overrides/` holds a `~` version.

`scripts/check-packages.sh` runs before the build and resolves the version of every package. `scripts/verify-image-packages.sh` runs after it and fails the build if the image got something else.

`overrides/` changes what the next image contains. `cache/` can be regenerated: kernel `.deb`s, downloaded assets, and the apt, uv and pip caches.

## The kernel

The kernel `.deb`s come from the GitHub Release `kernel/<KERNEL_DEB_VERSION>`. The image build downloads them into `cache/kernel/`, and a file already there wins, so you only build a kernel to change it.

1. In `config.sh`, update `KERNEL_VERSION`, `KERNEL_LOCALVERSION` and `LINUX_RPI_COMMIT` as needed.
2. Bump `KERNEL_DEB_VERSION`, **even for a change to `rt-kernel/diffconfig` alone**. `build-kernel.yml` skips a version that is already released, so the image would keep the old kernel. The PR check catches this.
3. Merge to `main` and CI builds and publishes it. To try it first, run `./build-rt-kernel-docker.sh` (20–40 minutes); it prints the command that publishes the result.

`stage2/05-pistomp/03-run.sh` finds the files by pattern, but the `-rpi-v8-rt` flavour is hardcoded there. The suffix must contain `-rpi-`, or `raspi-firmware` does not build the initramfs. Keep the `kernel/` tag prefix: only `debpkg/` tags reach the apt repo, and that is what keeps kernels out of OTA.

## When a build fails

Read the logs first. `deploy/<date>-build-docker.log` is the whole container output; `deploy/<date>-build.log` is pi-gen's own. If the build died before they were copied out, use `docker logs pigen_work`. Search for `dpkg: error`, `unmet dependencies`, `No such file`, and for upstream packages that shadow ours, such as `libjack-jackd2-0`.

If the image builds but misbehaves, mount it on Linux and look at what landed:

```bash
LOOP=$(sudo losetup --find --show --partscan deploy/*pistompOS*.img)   # one image only
sudo mkdir -p /mnt/pistomp && sudo mount "${LOOP}p2" /mnt/pistomp      # p1 is the boot partition
sudo umount /mnt/pistomp && sudo losetup -d "$LOOP"
```

If apt cannot reach `pigen_apt_cacher:3142`, run `docker logs pigen_apt_cacher`. A corrupt cache entry can stop the cacher from starting; delete `cache/apt-cacher/` and build again.

## Traps in stage scripts

- **The early chroot has no network tools.** At `stage2/00-dummy-packages` there is no `curl`, `wget` or `ca-certificates`. Probe the network before `on_chroot`. A probe inside it once failed with "command not found", and a testing image shipped with stable packages.
- **One unavailable package fails the whole `apt-get install`.** A stable build skips a package that exists only in testing or unstable. A package in no suite is an error, and must stay one.
- **`config.txt` is installed last**, from `stage2/05-pistomp/files/config.txt`. That is the copy that ships.
- **`rpi-preseed` is our fork**, pinned for the build. The Raspberry Pi archive's version drops the SSH keys set in Imager (#88).
- **Every service with `User=pistomp` must be in `rpi-preseed-before-pistomp.conf`.** `rpi-preseed` gives up if anything runs as uid 1000, and the user's Imager settings are lost. The build fails if one is missing.
