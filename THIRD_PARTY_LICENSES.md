# Third-Party Licenses

This document lists third-party software components included in or distributed with this project's Raspberry Pi OS image and software stack, along with their respective licenses. It is provided to satisfy attribution and license-disclosure obligations for all bundled open source components.

> **Scope:** This file covers the contents of the **pi-gen-pistomp built OS image** released for download — the full system that runs on the device, including the OS, system services (jack2, mod-host, mod-ui, etc.), Python runtime dependencies, and LV2 plugins. This repository is both the build system that produces that image *and* the staging ground for the custom `.deb` packages it ships — the packages built under `debpkgs/` are published from this repo's `gh-pages` apt repository, so their upstream licenses are disclosed here rather than in the downstream `pi-stomp` application repo.

**This project's own build scripts and packaging (this repository) are licensed under AGPL-3.0-or-later**, with the exception of files retained from the upstream `RPi-Distro/pi-gen` project, which remain BSD-3-Clause ([`LICENSE-pi-gen`](./LICENSE-pi-gen)). Components below are run as independent system services, separate processes, or standalone `.deb` packages (communicating via IPC, D-Bus, sockets, or HTTP) rather than linked into this project's own codebase, except where noted.

**Original LV2 plugin authors retain rights to their respective plugins and branding.** The same goes for the authors of every other component listed here; we claim no rights to their work.

> **A note on accuracy:** The plugin and Python sections were compiled in December 2026 from a scan of `lv2plugins.tar.gz` and of a pedal's Python environments. We then checked the plugin licenses against each project's source where we could find it. Both sections are now maintained by hand. If you are a rights holder or maintainer and believe an entry is missing, incorrect, or needs attribution changes, please [open an issue](../../issues) or contact the maintainer of this repository.

Full license texts are in [`licenses/texts/`](./licenses/texts), and the copyright notices of permissively licensed plugins are in [`licenses/notices/`](./licenses/notices).

## Contents

- [Core System Components (Cloned / Built from Source)](#core-system-components-cloned--built-from-source)
- [Python Dependencies](#python-dependencies)
- [LV2 Audio Plugins](#lv2-audio-plugins)

---

## Core System Components (Cloned / Built from Source)

These are the core audio/MIDI services and supporting tools built from source and included in the system image. Each runs as an independent process or service.

| Component | Version | License | Author / Maintainer | Source |
|---|---|---|---|---|
| amidithru | 1.0-3 | GPL v2+ | BlokasLabs | [github.com/BlokasLabs/amidithru](https://github.com/BlokasLabs/amidithru.git) |
| browsepy | 0.5.6 | MIT | mod-audio | [github.com/micahvdm/browsepy](https://github.com/micahvdm/browsepy.git) |
| cabsim-lv2 | (VeJa Cabinet Simulator) | ISC (assumed) ³ | VeJa-Plugins (Jan Janssen) | [github.com/VeJa-Plugins/Cabinet-Simulator](https://github.com/VeJa-Plugins/Cabinet-Simulator.git) |
| ffmpeg-pistomp | 7.1.1 | GPL-3.0+ ² | FFmpeg team | [ffmpeg.org](https://ffmpeg.org) |
| fluidsynth-headless / libfluidsynth2-compat | 2.5.2 | LGPL-2.1+ | FluidSynth contributors | [github.com/FluidSynth/fluidsynth](https://github.com/FluidSynth/fluidsynth) |
| helm-pistomp | 0.9.0 (headless fork) | GPL-3.0+ ⁴ | Matt Tytel; MOD UI by popololo46 | [github.com/TreeFallSound/helm](https://github.com/TreeFallSound/helm/tree/pistomp) |
| hylia | 1.0.1 | GPL v2+ | FalkTX | [github.com/falkTX/Hylia](https://github.com/falkTX/Hylia.git) |
| jack-capture | git a539d44 | GPL-2.0+ | kmatheussen | [github.com/kmatheussen/jack_capture](https://github.com/kmatheussen/jack_capture.git) |
| jack-example-tools | Debian release 4-4 | GPL 2 | Debian Multimedia Team | [salsa.debian.org/multimedia-team/jack-example-tools](https://salsa.debian.org/multimedia-team/jack-example-tools.git) |
| jack2 (`jack2-pistomp`) | 1.9.22 | GPL 2 | jackaudio | [github.com/TreeFallSound/jack2](https://github.com/TreeFallSound/jack2), fork of [jackaudio/jack2](https://github.com/jackaudio/jack2) |
| jackbridge | (JackRouter fork) | MIT | TreeFallSound, orig. madhatter68 | [github.com/TreeFallSound/JackRouter](https://github.com/TreeFallSound/JackRouter.git) |
| Linux kernel (PREEMPT_RT) | 6.18.36 | GPL-2.0-only | Linux contributors, Raspberry Pi | [github.com/raspberrypi/linux](https://github.com/raspberrypi/linux) |
| lg-pistomp | v0.2.2 | Unlicense | joan2937 | [github.com/joan2937/lg](https://github.com/joan2937/lg.git) |
| mod-host (`mod-host-pistomp`) | 0.10.6 | GPL v3+ | mod-audio | [github.com/TreeFallSound/mod-host](https://github.com/TreeFallSound/mod-host), fork of [mod-audio/mod-host](https://github.com/mod-audio/mod-host) |
| mod-midi-merger | None | ISC | mod-audio | [github.com/mod-audio/mod-midi-merger](https://github.com/mod-audio/mod-midi-merger) |
| mod-ttymidi | None | GPL | mod_audio | [github.com/moddevices/mod-ttymidi](https://github.com/moddevices/mod-ttymidi.git) |
| mod-ui | v0.99.8 | AGPL-3.0 | mod-audio | [github.com/TreeFallSound/mod-ui](https://github.com/TreeFallSound/mod-ui.git) |
| pi-gen | 2025-11-24-raspios-bookworm-arm64 | BSD-3-Clause ([full text](./LICENSE-pi-gen)) | RPi-Distro | [github.com/RPi-Distro/pi-gen](https://github.com/RPi-Distro/pi-gen) |
| ratatouille-lv2 | 0.9.12 | BSD-3-Clause | brummer (Hermann Meyer) | [github.com/brummer10/Ratatouille.lv2](https://github.com/brummer10/Ratatouille.lv2) |
| rpi-preseed | git 8afb19fe | Apache-2.0 | Raspberry Pi Ltd | [github.com/raspberrypi/rpi-preseed](https://github.com/raspberrypi/rpi-preseed) |
| sfizz-pistomp (sfizz-ui) | 1.2.3 | BSD-2-Clause | sfztools | [github.com/sfztools/sfizz-ui](https://github.com/sfztools/sfizz-ui.git) |
| temper-pistomp | 1.0.3 (headless build) | GPL-3.0+ ⁴ | Creative Intent, ported by DISTRHO | [github.com/TreeFallSound/DISTRHO-Ports](https://github.com/TreeFallSound/DISTRHO-Ports/tree/pistomp) |
| touchosc2midi | 0.0.12 | MIT | BlokasLabs | [github.com/BlokasLabs/touchosc2midi](https://github.com/BlokasLabs/touchosc2midi.git) |
| veja-1960-cab-lv2 | (Marshall 1960) | ISC (assumed) ³ | VeJa-Plugins (Jan Janssen) | [github.com/VeJa-Plugins/Marshall-1960](https://github.com/VeJa-Plugins/Marshall-1960.git) |
| veja-bass-cab-lv2 | (Bass Cabinets) | ISC (assumed) ³ | VeJa-Plugins (Jan Janssen) | [github.com/VeJa-Plugins/Bass-Cabinets](https://github.com/VeJa-Plugins/Bass-Cabinets.git) |

> **Note:** `mod-ui` is distributed from this project's own fork (TreeFallSound/mod-ui), tracking upstream mod-audio/mod-ui, AGPL-3.0. `jackbridge` packages this project's own fork of `madhatter68/JackRouter` (MIT), which provides the netJACK2 bridge helper scripts.
>
> ³ **`cabsim-lv2`, `veja-1960-cab-lv2`, and `veja-bass-cab-lv2`'s upstream repos have no LICENSE file, which appears to be an oversight** — every other plugin in the VeJa-Plugins org (e.g. [Noise-Gate](https://github.com/VeJa-Plugins/Noise-Gate/blob/master/LICENSE)) ships the same ISC-style notice ("VEJA \<Plugin\>, Copyright (C) Jan Janssen \<jan@moddevices.com\>"). Assumed to carry the same license pending confirmation from the author; `debian/copyright` in each package records this assumption.
>
> ² `ffmpeg-pistomp` is built with `--enable-gpl --enable-version3 --enable-libx264`, which places the resulting binary under GPL-3.0-or-later (not LGPL).
>
> ⁴ Built from the commits pinned as `HELM_REF` and `DISTRHO_PORTS_REF` in [`config.sh`](./config.sh); each `.deb` also records its commit in `Pistomp-Upstream-Commit`. Helm's MOD UI is by popololo46, from [popololo46/modgui](https://github.com/popololo46/modgui). Temper's is built from the [MOD SDK](https://github.com/mod-audio/mod-sdk) templates (GPL-3.0).

---

## Python Dependencies

Packages in the virtual environments that our packages install under `/opt/pistomp/venvs`. Python packages from Debian are not listed; their licenses are on the device in `/usr/share/doc/<package>/copyright`.

### Runtime Dependencies

| Package | Version | License | Used by |
|---|---|---|---|
| Adafruit-Blinka | 8.68.1, 9.1.0 | MIT License | pi-stomp, pistomp-recovery |
| Adafruit-Blinka-Raspberry-Pi5-Neopixel | 1.0.0rc2 | GPL-2.0 | pi-stomp |
| adafruit-circuitpython-busdevice | 5.2.14, 5.2.17 | MIT License | pi-stomp, pistomp-recovery |
| adafruit-circuitpython-connectionmanager | 3.1.6, 3.1.8 | MIT License | pi-stomp, pistomp-recovery |
| adafruit-circuitpython-mcp3xxx | 1.5.2 | MIT | pistomp-recovery |
| adafruit-circuitpython-neopixel | 6.3.18 | MIT License | pi-stomp |
| adafruit-circuitpython-pixelbuf | 2.0.10 | MIT License | pi-stomp |
| adafruit-circuitpython-requests | 4.1.15, 4.1.17 | MIT License | pi-stomp, pistomp-recovery |
| adafruit-circuitpython-rgb-display | 3.14.3, 3.14.6 | MIT License | pi-stomp, pistomp-recovery |
| adafruit-circuitpython-typing | 1.12.3 | MIT License | pi-stomp, pistomp-recovery |
| Adafruit-PlatformDetect | 3.85.0, 3.88.0 | MIT License | pi-stomp, pistomp-recovery |
| Adafruit-PureIO | 1.1.11 | MIT License | pi-stomp, pistomp-recovery |
| aggdraw | 1.5.0 | MIT-CMU | mod-ui |
| binho-host-adapter | 0.1.6 | MIT License | pi-stomp, pistomp-recovery |
| browsepy | 0.5.6 | MIT License | browsepy |
| cffi | 2.0.0 | MIT | pi-stomp |
| colorzero | 2.0 | BSD License | pi-stomp, pistomp-recovery |
| contourpy | 1.3.3 | BSD License | pi-stomp |
| cycler | 0.12.1 | BSD License | pi-stomp |
| Cython | 3.0.12 | Apache Software License | touchosc2midi |
| dbus-fast | 5.0.22 | MIT License | pi-stomp |
| fonttools | 4.61.1 | MIT | pi-stomp |
| gpiozero | 2.0.1 | BSD License | pi-stomp, pistomp-recovery |
| JACK-Client | 0.5.5 | MIT License | pi-stomp |
| kiwisolver | 1.4.9 | BSD License | pi-stomp |
| lgpio | 0.2.2.0 | unlicense.org | pi-stomp, pistomp-recovery |
| matplotlib | 3.10.8 | Python Software Foundation License | pi-stomp |
| mod | 0.99.8 | GPLv3 | mod-ui |
| msgspec | 0.21.1 | BSD-3-Clause | pi-stomp |
| numpy | 2.4.4 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | pi-stomp |
| packaging | 25.0 | Apache Software License; BSD License | pi-stomp |
| pillow | 12.3.0, 13.0.0 | MIT-CMU | mod-ui, pi-stomp |
| pip | 25.1.1, 26.3.1 | MIT License | browsepy, mod-ui, touchosc2midi |
| pycparser | 3.0 | BSD-3-Clause | pi-stomp |
| pycryptodome | 4.8.0 | BSD-2-Clause AND Unlicense AND MIT | mod-ui |
| pyftdi | 0.57.1, 0.57.2 | BSD-3-Clause | pi-stomp, pistomp-recovery |
| pygame-ce | 2.5.7 | GNU Library or Lesser General Public License (LGPL) | pi-stomp |
| pyliblo3 | 0.16.3 | LGPL | touchosc2midi |
| pyparsing | 3.2.5 | MIT | pi-stomp |
| pyserial | 3.5 | BSD License | mod-ui, pi-stomp, pistomp-recovery |
| pystache | 0.6.8 | MIT License | mod-ui |
| python-dateutil | 2.9.0.post0 | BSD License; Apache Software License | pi-stomp |
| python-rtmidi | 1.5.8 | MIT License | pi-stomp |
| pyusb | 1.3.1 | BSD License | pi-stomp, pistomp-recovery |
| PyYAML | 6.0.3 | MIT License | pi-stomp, pistomp-recovery |
| qrcode | 8.2 | BSD License | pi-stomp |
| rpi-lgpio | 0.6 | BSD License | pi-stomp, pistomp-recovery |
| rpi_ws281x | 5.0.0 | MIT License | pi-stomp |
| setuptools | 79.0.1, 82.0.1 | MIT | mod-ui, pi-stomp, pistomp-recovery |
| six | 1.17.0 | MIT License | pi-stomp |
| spidev | 3.8 | MIT License | pi-stomp, pistomp-recovery |
| sysv_ipc | 1.1.0, 1.2.0 | BSD License | pi-stomp, pistomp-recovery |
| tornado | 4.3 | Apache Software License | mod-ui |
| touchosc2midi | 0.0.12 | MIT License | touchosc2midi |
| typing_extensions | 4.15.0 | PSF-2.0 | pi-stomp, pistomp-recovery |
| uvloop | 0.22.1 | Apache Software License; MIT License | pi-stomp |
| websockets | 16.0 | BSD-3-Clause | pi-stomp |

### Development / Build / Documentation Tools (not distributed at runtime)

<details>
<summary>Expand list</summary>

| Package | Version | License | Source |
|---|---|---|---|
| alabaster | 1.0.0 | BSD License | [link](https://alabaster.readthedocs.io/) |
| babel | 2.18.0 | BSD License | [link](https://babel.pocoo.org/) |
| coverage | 7.14.0 | Apache-2.0 | [link](https://github.com/coveragepy/coveragepy) |
| distlib | 0.3.6 | Python Software Foundation License | [link](https://bitbucket.org/pypa/distlib) |
| docopt | 0.6.2 | MIT License | [link](http://docopt.org) |
| docutils | 0.22.4 | BSD License; GNU General Public License (GPL); Public Domain | [link](https://docutils.sourceforge.io) |
| flake8 | 7.3.0 | MIT License | [link](https://github.com/pycqa/flake8) |
| imagesize | 2.0.0 | MIT License | [link](https://github.com/shibukawa/imagesize_py) |
| mccabe | 0.7.0 | MIT License | [link](https://github.com/pycqa/mccabe) |
| meson | 1.5.1 | Apache Software License | [link](https://mesonbuild.com) |
| pep8 | 1.7.1 | MIT License | [link](http://pep8.readthedocs.org/) |
| pycodestyle | 2.14.0 | MIT | [link](https://pycodestyle.pycqa.org/) |
| pyflakes | 3.4.0 | MIT License | [link](https://github.com/PyCQA/pyflakes) |
| roman-numerals | 4.1.0 | 0BSD OR CC0-1.0 | [link](https://github.com/AA-Turner/roman-numerals/blob/master/CHANGES.rst) |
| snowballstemmer | 3.1.0 | BSD-3-Clause | [link](https://github.com/snowballstem/snowball) |
| Sphinx | 9.0.4 | BSD-2-Clause | [link](https://www.sphinx-doc.org/) |
| sphinxcontrib-applehelp | 2.0.0 | BSD License | [link](https://www.sphinx-doc.org/) |
| sphinxcontrib-devhelp | 2.0.0 | BSD License | [link](https://www.sphinx-doc.org/) |
| sphinxcontrib-htmlhelp | 2.1.0 | BSD License | [link](https://www.sphinx-doc.org/) |
| sphinxcontrib-jsmath | 1.0.1 | BSD License | [link](http://sphinx-doc.org/) |
| sphinxcontrib-qthelp | 2.0.0 | BSD License | [link](https://www.sphinx-doc.org/) |
| sphinxcontrib-serializinghtml | 2.0.0 | BSD License | [link](https://www.sphinx-doc.org/) |
| toml | 0.10.2 | MIT License | [link](https://github.com/uiri/toml) |
| virtualenv | 20.17.1+ds | MIT License | [link](https://virtualenv.pypa.io/) |

</details>

---

## LV2 Audio Plugins

The plugins in `lv2plugins.tar.gz`, grouped by author and source repository.

**How the license was found.** The words in brackets give the evidence, strongest first: the source files' headers, the repository's license file, or only the plugin's own metadata. Where they disagree, the stronger evidence is listed: many plugins declare ISC in their metadata, but their source is GPL. A GPL or LGPL version without `-only` or `-or-later` means that the source includes the license text but does not say whether later versions apply. Source headers were read from the current upstream source. Repository license files were also checked at the recipe commits below.

**Source revisions.** The tarball does not record which commit each plugin was built from. Where [mod-plugin-builder](https://github.com/mod-audio/mod-plugin-builder) has a recipe that builds the same bundle, its commit is given as the most likely one.

675 plugins in 523 bundles.

**Replaced by our packages.** The tarball also contains these bundles, which the image skips. Their packages are in the core components table: `Helm.lv2` (`helm-pistomp`), `Ratatouille.lv2` (`ratatouille-lv2`), `Temper.lv2` (`temper-pistomp`), `cabsim.lv2` (`cabsim-lv2`), `veja-1960-cab.lv2` (`veja-1960-cab-lv2`), `veja-bass-cab.lv2` (`veja-bass-cab-lv2`).

**No license found.** The Function, The Pilgrim, WOW, dRowAudio Tremolo.

### Aida DSP: [AidaDSP/aidadsp-lv2](https://github.com/AidaDSP/aidadsp-lv2)

- **GPL-3.0-or-later** (source headers): AIDA-X 1.1.
  MOD recipe `aidadsp-lv2` builds `f86e21dcb3b4`.

### Antanas Bruzas: [antanasbruzas/abGate](https://github.com/antanasbruzas/abGate)

- **LGPL-3.0-or-later** (source headers): abGate 2.0.
  MOD recipe `abgate` builds `c416c29d66c0`.

### Artican: [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **NOASSERTION** (no statement found): The Function 2.0, The Pilgrim 2.0.
  MOD recipe `distrho-ports-labs` builds `d19e3eb1b79d`.

The ported source names its author but no license.

### Bernhard Rusch: [bernhardrusch/molot-lite-mono-lv2](https://github.com/bernhardrusch/molot-lite-mono-lv2)

- **GPL-3.0-or-later** (source headers): Molot Lite Mono 0.1.
  MOD recipe `molot-lite-mono-lv2-labs` builds `b2f8f6d04e9d`.

### blablack: [blablack/deteriorate-lv2](https://github.com/blablack/deteriorate-lv2)

- **GPL-3.0** (license file): Downsampler - Mono, Downsampler - Stereo, Granulator - Mono, Granulator - Stereo.
  MOD recipe `deteriorate-lv2-labs` builds `93ea1762755d`.

### blablack; MOD port: [mod-audio/mod-ams-lv2](https://github.com/mod-audio/mod-ams-lv2)

- **GPL-2.0** (license file): AMS Envelope 1.0, AMS LFO2 - Freq 1.0, AMS VCA Exp 1.0, AMS VCA Lin 1.0, AMS VCF 1.0, AMS VCO3 1.0.
  MOD recipe `mod-ams-lv2` builds `75895e56f9ae`.

### Bollie: [MrBollie/bolliedelay.lv2](https://github.com/MrBollie/bolliedelay.lv2)

- **GPL-3.0-or-later** (source headers): Bollie Delay 2.6.
  MOD recipe `bolliedelay` builds `c42ae339855b`.

### Bollie: [MrBollie/bolliedelayxt.lv2](https://github.com/MrBollie/bolliedelayxt.lv2)

- **GPL-3.0-or-later** (source headers): Bollie Delay XT 0.1.
  MOD recipe `bolliedelayxt` builds `49c488523c8f`.

### brummer: [brummer10/bluesbreaker.lv2](https://github.com/brummer10/bluesbreaker.lv2)

- **0BSD** (license file): bluesbreaker 1.0.
  MOD recipe `bluesbreaker` builds `ad4ab327fdda`.

The license file was added after the commit above.

### brummer: [brummer10/CollisionDrive](https://github.com/brummer10/CollisionDrive)

- **0BSD AND GPL-3.0-or-later** (source headers): CollisionDrive 1.3.
  MOD recipe `collisiondrive` builds `42e5a74f0aa2`.

### brummer: [brummer10/FatFrog](https://github.com/brummer10/FatFrog)

- **0BSD AND GPL-2.0-or-later** (source headers): FatFrog 35.7.
  MOD recipe `fatfrog` builds `3361dd312f09`.

### brummer: [brummer10/HarmonicExciter](https://github.com/brummer10/HarmonicExciter)

- **0BSD** (license file): Harmonic Exciter 1.0.
  MOD recipe `harmonicexciter` builds `15df149110d7`.

### brummer: [brummer10/LittleFly.lv2](https://github.com/brummer10/LittleFly.lv2)

- **0BSD AND GPL-2.0-or-later** (source headers): LittleFly 35.0.

### brummer: [brummer10/MetalTone](https://github.com/brummer10/MetalTone)

- **0BSD AND GPL-3.0-or-later** (source headers): MetalTone 1.2.
  MOD recipe `metaltone` builds `3321e9df7093`.

### brummer: [brummer10/ModularAmpToolKit.lv2](https://github.com/brummer10/ModularAmpToolKit.lv2)

- **GPL-3.0-or-later** (source headers): PowerAmpImpulses 1.1, PreAmpImpulses 1.1, PreAmpTubes 1.1, PowerAmpTubes 1.1.
  MOD recipe `matk` builds `0f65a665b31f`.

### brummer: [brummer10/neuralrecord](https://github.com/brummer10/neuralrecord)

- **GPL-2.0-or-later** (source headers): Neural Record 1.3.
  MOD recipe `neuralrecord` builds `ce0b8739e6d0`.

### brummer: [brummer10/Rumor](https://github.com/brummer10/Rumor)

- **0BSD AND GPL-3.0-or-later** (source headers): Rumor 1.2.
  MOD recipe `rumor` builds `5ad260520f11`.

### brummer: [brummer10/screcord.lv2](https://github.com/brummer10/screcord.lv2)

- **GPL-2.0-or-later** (source headers): Record-Mono 2.2, Record-Quad 2.2, Record-Stereo 2.2, Record-Mono Mini 2.2, Record-Quad Mini 2.2, Record-Stereo Mini 2.2.
  MOD recipe `screcord` builds `98e5cb674c48`.

### brummer: [brummer10/VintageAC30.lv2](https://github.com/brummer10/VintageAC30.lv2)

- **0BSD** (source headers): VintageAC30 1.0.

### bx5a,romi1502: [romi1502/MrFreeze](https://github.com/romi1502/MrFreeze)

- **GPL-1.0-or-later** (plugin metadata only): Mr. Freeze 0.1.
  MOD recipe `mrfreeze-labs` builds `bce928d9f5b1`.

The author states only "GPL", with no version. Section 9 of the GPL then allows any published version.

### Calf Studio Gear: [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf)

- **LGPL-2.0-or-later AND GPL-2.0-or-later** (source headers): Calf Bass Enhancer, Calf Compensation Delay Line, Calf Compressor, Calf Crusher, Calf Envelope Filter, Calf Equalizer 5 Band, Calf Exciter, Calf Filter, Calf Flanger, Calf Gate, Calf Mono Compressor, Calf Monosynth, Calf Multi Chorus, Calf Organ, Calf Phaser, Calf Pulsator, Calf Reverb, Calf Saturator, Calf Vintage Delay, Calf Wavetable.
  MOD recipe `calf` builds release 0.0.60.

### Chris Cannam (Particular Programs Ltd.); LV2 by falkTX: [falkTX/rubberband](https://github.com/falkTX/rubberband)

- **GPL-2.0-or-later** (source headers): Rubberband (Mono) 8.2, Rubberband (Stereo) 8.2.

### Chris Johnson (Airwindows); LV2 port by Hannes Braun: [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2)

- **MIT** (license file): ADClip7 2.0, Acceleration2 2.0, Baxandall 2.0, Capacitor 2.0, Capacitor2 2.0, Channel8 2.0, ClipOnly 2.0, ClipOnly2 2.0, Console7Buss 2.0, Console7Cascade 2.0, Console7Channel 2.0, Console7Crunch 2.0, DeBess 2.0, Dyno 2.0, EdIsDim 2.0, EveryTrim 2.0, Galactic 2.0, MV 2.0, Mackity 2.0, MidSide 2.0, Mojo 2.0, Nikola 2.0, PocketVerbs 2.0, Pressure5 2.0, Sidepass 2.0, Spiral 2.0, StarChild 2.0, Vibrato 2.0.
  MOD recipe `airwindows` builds `9b48123f778e`. [Notice](./licenses/notices/airwindows-lv2.txt).

### Damien Zammit: [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins)

- **GPL-2.0-or-later** (source headers): ZaMaximX2 2.7, ZaMultiComp 2.7, ZaMultiCompX2 2.7, ZamAutoSat 2.7, ZamDelay 2.7, ZamEQ2 2.7, ZamGEQ31 2.7, ZamGate 2.7, ZamGateX2 2.7, ZamHeadX2 2.14, ZamPhono 2.14, ZamTube 2.7.
  MOD recipe `zam-plugins-labs` builds `3501810d403f`.
- **GPL-2.0-or-later** (source headers): ZamComp 2.7, ZamCompX2 2.7.
  MOD recipe `zam-plugins` builds `3501810d403f`.
- **GPL-2.0-or-later** (source headers): ZamVerb 2.14.

### Damien Zammit, Robin Gareus, DISTRHO: [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins)

- **GPL-2.0-or-later** (source headers): DIE Compressor 2.2, DIE Compressor (stereo) 2.2, DIE Delay 4.2, DIE EQ 2.2, DIE Expander 2.2, DIE Expander (stereo) 2.2, DIE Reverb 2.4.
  MOD recipe `die-plugins-labs` builds `cb0544d167f1`.
- **GPL-2.0-or-later** (source headers): DIE Fluid Synth 2.2.
  MOD recipe `die-plugins` builds `d4c392236871`.

### Datsounds: [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **GPL-2.0-only** (source headers): Obxd 2.0.
  MOD recipe `distrho-ports-labs` builds `d19e3eb1b79d`.

### dcoredump: [dcoredump/dexed.lv2](https://github.com/dcoredump/dexed.lv2)

- **GPL-3.0-or-later** (source headers): Dexed 0.2.
  MOD recipe `dexed` builds `32cce1ec3978`.

### devcurmudgeon: [devcurmudgeon/alo](https://github.com/devcurmudgeon/alo)

- **MIT** (license file): ALO 0.9.
  MOD recipe `alo-labs` builds `92bd0a38f4d8`. [Notice](./licenses/notices/alo.txt).

### DISTRHO: [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins)

- **LGPL-3.0** (license file): 3 Band EQ 2.0, 3 Band Splitter 2.0, MaBitcrush 0.1, MaFreeverb 0.1, MaGigaverb 0.1, MaPitchshift 0.1.
  MOD recipe `dpf-plugins-labs` builds `0e92714525c0`.
- **LGPL-3.0** (license file): Ping Pong Pan 2.0.
  MOD recipe `dpf-plugins` builds `0e92714525c0`.

### Dougal Stewart: [Dougal-s/Aether](https://github.com/Dougal-s/Aether)

- **MIT** (license file): Aether 2.1.
  MOD recipe `aether` builds `2ccae056a612`. [Notice](./licenses/notices/aether.txt).

### dRowAudio: [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **GPL-2.0-or-later** (source headers): dRowAudio: Distortion, dRowAudio: Distortion Shaper, dRowAudio: Flanger, dRowAudio: Reverb.
  MOD recipe `distrho-ports-labs` builds `d19e3eb1b79d`.
- **NOASSERTION** (no statement found): dRowAudio Tremolo.
  MOD recipe `distrho-ports-labs` builds `d19e3eb1b79d`.

The other dRowAudio plugins carry GPL headers; this one says only "All rights reserved".

### falkTX: [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins)

- **ISC** (license file): Kars 2.1.
  MOD recipe `dpf-plugins` builds `0e92714525c0`. [Notice](./licenses/notices/kars.txt).

### falkTX: [falkTX/audio-bridge](https://github.com/falkTX/audio-bridge)

- **AGPL-3.0** (plugin metadata only): Audio Capture 0.0, Audio Playback 0.0.
  MOD recipe `audio-bridge-lv2` builds `1a9170e8417a`.

The source repository is no longer public, so the license comes from the shipped plugin metadata.

### falkTX: [falkTX/Carla](https://github.com/falkTX/Carla)

- **GPL-2.0-or-later** (plugin metadata only): Audio Gain (Mono) 2.0, Audio Gain (Stereo) 2.0, MIDI Channel A/B, MIDI Channel Filter, MIDI Channelize, MIDI Gain, MIDI Join, MIDI Split, MIDI Transpose.
  MOD recipe `carla-plugins-labs` builds `643510222890`.
- **GPL-2.0-or-later** (plugin metadata only): Audio File 150.22, MIDI File 150.22.
  MOD recipe `carla-plugins` builds `c37d53a42166`.

### falkTX: [falkTX/portal-lv2](https://github.com/falkTX/portal-lv2)

- **ISC** (plugin metadata only): Portal Sink, Portal Source.
  MOD recipe `portal-lv2` builds `0c3599f723de`.

The source repository is no longer public, so the license comes from the shipped plugin metadata.

### falkTX: [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug)

- **LGPL-2.0-or-later** (source headers): AirFont320 2.0.
  MOD recipe `fluidplug-labs` builds `1cf494cb3a5b`. Soundfont: GPL-2.0-or-later, Milton Paredes.
- **LGPL-2.0-or-later** (source headers): Black Pearl 4A 2.0, Black Pearl 4B 2.0, Black Pearl 5 2.0, Red Zeppelin 5 2.0.
  MOD recipe `fluidplug` builds `1cf494cb3a5b`. Soundfonts: CC-BY-SA-3.0, Glen MacArthur (AVL Drumkits).
- **LGPL-2.0-or-later** (source headers): Fluid Bass 2.0, Fluid Brass 2.0, Fluid Chromatic Percussion 2.0, Fluid Drums 2.0, Fluid Ensemble 2.0, Fluid Ethnic 2.0, Fluid Guitars 2.0, Fluid Organs 2.0, Fluid Percussion 2.0, Fluid Pianos 2.0, Fluid Pipes 2.0, Fluid Reeds 2.0, Fluid SoundFX 2.0, Fluid Strings 2.0, Fluid SynthFX 2.0, Fluid SynthLeads 2.0, Fluid SynthPads 2.0.
  MOD recipe `fluidplug` builds `1cf494cb3a5b`. [Notice](./licenses/notices/fluid-soundfont.txt). Soundfont (FluidR3): MIT, Frank Wen.
- **LGPL-2.0-or-later** (source headers): FluidGM 2.0.
  [Notice](./licenses/notices/fluid-soundfont.txt). Soundfont (FluidR3): MIT, Frank Wen.

FluidR3's embedded comment says "do not redistribute". Its author later released it under the MIT license, as [Debian's copyright file](https://metadata.ftp-master.debian.org/changelogs/main/f/fluid-soundfont/unstable_copyright) records.

### Fons Adriaensen, David Robillard: [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp)

- **GPL-2.0-or-later** (source headers): 4-Band Parametric Filter 0.0, CS Phaser 1 0.0, Moog High-Pass Filter 1 0.0, Moog Low-Pass Filter 1 0.0, Moog Low-Pass Filter 2 0.0, Moog Low-Pass Filter 3 0.0, Moog Low-Pass Filter 4 0.0, Pulse VCO 0.0, Rec VCO 0.0, reverb-amb 0.0, Saw VCO 0.0.
  MOD recipe `fomp-labs` builds `4511cfc6641b`.
- **GPL-2.0-or-later** (source headers): Auto-wah 0.0, CS Chorus 1 0.0, CS Chorus 2 0.0, CS Phaser 1 with LFO 0.0, reverb 0.0, Triple chorus 0.0.
  MOD recipe `fomp` builds `6547441f898c`.

### Fraser Stuart (Invada): [launchpad.net/invada-studio](https://launchpad.net/invada-studio)

- **GPL-2.0-or-later** (source headers): Invada Early Reflection Reverb (mono in) 2.1, Invada Early Reflection Reverb (sum L+R in) 2.1, Invada High Pass Filter (mono) 2.1, Invada High Pass Filter (stereo) 2.1, Invada Input Module 2.1, Invada Low Pass Filter (mono) 2.1, Invada Low Pass Filter (stereo) 2.1, Invada Test Tones 2.1, Invada Tube Distortion (mono) 2.1, Invada Tube Distortion (stereo) 2.1.
  MOD recipe `invada-lv2-labs` builds release 1.2.0.
- **GPL-2.0-or-later** (source headers): Invada Compressor (mono) 2.1, Invada Compressor (stereo) 2.1, Invada Delay Munge (mono in) 2.1, Invada Delay Munge (sum L+R in) 2.1, Invada Stereo Phaser (mono in) 2.1, Invada Stereo Phaser (stereo in) 2.1, Invada Stereo Phaser (sum L+R in) 2.1.
  MOD recipe `invada-lv2` builds release 1.2.0.

### Gerald Mwangi: [geraldmwangi/GuitarMidi-LV2](https://github.com/geraldmwangi/GuitarMidi-LV2)

- **GPL-3.0-or-later** (source headers): Guitar Midi.

### Guitarix team: [brummer10/GxAxisFace.lv2](https://github.com/brummer10/GxAxisFace.lv2)

- **GPL-2.0-or-later** (source headers): GxAxisFace 34.0.

### Guitarix team: [brummer10/GxBaJaTubeDriver.lv2](https://github.com/brummer10/GxBaJaTubeDriver.lv2)

- **GPL-2.0-or-later** (source headers): GxBaJaTubeDriver 35.0.
  MOD recipe `gxbajatubedriver` builds `640c90254c6a`.

### Guitarix team: [brummer10/GxBlueAmp.lv2](https://github.com/brummer10/GxBlueAmp.lv2)

- **GPL-2.0-or-later** (source headers): GxBlueAmp 35.0.

### Guitarix team: [brummer10/GxBoobTube.lv2](https://github.com/brummer10/GxBoobTube.lv2)

- **GPL-3.0-or-later** (source headers): GxBoobTube 35.0.

### Guitarix team: [brummer10/GxBottleRocket.lv2](https://github.com/brummer10/GxBottleRocket.lv2)

- **GPL-2.0-or-later** (source headers): GxBottleRocket 34.0.
  MOD recipe `gxbottlerocket` builds `98d41d4437da`.

### Guitarix team: [brummer10/GxClubDrive.lv2](https://github.com/brummer10/GxClubDrive.lv2)

- **GPL-3.0-or-later** (source headers): GxClubDrive 37.0.

### Guitarix team: [brummer10/GxCreamMachine.lv2](https://github.com/brummer10/GxCreamMachine.lv2)

- **GPL-3.0-or-later** (source headers): GxCreamMachine 34.0.

### Guitarix team: [brummer10/GxDenoiser2.lv2](https://github.com/brummer10/GxDenoiser2.lv2)

- **GPL-2.0-or-later** (source headers): GxDenoiser2 35.0.

### Guitarix team: [brummer10/GxDistortionPlus.lv2](https://github.com/brummer10/GxDistortionPlus.lv2)

- **GPL-3.0-or-later** (source headers): GxDistortionPlus 36.0.

### Guitarix team: [brummer10/GxDOP250.lv2](https://github.com/brummer10/GxDOP250.lv2)

- **GPL-2.0-or-later** (source headers): GxDOP250 34.0.

### Guitarix team: [brummer10/GxEpic.lv2](https://github.com/brummer10/GxEpic.lv2)

- **GPL-2.0-or-later** (source headers): GxEpic 35.0.
  MOD recipe `gxepic` builds `f72db5b5d099`.

### Guitarix team: [brummer10/GxEternity.lv2](https://github.com/brummer10/GxEternity.lv2)

- **GPL-3.0-or-later** (source headers): GxEternity 35.0.

### Guitarix team: [brummer10/GxFenderizer.lv2](https://github.com/brummer10/GxFenderizer.lv2)

- **GPL-3.0-or-later** (source headers): GxFenderizer 35.0.

### Guitarix team: [brummer10/GxFz1b.lv2](https://github.com/brummer10/GxFz1b.lv2)

- **GPL-3.0-or-later** (source headers): GxFz1b 34.0.

### Guitarix team: [brummer10/GxFz1s.lv2](https://github.com/brummer10/GxFz1s.lv2)

- **GPL-2.0-or-later** (source headers): GxFz1s 34.0.

### Guitarix team: [brummer10/GxGuvnor.lv2](https://github.com/brummer10/GxGuvnor.lv2)

- **GPL-2.0-or-later** (source headers): GxGuvnor 28.3.
  MOD recipe `gxguvnor` builds `9e410d855a47`.

### Guitarix team: [brummer10/GxHeathkit.lv2](https://github.com/brummer10/GxHeathkit.lv2)

- **GPL-2.0-or-later** (source headers): GxHeathkit 34.0.

### Guitarix team: [brummer10/GxHotBox.lv2](https://github.com/brummer10/GxHotBox.lv2)

- **GPL-2.0-or-later** (source headers): GxHotBox 34.0.
  MOD recipe `gxhotbox` builds `09d0a85367c6`.

### Guitarix team: [brummer10/GxHyperion.lv2](https://github.com/brummer10/GxHyperion.lv2)

- **GPL-2.0-or-later** (source headers): GxHyperion 28.3.
  MOD recipe `gxhyperion` builds `dd8630824432`.

### Guitarix team: [brummer10/GxKnightFuzz.lv2](https://github.com/brummer10/GxKnightFuzz.lv2)

- **GPL-2.0-or-later** (source headers): GxKnightFuzz 34.0.
  MOD recipe `gxknightfuzz` builds `5b0ed24c4e7c`.

### Guitarix team: [brummer10/GxLiquidDrive.lv2](https://github.com/brummer10/GxLiquidDrive.lv2)

- **GPL-2.0-or-later** (source headers): GxLiquidDrive 34.0.
  MOD recipe `gxliquiddrive-labs` builds `99061a03ccfe`.

### Guitarix team: [brummer10/GxLuna.lv2](https://github.com/brummer10/GxLuna.lv2)

- **GPL-2.0-or-later** (source headers): GxLuna 35.0.

### Guitarix team: [brummer10/GxMicroAmp.lv2](https://github.com/brummer10/GxMicroAmp.lv2)

- **GPL-2.0-or-later** (source headers): GxMicroAmp 34.0.

### Guitarix team: [brummer10/GxOsMutantes.lv2](https://github.com/brummer10/GxOsMutantes.lv2)

- **GPL-2.0-or-later** (source headers): GxOsMutantes 28.3.
  MOD recipe `gxosmu` builds `475e81b08065`.

### Guitarix team: [brummer10/GxOverDriver.lv2](https://github.com/brummer10/GxOverDriver.lv2)

- **GPL-2.0-or-later** (source headers): GxOverDriver 28.3.

### Guitarix team: [brummer10/GxPlexi.lv2](https://github.com/brummer10/GxPlexi.lv2)

- **GPL-2.0-or-later** (source headers): GxPlexi 35.0.

### Guitarix team: [brummer10/GxPushPull.lv2](https://github.com/brummer10/GxPushPull.lv2)

- **GPL-2.0-or-later** (source headers): GxPushPull 28.3.

### Guitarix team: [brummer10/GxQuack.lv2](https://github.com/brummer10/GxQuack.lv2)

- **GPL-2.0-or-later** (source headers): GxQuack 34.0.
  MOD recipe `gxquack` builds `05e53d6491a9`.

### Guitarix team: [brummer10/GxSaturator.lv2](https://github.com/brummer10/GxSaturator.lv2)

- **GPL-2.0-or-later** (source headers): GxSaturator 28.3.
  MOD recipe `gxsaturate` builds `52bf9e3042e3`.

### Guitarix team: [brummer10/GxSD1.lv2](https://github.com/brummer10/GxSD1.lv2)

- **GPL-2.0-or-later** (source headers): GxSD1 34.0.
  MOD recipe `gxsd1` builds `9c8d6a4d7cd4`.

### Guitarix team: [brummer10/GxSD2Lead.lv2](https://github.com/brummer10/GxSD2Lead.lv2)

- **GPL-2.0-or-later** (source headers): GxSD2Lead 34.0.
  MOD recipe `gxsd2lead` builds `ad987d005bf5`.

### Guitarix team: [brummer10/GxShakaTube.lv2](https://github.com/brummer10/GxShakaTube.lv2)

- **GPL-3.0-or-later** (source headers): GxShakaTube 35.0.

### Guitarix team: [brummer10/GxSloopyBlue.lv2](https://github.com/brummer10/GxSloopyBlue.lv2)

- **GPL-2.0-or-later** (source headers): GxSloopyBlue 35.0.

### Guitarix team: [brummer10/GxSlowGear.lv2](https://github.com/brummer10/GxSlowGear.lv2)

- **GPL-2.0-or-later** (source headers): GxSlowGear 34.0.
  MOD recipe `gxslowgear` builds `e9cb4f0c4d25`.

### Guitarix team: [brummer10/GxSunFace.lv2](https://github.com/brummer10/GxSunFace.lv2)

- **GPL-2.0-or-later** (source headers): GxSunFace 34.0.
  MOD recipe `gxsunface-labs` builds `b2fc690d9188`.

### Guitarix team: [brummer10/GxSuperSonic.lv2](https://github.com/brummer10/GxSuperSonic.lv2)

- **GPL-2.0-or-later** (source headers): GxSupersonic 35.0.
  MOD recipe `gxsupersonic` builds `a116614cc8a2`.

### Guitarix team: [brummer10/GxSuppaToneBender.lv2](https://github.com/brummer10/GxSuppaToneBender.lv2)

- **GPL-3.0-or-later** (source headers): GxSuppaToneBender 28.3.
  MOD recipe `gxvstb` builds `0fd30518846b`.

### Guitarix team: [brummer10/GxSVT.lv2](https://github.com/brummer10/GxSVT.lv2)

- **GPL-3.0-or-later** (source headers): GxSVT 34.0.
  MOD recipe `gxsvt` builds `7c7880c7303c`.

### Guitarix team: [brummer10/GxTimRay.lv2](https://github.com/brummer10/GxTimRay.lv2)

- **GPL-2.0-or-later** (source headers): GxTimRay 35.0.
  MOD recipe `gxtimray` builds `efda5914b784`.

### Guitarix team: [brummer10/GxToneMachine.lv2](https://github.com/brummer10/GxToneMachine.lv2)

- **GPL-2.0-or-later** (source headers): GxToneMachine 34.0.
  MOD recipe `gxtonemachine` builds `efa8681a59b2`.

### Guitarix team: [brummer10/GxToneMender.lv2](https://github.com/brummer10/GxToneMender.lv2)

- **GPL-2.0-or-later** (source headers): GxToneMender 28.3.

### Guitarix team: [brummer10/GxTubeDistortion.lv2](https://github.com/brummer10/GxTubeDistortion.lv2)

- **GPL-3.0-or-later** (source headers): GxTubeDistortion 35.0.

### Guitarix team: [brummer10/GxUltraCab.lv2](https://github.com/brummer10/GxUltraCab.lv2)

- **GPL-2.0-or-later** (source headers): GxUltraCab 35.0.
  MOD recipe `gxultracab` builds `8e5fa23e93aa`.

### Guitarix team: [brummer10/GxUVox720k.lv2](https://github.com/brummer10/GxUVox720k.lv2)

- **GPL-2.0-or-later** (source headers): GxUVox720k 34.0.
  MOD recipe `gxuvox` builds `a7ad702c586b`.

### Guitarix team: [brummer10/GxValveCaster.lv2](https://github.com/brummer10/GxValveCaster.lv2)

- **GPL-3.0-or-later** (source headers): GxValveCaster 38.1.

### Guitarix team: [brummer10/GxVBassPreAmp.lv2](https://github.com/brummer10/GxVBassPreAmp.lv2)

- **GPL-3.0-or-later** (source headers): GxVBassPreAmp 34.0.
  MOD recipe `gxvbass` builds `d7f2f6aeada1`.

### Guitarix team: [brummer10/GxVintageFuzzMaster.lv2](https://github.com/brummer10/GxVintageFuzzMaster.lv2)

- **GPL-2.0-or-later** (source headers): GxVintageFuzzMaster 28.4.
  MOD recipe `gxvintagefuzzmaster` builds `8bec1997f655`.

### Guitarix team: [brummer10/GxVmk2.lv2](https://github.com/brummer10/GxVmk2.lv2)

- **GPL-3.0-or-later** (source headers): GxVMK2 34.0.
  MOD recipe `gxvmk2d` builds `c5bd4a74c7c1`.

### Guitarix team: [brummer10/GxVoodoFuzz.lv2](https://github.com/brummer10/GxVoodoFuzz.lv2)

- **GPL-2.0-or-later** (source headers): GxVoodooFuzz 28.3.
  MOD recipe `gxvoodoo` builds `7356f5aae5e7`.

### Guitarix team: [brummer10/GxZoom.lv2](https://github.com/brummer10/GxZoom.lv2)

- **GPL-2.0-or-later** (source headers): GxZoom 34.0.

### Guitarix team: [brummer10/XDarkTerror.lv2](https://github.com/brummer10/XDarkTerror.lv2)

- **0BSD AND GPL-3.0-or-later** (source headers): XDarkTerror 35.0.

### Guitarix team: [brummer10/XTinyTerror.lv2](https://github.com/brummer10/XTinyTerror.lv2)

- **0BSD AND GPL-2.0-or-later** (source headers): XTinyTerror 35.0.

### Guitarix team: [mod-audio/guitarix](https://github.com/mod-audio/guitarix)

- **GPL-2.0-or-later** (source headers): GxAmplifier-X 28.3, GxAmplifier Stereo 28.3, GxCabinet 28.3, GxWahwah 28.3, GxCompressor 28.3, GxColorSoundTonebender 28.3, GxDelay-Stereo 28.3, Gxdetune 28.3, Gxdigital\_delay 28.3, Gxdigital\_delay\_st 28.3, Gxduck\_delay 28.3, Gxduck\_delay\_st 28.3, GxEcho-Stereo 28.3, GxExpander 28.3, GxFlanger 28.3, GxFuzzMaster 28.3, GxFuzz 28.3, GxFuzzFaceJH-2 28.3, GxFuzzFaceFullerMod 28.3, GxCrybabyGCB95 28.3, GxHighFrequencyBrightener 28.3, GxHogsFoot 28.3, GxHornet 28.3, GxJCM800pre 28.3, GxJCM800pre ST 28.3, GxMultiBandDelay 28.3, GxMole 28.3, GxMuff 28.3, GxOC-2 28.3, GxPhaser 28.3, GxRangemaster 28.3, GxRedeye Vibro Chump 28.3, GxReverb-Stereo 28.3, Gxroom\_simulator 28.3, GxScreamingBird 28.3, Gxshimmizita 28.3, GxSustainer 28.3, Gxswitched\_tremolo 28.3, GxBooster 28.3, GxTiltTone 28.3, GxTubeScreamer 28.3, GxWah 28.3.
  MOD recipe `guitarix` builds `589dd79b2d7a`.
- **GPL-2.0-or-later** (source headers): GxBarkGraphicEQ 28.3, GxChorus-Stereo 28.3, GxGraphicEQ 28.3, GxMultiBandCompressor 28.3, GxMultiBandDistortion 28.3, GxMultiBandEcho 28.3, GxMultiBandReverb 28.3, GxTremolo 28.3, GxZita\_rev1-Stereo 28.3, GxAutoWah 28.3, GxTubeTremelo 28.3, GxTubeVibrato 28.3.
  MOD recipe `guitarix-labs` builds `589dd79b2d7a`.
- **GPL-2.0-or-later** (source headers): GxAlembic 28.3, Gx Studio Preamp Stereo 28.3.
  MOD recipe `guitarix-studiopre` builds `589dd79b2d7a`.

### Guitarix team: [mod-audio/gx_voxtb.lv2](https://github.com/mod-audio/gx_voxtb.lv2)

- **GPL-2.0-or-later** (source headers): GxVoxTonebender 28.3.
  MOD recipe `gxvoxtb` builds `186d3e99ea42`.

### Guitarix team: [mod-audio/GxSwitchlessWah.lv2](https://github.com/mod-audio/GxSwitchlessWah.lv2)

- **GPL-2.0-or-later** (source headers): GxSwitchlessWah 1.0.
  MOD recipe `gxswitchlesswah` builds `f712b18346fa`.

### GuitarML: [GuitarML/TS-M1N3](https://github.com/GuitarML/TS-M1N3)

- **GPL-3.0** (license file): TS-M1N3 2.1.

### Hanspeter Portner: [git.ventosus.ch/notes.lv2](https://git.ventosus.ch/notes.lv2)

- **Artistic-2.0** (source headers): Notes 2.0.
  MOD recipe `notes-lv2` builds release 0.2.0.

The address works with `git clone`, not in a browser.

### Igor Brkic: [Stazed/vocproc](https://github.com/Stazed/vocproc)

- **GPL-2.0-or-later** (source headers): VocProc.

The plugin's original site was hyperglitch.com. This repository is another copy of its source.

### Jacube (Battery-not-included): source unknown

- **NOASSERTION** (no statement found): WOW 0.0.

Neither the plugin nor a public repository states a license.

### Jan Janssen (MOD Devices): [mod-audio/mod-system-plugins](https://github.com/mod-audio/mod-system-plugins)

- **ISC** (license file): Compressor Advanced 1.1, Noise Gate Advanced 1.1, Compressor 1.1, Noise Gate 1.1.
  MOD recipe `mod-system-plugins` builds `edd5216ac8ad`. [Notice](./licenses/notices/mod-system-plugins.txt).

### Jan Janssen (VeJa Plugins): [VeJa-Plugins/Compressor](https://github.com/VeJa-Plugins/Compressor)

- **ISC** (license file): Compressor 1.1.
  [Notice](./licenses/notices/veja-compressor.txt).

### Janos Buttgereit: [JanosGit/Schrammel_OJD](https://github.com/JanosGit/Schrammel_OJD)

- **GPL-3.0-or-later** (source headers): Schrammel OJD 8.9.
  MOD recipe `schrammel-ojd` builds `03c0e84066d4`.

### Jatin Chowdhury: [jatinchowdhury18/KlonCentaur](https://github.com/jatinchowdhury18/KlonCentaur)

- **BSD-3-Clause** (license file): ChowCentaur 2.4.
  MOD recipe `chow-centaur` builds `f3bb633a593b`. [Notice](./licenses/notices/chow-centaur.txt).

### Jean Pierre Cimalando: [jpcima/rezonateur](https://github.com/jpcima/rezonateur)

- **BSL-1.0** (license file): Rézonateur stereo 0.0, Rézonateur 0.0.
  MOD recipe `rezonateur` builds `82b731344a96`. [Notice](./licenses/notices/rezonateur.txt).

### Jean Pierre Cimalando: [jpcima/string-machine](https://github.com/jpcima/string-machine)

- **GPL-2.0-or-later** (source headers): String machine stereo chorus 0.0, String machine chorus 0.0, String machine 0.0.
  MOD recipe `string-machine-labs` builds `20cba64cb518`.

### Jesse Chappell; MOD port: [mod-audio/sooperlooper-lv2-plugin](https://github.com/mod-audio/sooperlooper-lv2-plugin)

- **GPL-2.0-or-later** (source headers): SooperLooper 2x2 0.9, SooperLooper 0.9.
  MOD recipe `sooperlooper-lv2` builds `d3e80029ce4f`.

### Jim Auge': [Mondomod/dearmondo610](https://github.com/Mondomod/dearmondo610)

- **ISC** (plugin metadata only): DeArmondo610 1.2.

### Jim Auge': [Mondomod/dimensioniv](https://github.com/Mondomod/dimensioniv)

- **ISC** (plugin metadata only): Dimension IV 1.0.

### Jim Auge': [Mondomod/Echomatica](https://github.com/Mondomod/Echomatica)

- **ISC** (plugin metadata only): Echomatica 2.1.

### Lkjb: [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **MIT** (license file): Luftikus.
  MOD recipe `distrho-ports-labs` builds `d19e3eb1b79d`. [Notice](./licenses/notices/lkjb-plugins.txt).
- **MIT** (license file): ReFine 2.1.
  [Notice](./licenses/notices/lkjb-plugins.txt).

The MIT license is stated in [lkjbdsp/lkjb-plugins](https://github.com/lkjbdsp/lkjb-plugins).

### LSP Plugins: [lsp-plugins/lsp-plugins](https://github.com/lsp-plugins/lsp-plugins)

- **LGPL-3.0** (license file): LSP IR Mono 0.2, LSP IR Stereo 0.2.
  MOD recipe `lsp-plugins-impulsantworten` builds `d8feb926d889`.

### Luciano Dato: [lucianodato/noise-repellent](https://github.com/lucianodato/noise-repellent)

- **LGPL-3.0** (plugin metadata only): Noise repellent.

The shipped version declares LGPL-3.0. The current repository is GPL-3.0-or-later.

### Martin Eastwood, falkTX: [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins)

- **GPL-3.0-or-later** (source headers): MVerb 2.0.
  MOD recipe `dpf-plugins` builds `0e92714525c0`.

### Micah John: [micahvdm/profiler](https://github.com/micahvdm/profiler)

- **GPL-3.0-or-later** (source headers): Amp Profiler.

### Michael Willis, Rob vd Berg: [falkTX/dragonfly-reverb](https://github.com/falkTX/dragonfly-reverb)

- **GPL-3.0-or-later** (source headers): Dragonfly Early Reflections 4.6, Dragonfly Hall Reverb 4.6, Dragonfly Plate Reverb 4.6, Dragonfly Room Reverb 4.6.
  MOD recipe `dragonfly-reverb` builds `582b9c652480`.

### Mike Oliphant: [mod-audio/neural-amp-modeler-lv2](https://github.com/mod-audio/neural-amp-modeler-lv2)

- **GPL-3.0** (license file): Neural Amp Modeler 2.0.
  MOD recipe `neural-amp-modeler-lv2` builds `ec06c7580a26`.

### Mike Rawes, David Robillard: [gitlab.com/drobilla/blop.lv2](https://gitlab.com/drobilla/blop.lv2)

- **GPL-3.0-or-later** (source headers): Sawtooth 0.0, Square 0.0, Triangle 0.0.
  MOD recipe `blop-lv2` builds `25451be928b6`.

### MOD: [DISTRHO/PitchTrackingSeries](https://github.com/DISTRHO/PitchTrackingSeries)

- **GPL-3.0-or-later** (source headers): AudioToCV Pitch 2.0.
  MOD recipe `pitchtracking-series` builds `626f5d803405`.

### MOD: [mod-audio/mod-arpeggiator-lv2](https://github.com/mod-audio/mod-arpeggiator-lv2)

- **GPL-2.0-or-later** (source headers): Arpeggiator 1.2.
  MOD recipe `mod-arpeggiator` builds `a7e7a37aa013`.

### MOD: [mod-audio/mod-audio-mixer-lv2](https://github.com/mod-audio/mod-audio-mixer-lv2)

- **GPL-3.0** (plugin metadata only): Mixer Stereo 2.0, Mixer 2.0.
  MOD recipe `mod-audio-mixers` builds `406ed41d3ec5`.

### MOD: [mod-audio/mod-cabsim-IR-loader](https://github.com/mod-audio/mod-cabsim-IR-loader)

- **GPL-1.0-or-later** (plugin metadata only): IR loader cabsim 1.0.
  MOD recipe `mod-cabsim-ir-loader` builds `6fcc59f57f19`.

The author states only "GPL", with no version. Section 9 of the GPL then allows any published version.

### MOD: [mod-audio/mod-convolution-loader](https://github.com/mod-audio/mod-convolution-loader)

- **ISC** (source headers): Cabinet Loader 2.0, Convolution Loader 2.0.
  MOD recipe `mod-convolution-loader` builds `0da4507eab49`. [Notice](./licenses/notices/mod-convolution-loader.txt).

### MOD: [mod-audio/mod-volume-lv2](https://github.com/mod-audio/mod-volume-lv2)

- **GPL-2.0-or-later** (plugin metadata only): Volume 2x2 1.0, Volume 1.0.
  MOD recipe `mod-volume` builds `bc55d4f336b0`.

### MOD Team: [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins)

- **GPL-2.0-or-later** (plugin metadata only): Logic Operators 2.0, Audio to CV 3.0, CV ABS 1.0, Attenuverter Booster 3.0, CV Clock 3.0, Control to CV 3.0, CV Gate 1.0, CV meter 1.0, CV Parameter Modulation 1.0, Random Generator 1.0, CV Range Divider 3.0, CV Round 1.0, Slew Rate Limiter 1.0, CV Switchbox 1-2 1.0, CV Switchbox 2-1 1.0, CV Switchbox 1-3 1.0, CV Switchbox 3-1 1.0, MIDI to CV mono 3.1, MIDI to CV Poly 1.1.
  MOD recipe `mod-cv-plugins` builds `8a62355e65a3`.

### MOD Team: [mod-audio/mod-distortion](https://github.com/mod-audio/mod-distortion)

- **GPL-3.0** (license file): Open Big Muff 0.0, DS1 0.0.
  MOD recipe `mod-distortion` builds `e672d5feb9d6`.

### MOD Team: [mod-audio/mod-midi-utilities](https://github.com/mod-audio/mod-midi-utilities)

- **GPL-2.0-or-later** (source headers): MIDI SwitchBox 1-2 2.0, MIDI SwitchBox 1-2 2C 2.0, MIDI SwitchBox 1-3 2.0, MIDI SwitchBox 2-1 2.0, MIDI SwitchBox 2-1 2C 2.0, MIDI SwitchBox 3-1 2.0.
  MOD recipe `mod-midi-utilities` builds `c912a9556a02`.
- **GPL-2.0-or-later** (source headers): Peak To CC 0.0.
  MOD recipe `mod-midi-utilities-labs` builds `ffa812ca034d`.

### MOD Team: [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter)

- **GPL-1.0-or-later** (plugin metadata only): 2Voices 0.4, Capo 0.4, Drop 0.2, Harmonizer, Harmonizer2, HarmonizerCS, Super Capo, Super Whammy.
  MOD recipe `mod-pitchshifter` builds `efd26e6b02dd`.

The author states only "GPL", with no version. Section 9 of the GPL then allows any published version.

### MOD Team: [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities)

- **GPL-2.0** (license file): BandPassFilter 0.0, CrossOver 2 1.0, CrossOver 3 1.0, Gain 1.0, Gain 2x2 1.0, HighPassFilter 0.0, LowPassFilter 0.0, Switchbox 1-2 1.1, ToggleSwitch 1.1, Switchbox 1-2 ST 1.1, Switchbox 2-1 1.1, Switchbox 2-1 ST 1.1.
  MOD recipe `mod-utilities` builds `41ed0163ffcb`.
- **GPL-2.0** (license file): SwitchTrigger4 1.1.
  MOD recipe `mod-utilities-labs` builds `4a92aa81351c`.

### ndc Plugs: [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins)

- **MIT** (license file): Amplitude Imposer 0.1, Cycle Shifter 0.1, Soul Force 0.1.
  MOD recipe `dpf-plugins-labs` builds `0e92714525c0`. [Notice](./licenses/notices/ndc-plugs.txt).

### Nedko Arnaudov: [sources.debian.org/src/lv2vocoder](https://sources.debian.org/src/lv2vocoder)

- **GPL-2.0-only** (source headers): Vocoder.

### Nick Bailey: [thunderox/triceratops](https://github.com/thunderox/triceratops)

- **GPL-3.0** (license file): Triceratops.
  MOD recipe `triceratops-labs` builds release 0.3.0.

### Nick Dowell: [amsynth/amsynth](https://github.com/amsynth/amsynth)

- **GPL-2.0-or-later** (source headers): amsynth 1.5.
  MOD recipe `amsynth` builds release 1.6.3.

### OpenAV: [openAVproductions/openAV-ArtyFX](https://github.com/openAVproductions/openAV-ArtyFX)

- **GPL-2.0-or-later** (source headers): Bitta 2.0, Filta 2.0, Kuiza 2.0, Roomy 2.0.
  MOD recipe `artyfx` builds `9b147f25c5b0`.

### OpenAV: [openAVproductions/openAV-Sorcer](https://github.com/openAVproductions/openAV-Sorcer)

- **GPL-3.0-or-later** (source headers): Sorcer 2.0.
  MOD recipe `sorcer-labs` builds `0a8cef484174`.

### Patrick Kunz (TAL); MOD port: [mod-audio/mod-tal-noisemaker](https://github.com/mod-audio/mod-tal-noisemaker)

- **GPL-2.0-only** (source headers): Noise Maker - ME 1.1.
  MOD recipe `mod-tal-noisemaker` builds `cb71b646f190`.

### Paul Ferrand: [paulfd/batteur](https://github.com/paulfd/batteur)

- **BSD-2-Clause** (source headers): batteur 1.0.
  [Notice](./licenses/notices/batteur.txt).

### Paul Kellett (Maxim Digital Audio), David Robillard: [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2)

- **GPL-3.0-or-later** (source headers): MDA Ambience 0.3, MDA BeatBox 0.2, MDA DX10 0.3, MDA Degrade 0.2, MDA Detune 0.4, MDA DubDelay 0.7, MDA ePiano 0.4, MDA JX10 0.2, MDA Leslie 0.3, MDA Overdrive 0.4, MDA Piano 0.1, MDA RePsycho! 0.1, MDA RingMod 0.2, MDA RoundPan 0.2, MDA Shepard 0.4, MDA SubSynth 0.3, MDA ThruZero 0.3, MDA Vocoder 0.4.
  MOD recipe `mod-mda-lv2` builds `b2df88cb2854`.
- **GPL-3.0-or-later** (source headers): MDA Bandisto 0.5, MDA Combo 0.4, MDA De-ess 0.2, MDA Delay 0.4, MDA Dither 0.2, MDA Dynamics 0.2, MDA Image 0.3, MDA Limiter 0.2, MDA Loudness 0.1, MDA MultiBand 0.3, MDA RezFilter 0.1, MDA Splitter 0.2, MDA Stereo 0.2, MDA TalkBox 0.2, MDA TestTone 0.2, MDA Transient 0.1, MDA VocInput 0.2.
  MOD recipe `mod-mda-lv2-labs` builds `8d92c1f9ba80`.

### Pilal: [pilali/Dirty-Talk](https://github.com/pilali/Dirty-Talk)

- **ISC** (license file): Dirty Talk 4.0.
  [Notice](./licenses/notices/dirty-talk.txt).

### Pjotr Lasschuit: [pjotrompet/freaked](https://github.com/pjotrompet/freaked)

- **GPL-2.0** (license file): Freakclip 1.2, Freaktail 1.0, Prefreak 0.1.
  MOD recipe `freaked` builds `7f4fca70d7d4`.
- **GPL-2.0** (license file): Granulator 1.0.
  MOD recipe `freaked` builds `7f4fca70d7d4`.

### Plainweave Software: [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **GPL-2.0-or-later** (source headers): JuceOPL 2.0.

### Rakarrack Team; LV2 port by Spencer Jackson: [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2)

- **GPL-2.0-only** (source headers): rkr AlienWah 0.0, rkr Analog Phaser 0.0, rkr Arpie 0.0, rkr Cabinet 0.0, rkr Coil Crafter 0.0, rkr CompBand 0.0, rkr Compressor 0.0, rkr Derelict 0.0, rkr DistBand 0.0, rkr Dual Flange 0.0, rkr Echo 0.0, rkr Echotron 0.0, rkr Echoverse 0.0, rkr EQ 0.0, rkr Exciter 0.0, rkr Expander 0.0, rkr Harmonizer (no midi) 0.0, rkr Infinity 0.0, rkr Musical Delay 0.0, rkr MuTroMojo 0.0, rkr OpticalTrem 0.0, rkr Shelf Boost 0.0, rkr Shuffle 0.0, rkr StereoHarmonizer (no midi) 0.0, rkr StompBox 0.0, rkr Sustainer 0.0, rkr Synthfilter 0.0, rkr Valve 0.0, rkr VaryBand 0.0, rkr Vibe 0.0, rkr Vocoder 0.0, rkr WahWah 0.0.
  MOD recipe `rkrlv2-labs` builds `058fecf367b2`.
- **GPL-2.0-only** (source headers): Fuzz 0.0, rkr Distortion 0.0, rkr Flanger/Chorus 0.0, rkr Parametric EQ 0.0, rkr Reverb 0.0.
  MOD recipe `rkrlv2` builds `058fecf367b2`.

### remaincalm.org: [remaincalm/dpfports](https://github.com/remaincalm/dpfports)

- **LGPL-3.0** (license file): avocado 2.0, floaty 2.0, mud 2.0, paranoia 2.0.
  MOD recipe `remaincalm-plugins` builds `19fc07771baf`.

### Resonant DSP: [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **GPL-3.0-or-later** (source headers): Swanky Amp 2.4.
  MOD recipe `distrho-ports-v6` builds `9f93a1966f70`.

### Robin Gareus: [pantherb/setBfree](https://github.com/pantherb/setBfree)

- **GPL-2.0-or-later** (source headers): setBfree Organ Overdrive 2058.0, setBfree Organ Reverb 2058.0, setBfree Whirl Speaker - Extended Version 2058.0.
  MOD recipe `setbfree-labs` builds `30f1ec6267af`.
- **GPL-2.0-or-later** (source headers): setBfree DSP Tonewheel Organ 2058.0, setBfree Whirl Speaker (Old version) 2058.0.
  MOD recipe `setbfree` builds `30f1ec6267af`.
- **GPL-2.0-or-later** (source headers): setBfree Whirl Speaker 2058.0.
  MOD recipe `setbfree-mod` builds `30f1ec6267af`.

### Robin Gareus: [x42/balance.lv2](https://github.com/x42/balance.lv2)

- **GPL-2.0-or-later** (source headers): Stereo Balance Control 1538.0.
  MOD recipe `x42-plugins-labs` builds release 20160619.

### Robin Gareus: [x42/fat1.lv2](https://github.com/x42/fat1.lv2)

- **GPL-3.0-or-later** (source headers): x42-Autotune 2049.11, x42-Autotune (microtonal) 2049.11, x42-Autotune (scales) 2049.11.
  MOD recipe `x42-fat1` builds `474cdc9fa8ad`.

### Robin Gareus: [x42/fil4.lv2](https://github.com/x42/fil4.lv2)

- **GPL-2.0-or-later** (source headers): x42-eq - Parametric Equalizer Mono 1.1, x42-eq - Parametric Equalizer Stereo 1.1.
  MOD recipe `x42-fil4` builds `09d7b9f076cf`.

### Robin Gareus: [x42/mclk.lv2](https://github.com/x42/mclk.lv2)

- **GPL-2.0-or-later** (source headers): MIDI Clock Generator 0.0.
  MOD recipe `x42-mclk` builds `4d31ee52fbe0`.

### Robin Gareus: [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2)

- **GPL-2.0-or-later** (source headers): MIDI CC Map 1033.31, MIDI CC to Note 1033.31, MIDI Channel Filter 1033.31, MIDI Channel Map 1033.31, MIDI Channel Unisono 1033.31, MIDI Chord 1033.31, MIDI Chromatic Transpose 1033.31, MIDI Delayline 1033.31, MIDI Duplicate Blocker 1033.31, MIDI Enforce Scale 1033.31, MIDI Event Filter 1033.31, MIDI Key-Range Filter 1033.31, MIDI Keysplit 1033.31, MIDI Monophonic Legato 1033.31, MIDI N-Tap Delay 1033.31, MIDI Note to CC 1033.32, MIDI Note Toggle 1033.31, MIDI Note Transpose 1033.31, MIDI Note/Channel Map 1033.31, MIDI Quantization 1033.31, MIDI Remove Active Sensing 1033.31, MIDI Scale CC Value 1033.31, MIDI Simple Channel Filter 1033.31, MIDI Sostenuto 1033.31, MIDI Strum 1033.31, MIDI Velocity Adjust 1033.31, MIDI Velocity Randomization 1033.31, MIDI Velocity-Range Filter 1033.31.
  MOD recipe `x42-midifilter` builds `57e937f31327`.

### Robin Gareus: [x42/midigen.lv2](https://github.com/x42/midigen.lv2)

- **GPL-2.0-or-later** (source headers): MIDI Generator 512.0.
  MOD recipe `x42-midigen` builds `82a79c0cd3f0`.

### Robin Gareus: [x42/modmeter.lv2](https://github.com/x42/modmeter.lv2)

- **GPL-2.0-or-later** (source headers): Level Meter 0.0.
  MOD recipe `modmeter` builds `5c6e81456cb1`.

### Robin Gareus: [x42/modspectre.lv2](https://github.com/x42/modspectre.lv2)

- **GPL-2.0-or-later** (source headers): Spectrum Analyzer 517.21.
  MOD recipe `modspectre` builds `ec65c2fed8e6`.

### Robin Gareus: [x42/mtc.lv2](https://github.com/x42/mtc.lv2)

- **GPL-2.0-or-later** (source headers): MIDI Timecode (MTC) Generator 0.0.
  MOD recipe `x42-mtc` builds `c34f31bd14f9`.

### Robin Gareus: [x42/nodelay.lv2](https://github.com/x42/nodelay.lv2)

- **GPL-2.0-or-later** (source headers): No Delay Line 514.0.
  MOD recipe `x42-plugins-labs` builds release 20160619.

### Robin Gareus: [x42/stepseq.lv2](https://github.com/x42/stepseq.lv2)

- **GPL-2.0-or-later** (source headers): MIDI Step Sequencer16x8 777.5, MIDI Step Sequencer32x8 777.5, MIDI Step Sequencer8x16 777.5, MIDI Step Sequencer8x4 777.5, MIDI Step Sequencer8x8 777.5.
  MOD recipe `x42-stepseq` builds `f8f08815c3c7`.

### Robin Gareus: [x42/tinyamp.lv2](https://github.com/x42/tinyamp.lv2)

- **GPL-2.0-or-later** (source headers): TinyGain Mono 770.0, TinyGain Stereo 770.0.
  MOD recipe `x42-tinygain` builds `7da2876da03a`.

### Robin Gareus: [x42/tuna.lv2](https://github.com/x42/tuna.lv2)

- **GPL-2.0-or-later** (source headers): Instrument Tuner 0.0.
  MOD recipe `x42-tuna-lv2-labs` builds `54c0489df2e7`.

### Robin Gareus: [x42/xfade.lv2](https://github.com/x42/xfade.lv2)

- **GPL-2.0-or-later** (source headers): Stereo X-Fade 516.0.
  MOD recipe `x42-xfade` builds `96a0d05a0028`.

### Robin Gareus: [x42/zconvo.lv2](https://github.com/x42/zconvo.lv2)

- **GPL-3.0-or-later** (source headers): x42 - IR Convolver Mono 1.1, x42 - IR Convolver Stereo 1.1.
  MOD recipe `x42-zconvo` builds `348f266330de`.

### Ryan Powell: [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod)

- **GPL-3.0** (license file): Hex Chain Amp 2.51, Hex Chain Cabinet 1.45, Hex Chain Compressor 2.30, Hex Chain Delay 1.29, Hex Chain Drive 1.38, Hex Chain Fuzz 1.32, Hex Chain Noise Gate 1.27, Hex Forge 1.175, Hex Chain Modulation 1.34, Hex Chain Nail 1.25, Hex Chain Octave 1.26, Hex Chain Reverb 1.32, Hex Chain Input Trim 2.30, Hex Chain Wah 1.25.

### Sean Bolton, falkTX: [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins)

- **GPL-2.0-or-later** (source headers): Nekobi 2.1.
  MOD recipe `dpf-plugins` builds `0e92714525c0`.

### sensorium: [sensorium/sensorium-plugins](https://github.com/sensorium/sensorium-plugins)

- **GPL-3.0** (license file): TheCloud 0.1.
  MOD recipe `sensorium-plugins` builds `f00f451f9b14`.

### SHIRO: [ninodewit/SHIRO-Plugins](https://github.com/ninodewit/SHIRO-Plugins)

- **GPL-3.0** (license file): Harmless 2.0, Larynx 2.0, Modulay 2.0, Shiroverb 2.0.
  MOD recipe `shiro-plugins` builds `60a678ca6abd`.
- **GPL-3.0** (license file): Pitchotto 2.0.
  MOD recipe `shiro-plugins-labs` builds `60a678ca6abd`.

### Spencer Jackson: [ssj71/infamousPlugins](https://github.com/ssj71/infamousPlugins)

- **GPL-2.0-or-later** (source headers): the infamous bent delay 0.1, the infamous ewham 0.1.
  MOD recipe `infamous-plugins-labs` builds `8c42ee211171`.
- **GPL-2.0-or-later** (source headers): the infamous Hip2B 0.1, the infamous mindi 0.1, the infamous power cut 0.1, the infamous stuck 0.1, the infamous stuck stacker 0.1.
  MOD recipe `infamous-plugins` builds `8c42ee211171`.

### Stefan: [stefdoerr/boreas](https://github.com/stefdoerr/boreas)

- **ISC** (plugin metadata only): Boreas 1.0.

### Steve Harris: [swh/lv2](https://github.com/swh/lv2)

- **GPL-3.0** (license file): AM pitchshifter, Analogue Oscillator, Glame Bandpass Analog Filter, Glame Bandpass Filter, Bode frequency shifter, GLAME Butterworth Highpass, GLAME Butterworth Lowpass, Glame Butterworth X-over Filter, Comb delay line, cubic spline interpolation, Comb delay line, linear interpolation, Comb delay line, noninterpolating, Crossover distortion, Decimator, Delayorama, Gate, GVerb, Karaoke, Multivoice Chorus, Reverse Delay, Ringmod with LFO, Ringmod with two inputs, SC1, State Variable Filter, Tape Delay Simulation, Valve saturation.
  MOD recipe `swh-lv2-labs` builds `1aa77e5f443b`.

### stevie67: [stevie67/loopor](https://github.com/stevie67/loopor)

- **MIT** (license file): Loopor.
  MOD recipe `loopor-labs` builds `f89802c87db3`. [Notice](./licenses/notices/loopor.txt).

### TAL: [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **GPL-2.0-only** (source headers): TAL-Reverb-II.
  MOD recipe `tal-reverb` builds `e94c02e3030e`.

### TAL (Patrick Kunz): [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **GPL-2.0-only** (source headers): Tal-Dub-3, Tal-Filter-2, Tal-Filter, Tal-Reverb-III, Tal-Reverb, Tal-Vocoder-II.
  MOD recipe `distrho-ports-labs` builds `d19e3eb1b79d`.

### Tim Goetze; MOD port: [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2)

- **GPL-3.0-or-later** (source headers): C\* AmpVTS - Tube amp + Tone stack 9.24, C\* AutoFilter 9.24, C\* CEO - Chief Executive Oscillator 9.24, C\* CabinetIV - Idealised loudspeaker cabinet emulation 9.24, C\* Click - Metronome 9.24, C\* PhaserII - Mono phaser modulated by a Lorenz fractal 9.24, C\* Plate - Versatile plate reverb 9.24, C\* PlateX2 - Stereo in/out Versatile plate reverb 9.24, C\* Scape - Stereo delay + Filters 9.24, C\* Spice 9.24, C\* SpiceX2 9.24, C\* White - White noise generator 9.24, C\* Wider - Stereo image Synthesis 9.24.
  MOD recipe `caps-lv2` builds `efdef2601435`.
- **GPL-3.0-or-later** (source headers): C\* CabinetIII - Idealised loudspeaker cabinet emulation 9.24, C\* ChorusI - Mono chorus/flanger 9.24, C\* Compress - Mono compressor 9.24, C\* CompressX2 - Stereo compressor 9.24, C\* Eq10 - 10-band equalizer 9.24, C\* Eq10X2 - 10-band equalizer 9.24, C\* Fractal - Audio stream from deterministic chaos 9.24, C\* Narrower - Stereo image width reduction 9.24, C\* Noisegate - Attenuate noise resident in silence 9.24, C\* Saturate 9.24, C\* Sin - Sine wave generator 9.24, C\* ToneStack - Tone stack emulation 9.24.
  MOD recipe `caps-lv2-labs` builds `efdef2601435`.

### Tom Szilagyi; MOD port: [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2)

- **GPL-2.0-or-later** (source headers): TAP AutoPanner 7.2, TAP Chorus/Flanger 7.2, TAP Fractal Doubler 7.2, TAP Stereo Dynamics 7.2, TAP Mono Dynamics 7.2, TAP Stereo Echo 7.3, TAP Equalizer 7.2, TAP Equalizer/BW 7.2, TAP Pink/Fractal Noise 7.2, TAP Reflector 7.3, TAP Reverberator 7.2, TAP Sigmoid Booster 7.2, TAP Tremolo 7.3, TAP Tubewarmth 7.2.
  MOD recipe `tap-lv2` builds `de26a3c8c8c2`.
- **GPL-2.0-or-later** (source headers): TAP DeEsser 7.2, TAP Scaling Limiter 7.2, TAP Pitch Shifter 7.2, TAP Rotary Speaker 7.3, TAP Vibrato 7.2.
  MOD recipe `tap-lv2-labs` builds `de26a3c8c8c2`.

### tumbetoene: [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports)

- **GPL-2.0-or-later** (source headers): Wolpertinger 33.0.
  MOD recipe `distrho-ports-labs` builds `d19e3eb1b79d`.

### vallsv: [vallsv/midi-display.lv2](https://github.com/vallsv/midi-display.lv2)

- **GPL-3.0-or-later** (plugin metadata only): MIDI display 1.0.
  MOD recipe `vallsv-midi-display` builds `ccf031e74df9`.

### vallsv: [vallsv/setbfree-controller.lv2](https://github.com/vallsv/setbfree-controller.lv2)

- **GPL-2.0-or-later** (plugin metadata only): setBfree MIDI controller 1.0.
  MOD recipe `setbfree-controller` builds `259e15c1a020`.

### Vitling: [mod-audio/crypt](https://github.com/mod-audio/crypt)

- **GPL-3.0-or-later** (source headers): Crypt 0.3.
  MOD recipe `crypt` builds `1e0a3fd633f1`.

### ZynAddSubFX Team: [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx)

- **GPL-2.0-or-later** (source headers): ZynAddSubFX 7.6, ZynAlienWah 7.0, ZynChorus 7.0, ZynDistortion 7.0, ZynDynamicFilter 7.0, ZynEcho 7.0, ZynPhaser 7.0, ZynReverb 7.0.
  MOD recipe `zynaddsubfx-labs` builds `4d4aedf834db`.

### Plugin interface artwork

The `modgui` artwork in these bundles is from MOD (MOD Devices GmbH) and has its own license.

- **All rights reserved**: `TAL-NoiseMaker-ME.lv2`, `mod-ams.lv2`.
- **CC-BY-NC-ND-4.0**: `AudioToCVPitch.lv2`, `distrho-a-fluidsynth.lv2`, `gx_bajatubedriver.lv2`, `gx_shimmizita.lv2`, `gx_studiopre.lv2`, `gx_supersonic.lv2`, `gx_timray.lv2`, `logic-operators.lv2`, `midi-switchbox_1-2.lv2`, `midi-switchbox_1-2_2C.lv2`, `midi-switchbox_1-3.lv2`, `midi-switchbox_2-1.lv2`, `midi-switchbox_2-1_2C.lv2`, `midi-switchbox_3-1.lv2`, `mod-arpeggiator.lv2`, `mod-audio-to-cv.lv2`, `mod-cv-abs.lv2`, `mod-cv-attenuverter.lv2`, `mod-cv-clock.lv2`, `mod-cv-control.lv2`, `mod-cv-gate.lv2`, `mod-cv-meter.lv2`, `mod-cv-parameter-modulation.lv2`, `mod-cv-random.lv2`, `mod-cv-range.lv2`, `mod-cv-round.lv2`, `mod-cv-slew.lv2`, `mod-cv-switch1.lv2`, `mod-cv-switch2.lv2`, `mod-cv-switch3.lv2`, `mod-cv-switch4.lv2`, `mod-midi-to-cv-mono.lv2`, `mod-midi-to-cv-poly.lv2`, `switchbox_1-2_st.lv2`, `switchbox_2-1.lv2`, `switchbox_2-1_st.lv2`.
