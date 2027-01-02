# pi-gen-pistomp

Builds the SD-card image for pi-Stomp guitar pedals, and builds and publishes the `.deb` packages that update them over the air. Based on [pi-gen](https://github.com/RPI-Distro/pi-gen): Debian Trixie, arm64, a PREEMPT_RT kernel. Runs on a Raspberry Pi 3, 4 or 5.

**A change reaches a pedal in one of two ways, and choosing is the first design decision:**

- **A package (`debpkgs/<pkg>`)** reaches every pedal, old and new, over OTA. Prefer this.
- **The image (`stage*/`, the kernel)** reaches only cards flashed afterwards. Nothing ever updates it on a deployed pedal.

| Path | What it holds |
| --- | --- |
| `stage0`, `stage1` | Base Debian system, bootloader, kernel command line |
| `stage2` | Package installs, RT kernel, networking, services, `firstboot.sh` |
| `stage3` | Pedalboards, LV2 plugins, user files, factory state for recovery |
| `debpkgs/` | One package per entry; `pi-stomp` and `pistomp-recovery` are built from their own repos' `main` |
| `config.sh` | Upstream URLs, refs and version pins not in a `debpkgs/<pkg>/source`, exported to all builds |
| `config` | pi-gen settings: image name, Debian release, locale, user |
| `stage2/05-pistomp/files/pistomp.conf` | The user's settings, applied once by `firstboot.sh` |

If the cause of a problem is in `pi-stomp`, `pistomp-recovery`, `mod-ui`, `mod-host` or `jack2`, fix it in that repo instead of patching around it here.

## Commands

```bash
./build-package-docker.sh <pkg>                      # one package → overrides/
./build-package-docker.sh <pkg> --source <dir>       # the same, from your checkout of its repo
./build-docker.sh -f && ./compress-img.sh            # full image → deploy/
./scripts/validate-packages.sh                       # what the PR check runs
python3 -m unittest discover -s scripts/tests        # channels.py
python3 -m unittest discover -s debpkgs/pistomp-audio/tests
dash debpkgs/jack2-pistomp/tests/test-jack-prep.sh
dash debpkgs/pistomp-drivers/tests/test-driver-guard.sh
dash debpkgs/pistomp-wifi/tests/test-avahi.sh
./scripts/bump-version.sh [--pre] <pkg> "Message."   # release a package
```

Anything left in `overrides/` goes into the next image you build. Remove it when you finish testing.

## Read before you touch

| Touching | Read |
| --- | --- |
| Image builds, the kernel, a failed build | `docs/building.md` |
| Anything in `debpkgs/`; adding a package | `debpkgs/README.md` |
| Releasing a package or an image; tags | `docs/releasing.md` |
| Shipping one fix without the rest of `main` | `docs/HOTFIX.md` |
| Packages with their own repo, `PI_GEN_PISTOMP_TOKEN`, publishing by hand | `docs/source-repos.md` |
| `.github/workflows/`, `scripts/channels.py`, apt suites | `docs/OTA.md` |
| JACK, sound cards, mixer state, IRQ priority | `docs/audio.md` |
| `firstboot.sh`, SSH, users, networking, Bluetooth, clock, memory | `docs/boot.md` |
| `debpkgs/lcd-splash`, or any unit that calls it | `docs/boot-splash.md` |
| Crashes on a pedal: gdb, valgrind, core dumps | `docs/on-device-debugging.md` |

Verify docs by reading code.

## Rules

- **Never make a pedal unreachable or unbootable.** It has no console: a lockout means reflashing. When a boot step fails, degrade and log.
- **A package upgrade must not prompt or restart audio.** Recovery upgrades unattended, so a conffile prompt hangs it. Ship defaults under `/usr/lib`, not `/etc`. Restarting JACK takes down mod-host, mod-ui and pi-stomp, so new units take effect at the next boot.
- **Never overwrite the user's settings.** No package owns `/etc/default/jack`. Defaults belong in code that ships in a package, so they can change over OTA.
- **`debian/changelog` is the only version source and the only release trigger.** Never put `Version:` in `debian/control`.
- **Pre-release (`~`) packages never reach a stable image.** Never rename or re-upload a testing image as a stable one.
- **The user is `pistomp`, uid 1000.** Many places assume it; add no new ones. In stage scripts, use `${FIRST_USER_NAME}`.
- **Pin what others publish**, by commit where you can, in `debpkgs/<pkg>/source` or `config.sh`. Follow `main` for our own repos: a pin there is a second step to every release. No submodules.
- **Test hardware claims on hardware.** Say which Pi you measured on, and what you did not test.

## Agent behaviour

- **Stay consistent with the existing architecture.** Extend what's there before adding something new.
- **When the design space is ambiguous, ask; don't guess.**
- **Start from the player's experience**: a pedal that boots, makes sound, and says what is wrong when it can't.

**Comments must be earned, terse, and evergreen.** Write one only to state a constraint the code cannot show: a hardware quirk, an ordering requirement, a why-not-the-obvious-thing. Never narrate the next line or justify a change to the reviewer.

Same for prose. In Markdown, never wrap lines by hand: one paragraph or bullet per line.

## Pull requests

Under 250 words. Focus on motivation; don't restate the code.

- `## Why`: the problem as the player or developer meets it, and why this approach.
- `## Reviewers`: what to try on a pedal, what was and wasn't tested, and any risk the diff doesn't show.
- Screenshots for any LCD change; `docs/boot-splash.md` says how to render them.

The `plan` check shows what merging would publish. Every changed package reaches `trixie-unstable`; one with a version bump is also **released to pedals**.

## Releasing

Only release when asked; read `docs/releasing.md` first. A package releases when a `debian/changelog` bump merges to `main`, here or, for `pi-stomp` and `pistomp-recovery`, in their own repos. An image releases when a `release/<version>` tag is pushed.
