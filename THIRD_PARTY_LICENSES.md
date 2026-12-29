# Third-Party Licenses

This document lists third-party software components included in or distributed with this project's Raspberry Pi OS image and software stack, along with their respective licenses. It is provided to satisfy attribution and license-disclosure obligations for all bundled open source components.

> **Scope:** This file covers the contents of the **pi-gen-pistomp built OS image** released for download — the full system that runs on the device, including the OS, system services (jack2, mod-host, mod-ui, etc.), Python runtime dependencies, and LV2 plugins. This repository is both the build system that produces that image *and* the staging ground for the custom `.deb` packages it ships — the packages built under `debpkgs/` are published from this repo's `gh-pages` apt repository, so their upstream licenses are disclosed here rather than in the downstream `pi-stomp` application repo.

**This project's own build scripts and packaging (this repository) are licensed under AGPL-3.0-or-later**, with the exception of files retained from the upstream `RPi-Distro/pi-gen` project, which remain BSD-3-Clause ([`LICENSE-pi-gen`](./LICENSE-pi-gen)). Components below are run as independent system services, separate processes, or standalone `.deb` packages (communicating via IPC, D-Bus, sockets, or HTTP) rather than linked into this project's own codebase, except where noted.

**Original LV2 plugin authors retain rights to their respective plugins and branding.** The same goes for the authors of every other component listed here; we claim no rights to their work.

> **A note on accuracy:** This file was compiled largely through automated extraction, then checked by hand against each plugin's source where we could find it. Errors or omissions may exist. If you are a rights holder or maintainer and believe an entry here is missing, incorrect, or needs attribution changes, please [open an issue](../../issues) or contact the maintainer of this repository.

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
| jackbridge | (JackRouter fork) | MIT | TreeFallSound, orig. madhatter68 | [github.com/TreeFallSound/pistomp-companion](https://github.com/TreeFallSound/pistomp-companion.git) |
| Linux kernel (PREEMPT_RT) | 6.18.36 | GPL-2.0-only | Linux contributors, Raspberry Pi | [github.com/raspberrypi/linux](https://github.com/raspberrypi/linux) |
| lg-pistomp | v0.2.2 | Unlicense | joan2937 | [github.com/joan2937/lg](https://github.com/joan2937/lg.git) |
| libzita-convolver4 | 4.0.3-2+b2 (Debian's package, unmodified) | GPL-3.0+ | Fons Adriaensen | [debpkgs/libzita-convolver4/source](./debpkgs/libzita-convolver4/source) |
| mod-host (`mod-host-pistomp`) | 0.10.6 | GPL v3+ | mod-audio | [github.com/TreeFallSound/mod-host](https://github.com/TreeFallSound/mod-host), fork of [mod-audio/mod-host](https://github.com/mod-audio/mod-host) |
| mod-midi-merger | None | ISC | mod-audio | [github.com/mod-audio/mod-midi-merger](https://github.com/mod-audio/mod-midi-merger) |
| mod-ttymidi | None | GPL | mod_audio | [github.com/moddevices/mod-ttymidi](https://github.com/moddevices/mod-ttymidi.git) |
| mod-ui | v0.99.8 | AGPL-3.0 | mod-audio | [github.com/TreeFallSound/mod-ui](https://github.com/TreeFallSound/mod-ui.git) |
| parametric-amp-lv2 | 0.1.0 | GPL-3.0 | Cam Gorrie, based on Mike Oliphant's neural-amp-modeler-lv2 | [github.com/sastraxi/parametric-amp-lv2](https://github.com/sastraxi/parametric-amp-lv2) |
| pi-gen | 2025-11-24-raspios-bookworm-arm64 | BSD-3-Clause ([full text](./LICENSE-pi-gen)) | RPi-Distro | [github.com/RPi-Distro/pi-gen](https://github.com/RPi-Distro/pi-gen) |
| ratatouille-lv2 | 0.9.12 | BSD-3-Clause | brummer (Hermann Meyer) | [github.com/brummer10/Ratatouille.lv2](https://github.com/brummer10/Ratatouille.lv2) |
| rpi-preseed | git 8afb19fe | Apache-2.0 | Raspberry Pi Ltd | [github.com/raspberrypi/rpi-preseed](https://github.com/raspberrypi/rpi-preseed) |
| sfizz-pistomp (sfizz-ui) | 1.2.3 | BSD-2-Clause | sfztools | [github.com/sfztools/sfizz-ui](https://github.com/sfztools/sfizz-ui.git) |
| temper-pistomp | 1.0.3 (headless build) | GPL-3.0+ ⁴ | Creative Intent, ported by DISTRHO | [github.com/TreeFallSound/DISTRHO-Ports](https://github.com/TreeFallSound/DISTRHO-Ports/tree/pistomp) |
| touchosc2midi | 0.0.12 | MIT | BlokasLabs | [github.com/BlokasLabs/touchosc2midi](https://github.com/BlokasLabs/touchosc2midi.git) |
| veja-1960-cab-lv2 | (Marshall 1960) | ISC (assumed) ³ | VeJa-Plugins (Jan Janssen) | [github.com/VeJa-Plugins/Marshall-1960](https://github.com/VeJa-Plugins/Marshall-1960.git) |
| veja-bass-cab-lv2 | (Bass Cabinets) | ISC (assumed) ³ | VeJa-Plugins (Jan Janssen) | [github.com/VeJa-Plugins/Bass-Cabinets](https://github.com/VeJa-Plugins/Bass-Cabinets.git) |

> **Note:** `mod-ui` is distributed from this project's own fork (TreeFallSound/mod-ui), tracking upstream mod-audio/mod-ui, AGPL-3.0. `jackbridge` packages this project's own fork of `madhatter68/JackRouter` (MIT), now `jackbridge/pi/` in TreeFallSound/pistomp-companion, which provides the netJACK2 bridge helper scripts.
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

| Package | Version | License | Source |
|---|---|---|---|
| Adafruit-Blinka | 8.68.1, 9.1.0 | MIT License | [link](https://github.com/adafruit/Adafruit_Blinka) |
| Adafruit-Blinka-Raspberry-Pi5-Neopixel | 1.0.0rc2 | GPL-2.0 | [link](https://github.com/adafruit/Adafruit_Blinka_Raspberry_Pi5_Neopixel) |
| adafruit-circuitpython-busdevice | 5.2.14, 5.2.17 | MIT License | [link](https://github.com/adafruit/Adafruit_CircuitPython_BusDevice) |
| adafruit-circuitpython-connectionmanager | 3.1.6, 3.1.8 | MIT License | [link](https://github.com/adafruit/Adafruit_CircuitPython_ConnectionManager) |
| adafruit-circuitpython-mcp3xxx | 1.5.2 | MIT | [link](https://github.com/adafruit/Adafruit_CircuitPython_MCP3xxx) |
| adafruit-circuitpython-neopixel | 6.3.18 | MIT License | [link](https://github.com/adafruit/Adafruit_CircuitPython_NeoPixel) |
| adafruit-circuitpython-pixelbuf | 2.0.10 | MIT License | [link](https://github.com/adafruit/Adafruit_CircuitPython_Pixelbuf) |
| adafruit-circuitpython-requests | 4.1.15, 4.1.17 | MIT License | [link](https://github.com/adafruit/Adafruit_CircuitPython_Requests) |
| adafruit-circuitpython-rgb-display | 3.14.3, 3.14.6 | MIT License | [link](https://github.com/adafruit/Adafruit_CircuitPython_RGB_Display) |
| adafruit-circuitpython-typing | 1.12.3 | MIT License | [link](https://github.com/adafruit/Adafruit_CircuitPython_Typing) |
| Adafruit-PlatformDetect | 3.85.0, 3.88.0 | MIT License | [link](https://github.com/adafruit/Adafruit_Python_PlatformDetect) |
| Adafruit-PureIO | 1.1.11 | MIT License | [link](https://github.com/adafruit/Adafruit_Python_PureIO) |
| aggdraw | 1.5.0 | MIT-CMU | [link](https://github.com/pytroll/aggdraw) |
| binho-host-adapter | 0.1.6 | MIT License | [link](https://binho.io) |
| browsepy | 0.5.6 | MIT License | [link](https://github.com/ergoithz/browsepy) |
| cffi | 2.0.0 | MIT | [link](https://cffi.readthedocs.io/en/latest/whatsnew.html) |
| colorzero | 2.0 | BSD License | [link](https://github.com/waveform80/colorzero) |
| contourpy | 1.3.3 | BSD License | [link](https://github.com/contourpy/contourpy) |
| cycler | 0.12.1 | BSD License | [link](https://github.com/matplotlib/cycler) |
| Cython | 3.0.12 | Apache Software License | [link](https://cython.org/) |
| dbus-fast | 5.0.22 | MIT License | [link](https://github.com/bluetooth-devices/dbus-fast) |
| fonttools | 4.61.1 | MIT | [link](http://github.com/fonttools/fonttools) |
| gpiozero | 2.0.1 | BSD License | [link](https://gpiozero.readthedocs.io/) |
| JACK-Client | 0.5.5 | MIT License | [link](http://jackclient-python.readthedocs.io/) |
| kiwisolver | 1.4.9 | BSD License | [link](https://github.com/nucleic/kiwi) |
| lgpio | 0.2.2.0 | unlicense.org | [link](http://abyz.me.uk/lg/py_lgpio.html) |
| matplotlib | 3.10.8 | Python Software Foundation License | [link](https://github.com/matplotlib/matplotlib) |
| mod | 0.99.8 | GPLv3 | [link](http://moddevices.com/) |
| msgspec | 0.21.1 | BSD-3-Clause | [link](https://github.com/jcrist/msgspec) |
| numpy | 2.4.4 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | [link](https://numpy.org) |
| packaging | 25.0 | Apache Software License; BSD License | [link](https://github.com/pypa/packaging) |
| pillow | 12.3.0, 13.0.0 | MIT-CMU | [link](https://python-pillow.org) |
| pip | 25.1.1, 26.3.1 | MIT License | [link](https://github.com/pypa/pip) |
| pycparser | 3.0 | BSD-3-Clause | [link](https://github.com/eliben/pycparser) |
| pycryptodome | 4.8.0 | BSD-2-Clause AND Unlicense AND MIT | [link](https://github.com/Legrandin/pycryptodome) |
| pyftdi | 0.57.1, 0.57.2 | BSD-3-Clause | [link](http://github.com/eblot/pyftdi) |
| pygame-ce | 2.5.7 | GNU Library or Lesser General Public License (LGPL) | [link](https://github.com/pygame-community/pygame-ce) |
| pyliblo3 | 0.16.3 | LGPL | [link](https://github.com/gesellkammer/pyliblo3) |
| pyparsing | 3.2.5 | MIT | [link](https://github.com/pyparsing/pyparsing) |
| pyserial | 3.5 | BSD License | [link](https://github.com/pyserial/pyserial) |
| pystache | 0.6.8 | MIT License | [link](http://github.com/defunkt/pystache) |
| python-dateutil | 2.9.0.post0 | BSD License; Apache Software License | [link](https://github.com/dateutil/dateutil) |
| python-rtmidi | 1.5.8 | MIT License | [link](https://github.com/SpotlightKid/python-rtmidi) |
| pyusb | 1.3.1 | BSD License | [link](https://github.com/pyusb/pyusb) |
| PyYAML | 6.0.3 | MIT License | [link](https://pyyaml.org/) |
| qrcode | 8.2 | BSD License | [link](https://github.com/lincolnloop/python-qrcode) |
| rpi-lgpio | 0.6 | BSD License | [link](https://rpi-lgpio.readthedocs.io/) |
| rpi_ws281x | 5.0.0 | MIT License | [link](https://github.com/rpi-ws281x/rpi-ws281x-python) |
| setuptools | 79.0.1, 82.0.1 | MIT | [link](https://github.com/pypa/setuptools) |
| six | 1.17.0 | MIT License | [link](https://github.com/benjaminp/six) |
| spidev | 3.8 | MIT License | [link](http://github.com/doceme/py-spidev) |
| sysv_ipc | 1.1.0, 1.2.0 | BSD License | [link](https://github.com/osvenskan/sysv_ipc) |
| tornado | 4.3 | Apache Software License | [link](http://www.tornadoweb.org/) |
| touchosc2midi | 0.0.12 | MIT License | [link](https://github.com/velolala/touchosc2midi) |
| typing_extensions | 4.15.0 | PSF-2.0 | [link](https://github.com/python/typing_extensions) |
| uvloop | 0.22.1 | Apache Software License; MIT License | [link](https://github.com/MagicStack/uvloop) |
| websockets | 16.0 | BSD-3-Clause | [link](https://github.com/python-websockets/websockets) |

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

Where a plugin's own metadata disagrees with its source code, the license here is the one in the source. ¹ marks a license that only the plugin's metadata states.

**No license found:** The Function, The Pilgrim, WOW, dRowAudio Tremolo.

### Aida DSP

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| AIDA-X | 1.1 | GPL-3.0-or-later | [AidaDSP/aidadsp-lv2](https://github.com/AidaDSP/aidadsp-lv2) |

### Antanas Bruzas

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| abGate | 2.0 | LGPL-3.0-or-later | [antanasbruzas/abGate](https://github.com/antanasbruzas/abGate) |

### Artican

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| The Function | 2.0 | None found | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| The Pilgrim | 2.0 | None found | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |

### Aurelien Leblond (blablack)

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Downsampler - Mono | — | GPL-3.0 | [blablack/deteriorate-lv2](https://github.com/blablack/deteriorate-lv2) |
| Downsampler - Stereo | — | GPL-3.0 | [blablack/deteriorate-lv2](https://github.com/blablack/deteriorate-lv2) |
| Granulator - Mono | — | GPL-3.0 | [blablack/deteriorate-lv2](https://github.com/blablack/deteriorate-lv2) |
| Granulator - Stereo | — | GPL-3.0 | [blablack/deteriorate-lv2](https://github.com/blablack/deteriorate-lv2) |

### Bernhard Rusch

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Molot Lite Mono | 0.1 | GPL-3.0-or-later | [bernhardrusch/molot-lite-mono-lv2](https://github.com/bernhardrusch/molot-lite-mono-lv2) |

### Bollie

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Bollie Delay XT | 0.1 | GPL-3.0-or-later | [MrBollie/bolliedelayxt.lv2](https://github.com/MrBollie/bolliedelayxt.lv2) |
| Bollie Delay | 2.6 | GPL-3.0-or-later | [MrBollie/bolliedelay.lv2](https://github.com/MrBollie/bolliedelay.lv2) |

### brummer

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| bluesbreaker | 1.0 | 0BSD | [brummer10/bluesbreaker.lv2](https://github.com/brummer10/bluesbreaker.lv2) |
| CollisionDrive | 1.3 | 0BSD AND GPL-3.0-or-later | [brummer10/CollisionDrive](https://github.com/brummer10/CollisionDrive) |
| FatFrog | 35.7 | 0BSD AND GPL-2.0-or-later | [brummer10/FatFrog](https://github.com/brummer10/FatFrog) |
| Harmonic Exciter | 1.0 | 0BSD | [brummer10/HarmonicExciter](https://github.com/brummer10/HarmonicExciter) |
| LittleFly | 35.0 | 0BSD AND GPL-2.0-or-later | [brummer10/LittleFly.lv2](https://github.com/brummer10/LittleFly.lv2) |
| MetalTone | 1.2 | 0BSD AND GPL-3.0-or-later | [brummer10/MetalTone](https://github.com/brummer10/MetalTone) |
| Neural Record | 1.3 | GPL-2.0-or-later | [brummer10/neuralrecord](https://github.com/brummer10/neuralrecord) |
| PowerAmpImpulses | 1.1 | GPL-3.0-or-later | [brummer10/ModularAmpToolKit.lv2](https://github.com/brummer10/ModularAmpToolKit.lv2) |
| PowerAmpTubes | 1.1 | GPL-3.0-or-later | [brummer10/ModularAmpToolKit.lv2](https://github.com/brummer10/ModularAmpToolKit.lv2) |
| PreAmpImpulses | 1.1 | GPL-3.0-or-later | [brummer10/ModularAmpToolKit.lv2](https://github.com/brummer10/ModularAmpToolKit.lv2) |
| PreAmpTubes | 1.1 | GPL-3.0-or-later | [brummer10/ModularAmpToolKit.lv2](https://github.com/brummer10/ModularAmpToolKit.lv2) |
| Record-Mono Mini | 2.2 | GPL-2.0-or-later | [brummer10/screcord.lv2](https://github.com/brummer10/screcord.lv2) |
| Record-Mono | 2.2 | GPL-2.0-or-later | [brummer10/screcord.lv2](https://github.com/brummer10/screcord.lv2) |
| Record-Quad Mini | 2.2 | GPL-2.0-or-later | [brummer10/screcord.lv2](https://github.com/brummer10/screcord.lv2) |
| Record-Quad | 2.2 | GPL-2.0-or-later | [brummer10/screcord.lv2](https://github.com/brummer10/screcord.lv2) |
| Record-Stereo Mini | 2.2 | GPL-2.0-or-later | [brummer10/screcord.lv2](https://github.com/brummer10/screcord.lv2) |
| Record-Stereo | 2.2 | GPL-2.0-or-later | [brummer10/screcord.lv2](https://github.com/brummer10/screcord.lv2) |
| Rumor | 1.2 | 0BSD AND GPL-3.0-or-later | [brummer10/Rumor](https://github.com/brummer10/Rumor) |
| VintageAC30 | 1.0 | 0BSD | [brummer10/VintageAC30.lv2](https://github.com/brummer10/VintageAC30.lv2) |

### bx5a,romi1502

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Mr. Freeze | 0.1 | GPL-1.0-or-later ¹ | [romi1502/MrFreeze](https://github.com/romi1502/MrFreeze) |

Mr. Freeze: The author states only "GPL", with no version. Section 9 of the GPL then allows any published version.

### Calf Studio Gear

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Calf Bass Enhancer | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Compensation Delay Line | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Compressor | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Crusher | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Envelope Filter | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Equalizer 5 Band | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Exciter | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Filter | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Flanger | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Gate | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Mono Compressor | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Monosynth | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Multi Chorus | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Organ | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Phaser | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Pulsator | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Reverb | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Saturator | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Vintage Delay | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |
| Calf Wavetable | — | LGPL-2.0-or-later AND GPL-2.0-or-later | [calf-studio-gear/calf](https://github.com/calf-studio-gear/calf) |

### Chris Cannam (Particular Programs Ltd.); LV2 by falkTX

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Rubberband (Mono) | 8.2 | GPL-2.0-or-later | [falkTX/rubberband](https://github.com/falkTX/rubberband) |
| Rubberband (Stereo) | 8.2 | GPL-2.0-or-later | [falkTX/rubberband](https://github.com/falkTX/rubberband) |

### Chris Johnson (Airwindows); LV2 port by Hannes Braun

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Acceleration2 | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| ADClip7 | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Baxandall | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Capacitor | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Capacitor2 | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Channel8 | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| ClipOnly | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| ClipOnly2 | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Console7Buss | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Console7Cascade | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Console7Channel | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Console7Crunch | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| DeBess | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Dyno | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| EdIsDim | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| EveryTrim | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Galactic | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Mackity | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| MidSide | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Mojo | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| MV | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Nikola | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| PocketVerbs | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Pressure5 | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Sidepass | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Spiral | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| StarChild | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |
| Vibrato | 2.0 | MIT ([notice](./licenses/notices/airwindows-lv2.txt)) | [hannesbraun/airwindows-lv2](https://github.com/hannesbraun/airwindows-lv2) |

### Damien Zammit

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| ZamAutoSat | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZaMaximX2 | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamComp | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamCompX2 | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamDelay | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamEQ2 | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamGate | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamGateX2 | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamGEQ31 | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamHeadX2 | 2.14 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamPhono | 2.14 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamTube | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZaMultiComp | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZaMultiCompX2 | 2.7 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |
| ZamVerb | 2.14 | GPL-2.0-or-later | [zamaudio/zam-plugins](https://github.com/zamaudio/zam-plugins) |

### Damien Zammit, Robin Gareus and others; ported by DISTRHO

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| DIE Compressor (stereo) | 2.2 | GPL-2.0-or-later | [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins) |
| DIE Compressor | 2.2 | GPL-2.0-or-later | [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins) |
| DIE Delay | 4.2 | GPL-2.0-or-later | [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins) |
| DIE EQ | 2.2 | GPL-2.0-or-later | [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins) |
| DIE Expander (stereo) | 2.2 | GPL-2.0-or-later | [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins) |
| DIE Expander | 2.2 | GPL-2.0-or-later | [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins) |
| DIE Fluid Synth | 2.2 | GPL-2.0-or-later | [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins) |
| DIE Reverb | 2.4 | GPL-2.0-or-later | [DISTRHO/DIE-Plugins](https://github.com/DISTRHO/DIE-Plugins) |

### Datsounds

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Obxd | 2.0 | GPL-2.0-only | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |

### dcoredump

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Dexed | 0.2 | GPL-3.0-or-later | [dcoredump/dexed.lv2](https://github.com/dcoredump/dexed.lv2) |

### devcurmudgeon

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| ALO | 0.9 | MIT ([notice](./licenses/notices/alo.txt)) | [devcurmudgeon/alo](https://github.com/devcurmudgeon/alo) |

### DISTRHO

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| 3 Band EQ | 2.0 | LGPL-3.0 | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| 3 Band Splitter | 2.0 | LGPL-3.0 | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| MaBitcrush | 0.1 | LGPL-3.0 | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| MaFreeverb | 0.1 | LGPL-3.0 | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| MaGigaverb | 0.1 | LGPL-3.0 | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| MaPitchshift | 0.1 | LGPL-3.0 | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| Ping Pong Pan | 2.0 | LGPL-3.0 | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |

### Dougal Stewart

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Aether | 2.1 | MIT ([notice](./licenses/notices/aether.txt)) | [Dougal-s/Aether](https://github.com/Dougal-s/Aether) |

### dRowAudio

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| dRowAudio Tremolo | — | None found | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| dRowAudio: Distortion Shaper | — | GPL-2.0-or-later | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| dRowAudio: Distortion | — | GPL-2.0-or-later | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| dRowAudio: Flanger | — | GPL-2.0-or-later | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| dRowAudio: Reverb | — | GPL-2.0-or-later | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |

dRowAudio Tremolo: The other dRowAudio plugins carry GPL headers; this one says only "All rights reserved".

### falkTX

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| AirFont320 | 2.0 | LGPL-2.0-or-later | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Audio Capture | 0.0 | AGPL-3.0 ¹ | [falkTX/audio-bridge](https://github.com/falkTX/audio-bridge) |
| Audio File | 150.22 | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| Audio Gain (Mono) | 2.0 | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| Audio Gain (Stereo) | 2.0 | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| Audio Playback | 0.0 | AGPL-3.0 ¹ | [falkTX/audio-bridge](https://github.com/falkTX/audio-bridge) |
| Black Pearl 4A | 2.0 | LGPL-2.0-or-later | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Black Pearl 4B | 2.0 | LGPL-2.0-or-later | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Black Pearl 5 | 2.0 | LGPL-2.0-or-later | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Bass | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Brass | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Chromatic Percussion | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Drums | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Ensemble | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Ethnic | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Guitars | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Organs | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Percussion | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Pianos | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Pipes | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Reeds | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid SoundFX | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid Strings | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid SynthFX | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid SynthLeads | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Fluid SynthPads | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| FluidGM | 2.0 | LGPL-2.0-or-later ([notice](./licenses/notices/fluid-soundfont.txt)) | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |
| Kars | 2.1 | ISC ([notice](./licenses/notices/kars.txt)) | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| MIDI Channel Filter | — | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| MIDI Channelize | — | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| MIDI File | 150.22 | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| MIDI Gain | — | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| MIDI Join | — | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| MIDI Split | — | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| MIDI Transpose | — | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |
| Portal Sink | — | ISC ¹ | [falkTX/portal-lv2](https://github.com/falkTX/portal-lv2) |
| Portal Source | — | ISC ¹ | [falkTX/portal-lv2](https://github.com/falkTX/portal-lv2) |
| Red Zeppelin 5 | 2.0 | LGPL-2.0-or-later | [mod-audio/FluidPlug](https://github.com/mod-audio/FluidPlug) |

Audio Capture, Audio Playback, Portal Sink, Portal Source: The source repository is no longer public, so the license comes from the shipped plugin metadata.

AirFont320 (soundfont): GPL-2.0-or-later, Milton Paredes.

Black Pearl 4A, Black Pearl 4B, Black Pearl 5, Red Zeppelin 5 (soundfonts): CC-BY-SA-3.0, Glen MacArthur (AVL Drumkits).

Fluid plugins (FluidR3 soundfont): MIT, Frank Wen. FluidR3's embedded comment says "do not redistribute". Its author later released it under the MIT license, as [Debian's copyright file](https://metadata.ftp-master.debian.org/changelogs/main/f/fluid-soundfont/unstable_copyright) records.

### Fons Adriaensen, David Robillard

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| 4-Band Parametric Filter | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Auto-wah | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| CS Chorus 1 | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| CS Chorus 2 | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| CS Phaser 1 with LFO | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| CS Phaser 1 | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Moog High-Pass Filter 1 | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Moog Low-Pass Filter 1 | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Moog Low-Pass Filter 2 | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Moog Low-Pass Filter 3 | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Moog Low-Pass Filter 4 | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Pulse VCO | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Rec VCO | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| reverb | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| reverb-amb | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Saw VCO | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |
| Triple chorus | 0.0 | GPL-2.0-or-later | [gitlab.com/drobilla/fomp](https://gitlab.com/drobilla/fomp) |

### Fraser Stuart (Invada)

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Invada Compressor (mono) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Compressor (stereo) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Delay Munge (mono in) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Delay Munge (sum L+R in) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Early Reflection Reverb (mono in) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Early Reflection Reverb (sum L+R in) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada High Pass Filter (mono) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada High Pass Filter (stereo) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Input Module | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Low Pass Filter (mono) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Low Pass Filter (stereo) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Stereo Phaser (mono in) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Stereo Phaser (stereo in) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Stereo Phaser (sum L+R in) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Test Tones | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Tube Distortion (mono) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |
| Invada Tube Distortion (stereo) | 2.1 | GPL-2.0-or-later | [launchpad.net/invada-studio](https://launchpad.net/invada-studio) |

### Gerald Mwangi

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Guitar Midi | — | GPL-3.0-or-later | [geraldmwangi/GuitarMidi-LV2](https://github.com/geraldmwangi/GuitarMidi-LV2) |

### Guitarix team

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Gx Studio Preamp Stereo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxAlembic | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxAmplifier Stereo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxAmplifier-X | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxAutoWah | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxAxisFace | 34.0 | GPL-2.0-or-later | [brummer10/GxAxisFace.lv2](https://github.com/brummer10/GxAxisFace.lv2) |
| GxBaJaTubeDriver | 35.0 | GPL-2.0-or-later | [brummer10/GxBaJaTubeDriver.lv2](https://github.com/brummer10/GxBaJaTubeDriver.lv2) |
| GxBarkGraphicEQ | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxBlueAmp | 35.0 | GPL-2.0-or-later | [brummer10/GxBlueAmp.lv2](https://github.com/brummer10/GxBlueAmp.lv2) |
| GxBoobTube | 35.0 | GPL-3.0-or-later | [brummer10/GxBoobTube.lv2](https://github.com/brummer10/GxBoobTube.lv2) |
| GxBooster | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxBottleRocket | 34.0 | GPL-2.0-or-later | [brummer10/GxBottleRocket.lv2](https://github.com/brummer10/GxBottleRocket.lv2) |
| GxCabinet | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxChorus-Stereo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxClubDrive | 37.0 | GPL-3.0-or-later | [brummer10/GxClubDrive.lv2](https://github.com/brummer10/GxClubDrive.lv2) |
| GxColorSoundTonebender | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxCompressor | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxCreamMachine | 34.0 | GPL-3.0-or-later | [brummer10/GxCreamMachine.lv2](https://github.com/brummer10/GxCreamMachine.lv2) |
| GxCrybabyGCB95 | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxDelay-Stereo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxDenoiser2 | 35.0 | GPL-2.0-or-later | [brummer10/GxDenoiser2.lv2](https://github.com/brummer10/GxDenoiser2.lv2) |
| Gxdetune | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| Gxdigital\_delay | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| Gxdigital\_delay\_st | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxDistortionPlus | 36.0 | GPL-3.0-or-later | [brummer10/GxDistortionPlus.lv2](https://github.com/brummer10/GxDistortionPlus.lv2) |
| GxDOP250 | 34.0 | GPL-2.0-or-later | [brummer10/GxDOP250.lv2](https://github.com/brummer10/GxDOP250.lv2) |
| Gxduck\_delay | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| Gxduck\_delay\_st | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxEcho-Stereo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxEpic | 35.0 | GPL-2.0-or-later | [brummer10/GxEpic.lv2](https://github.com/brummer10/GxEpic.lv2) |
| GxEternity | 35.0 | GPL-3.0-or-later | [brummer10/GxEternity.lv2](https://github.com/brummer10/GxEternity.lv2) |
| GxExpander | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxFenderizer | 35.0 | GPL-3.0-or-later | [brummer10/GxFenderizer.lv2](https://github.com/brummer10/GxFenderizer.lv2) |
| GxFlanger | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxFuzz | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxFuzzFaceFullerMod | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxFuzzFaceJH-2 | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxFuzzMaster | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxFz1b | 34.0 | GPL-3.0-or-later | [brummer10/GxFz1b.lv2](https://github.com/brummer10/GxFz1b.lv2) |
| GxFz1s | 34.0 | GPL-2.0-or-later | [brummer10/GxFz1s.lv2](https://github.com/brummer10/GxFz1s.lv2) |
| GxGraphicEQ | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxGuvnor | 28.3 | GPL-2.0-or-later | [brummer10/GxGuvnor.lv2](https://github.com/brummer10/GxGuvnor.lv2) |
| GxHeathkit | 34.0 | GPL-2.0-or-later | [brummer10/GxHeathkit.lv2](https://github.com/brummer10/GxHeathkit.lv2) |
| GxHighFrequencyBrightener | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxHogsFoot | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxHornet | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxHotBox | 34.0 | GPL-2.0-or-later | [brummer10/GxHotBox.lv2](https://github.com/brummer10/GxHotBox.lv2) |
| GxHyperion | 28.3 | GPL-2.0-or-later | [brummer10/GxHyperion.lv2](https://github.com/brummer10/GxHyperion.lv2) |
| GxJCM800pre ST | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxJCM800pre | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxKnightFuzz | 34.0 | GPL-2.0-or-later | [brummer10/GxKnightFuzz.lv2](https://github.com/brummer10/GxKnightFuzz.lv2) |
| GxLiquidDrive | 34.0 | GPL-2.0-or-later | [brummer10/GxLiquidDrive.lv2](https://github.com/brummer10/GxLiquidDrive.lv2) |
| GxLuna | 35.0 | GPL-2.0-or-later | [brummer10/GxLuna.lv2](https://github.com/brummer10/GxLuna.lv2) |
| GxMicroAmp | 34.0 | GPL-2.0-or-later | [brummer10/GxMicroAmp.lv2](https://github.com/brummer10/GxMicroAmp.lv2) |
| GxMole | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxMuff | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxMultiBandCompressor | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxMultiBandDelay | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxMultiBandDistortion | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxMultiBandEcho | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxMultiBandReverb | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxOC-2 | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxOsMutantes | 28.3 | GPL-2.0-or-later | [brummer10/GxOsMutantes.lv2](https://github.com/brummer10/GxOsMutantes.lv2) |
| GxOverDriver | 28.3 | GPL-2.0-or-later | [brummer10/GxOverDriver.lv2](https://github.com/brummer10/GxOverDriver.lv2) |
| GxPhaser | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxPlexi | 35.0 | GPL-2.0-or-later | [brummer10/GxPlexi.lv2](https://github.com/brummer10/GxPlexi.lv2) |
| GxPushPull | 28.3 | GPL-2.0-or-later | [brummer10/GxPushPull.lv2](https://github.com/brummer10/GxPushPull.lv2) |
| GxQuack | 34.0 | GPL-2.0-or-later | [brummer10/GxQuack.lv2](https://github.com/brummer10/GxQuack.lv2) |
| GxRangemaster | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxRedeye Vibro Chump | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxReverb-Stereo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| Gxroom\_simulator | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxSaturator | 28.3 | GPL-2.0-or-later | [brummer10/GxSaturator.lv2](https://github.com/brummer10/GxSaturator.lv2) |
| GxScreamingBird | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxSD1 | 34.0 | GPL-2.0-or-later | [brummer10/GxSD1.lv2](https://github.com/brummer10/GxSD1.lv2) |
| GxSD2Lead | 34.0 | GPL-2.0-or-later | [brummer10/GxSD2Lead.lv2](https://github.com/brummer10/GxSD2Lead.lv2) |
| GxShakaTube | 35.0 | GPL-3.0-or-later | [brummer10/GxShakaTube.lv2](https://github.com/brummer10/GxShakaTube.lv2) |
| Gxshimmizita | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxSloopyBlue | 35.0 | GPL-2.0-or-later | [brummer10/GxSloopyBlue.lv2](https://github.com/brummer10/GxSloopyBlue.lv2) |
| GxSlowGear | 34.0 | GPL-2.0-or-later | [brummer10/GxSlowGear.lv2](https://github.com/brummer10/GxSlowGear.lv2) |
| GxSunFace | 34.0 | GPL-2.0-or-later | [brummer10/GxSunFace.lv2](https://github.com/brummer10/GxSunFace.lv2) |
| GxSupersonic | 35.0 | GPL-2.0-or-later | [brummer10/GxSuperSonic.lv2](https://github.com/brummer10/GxSuperSonic.lv2) |
| GxSuppaToneBender | 28.3 | GPL-3.0-or-later | [brummer10/GxSuppaToneBender.lv2](https://github.com/brummer10/GxSuppaToneBender.lv2) |
| GxSustainer | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxSVT | 34.0 | GPL-3.0-or-later | [brummer10/GxSVT.lv2](https://github.com/brummer10/GxSVT.lv2) |
| Gxswitched\_tremolo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxSwitchlessWah | 1.0 | GPL-2.0-or-later | [mod-audio/GxSwitchlessWah.lv2](https://github.com/mod-audio/GxSwitchlessWah.lv2) |
| GxTiltTone | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxTimRay | 35.0 | GPL-2.0-or-later | [brummer10/GxTimRay.lv2](https://github.com/brummer10/GxTimRay.lv2) |
| GxToneMachine | 34.0 | GPL-2.0-or-later | [brummer10/GxToneMachine.lv2](https://github.com/brummer10/GxToneMachine.lv2) |
| GxToneMender | 28.3 | GPL-2.0-or-later | [brummer10/GxToneMender.lv2](https://github.com/brummer10/GxToneMender.lv2) |
| GxTremolo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxTubeDistortion | 35.0 | GPL-3.0-or-later | [brummer10/GxTubeDistortion.lv2](https://github.com/brummer10/GxTubeDistortion.lv2) |
| GxTubeScreamer | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxTubeTremelo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxTubeVibrato | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxUltraCab | 35.0 | GPL-2.0-or-later | [brummer10/GxUltraCab.lv2](https://github.com/brummer10/GxUltraCab.lv2) |
| GxUVox720k | 34.0 | GPL-2.0-or-later | [brummer10/GxUVox720k.lv2](https://github.com/brummer10/GxUVox720k.lv2) |
| GxValveCaster | 38.1 | GPL-3.0-or-later | [brummer10/GxValveCaster.lv2](https://github.com/brummer10/GxValveCaster.lv2) |
| GxVBassPreAmp | 34.0 | GPL-3.0-or-later | [brummer10/GxVBassPreAmp.lv2](https://github.com/brummer10/GxVBassPreAmp.lv2) |
| GxVintageFuzzMaster | 28.4 | GPL-2.0-or-later | [brummer10/GxVintageFuzzMaster.lv2](https://github.com/brummer10/GxVintageFuzzMaster.lv2) |
| GxVMK2 | 34.0 | GPL-3.0-or-later | [brummer10/GxVmk2.lv2](https://github.com/brummer10/GxVmk2.lv2) |
| GxVoodooFuzz | 28.3 | GPL-2.0-or-later | [brummer10/GxVoodoFuzz.lv2](https://github.com/brummer10/GxVoodoFuzz.lv2) |
| GxVoxTonebender | 28.3 | GPL-2.0-or-later | [mod-audio/gx_voxtb.lv2](https://github.com/mod-audio/gx_voxtb.lv2) |
| GxWah | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxWahwah | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxZita\_rev1-Stereo | 28.3 | GPL-2.0-or-later | [mod-audio/guitarix](https://github.com/mod-audio/guitarix) |
| GxZoom | 34.0 | GPL-2.0-or-later | [brummer10/GxZoom.lv2](https://github.com/brummer10/GxZoom.lv2) |
| XDarkTerror | 35.0 | 0BSD AND GPL-3.0-or-later | [brummer10/XDarkTerror.lv2](https://github.com/brummer10/XDarkTerror.lv2) |
| XTinyTerror | 35.0 | 0BSD AND GPL-2.0-or-later | [brummer10/XTinyTerror.lv2](https://github.com/brummer10/XTinyTerror.lv2) |

### GuitarML

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| TS-M1N3 | 2.1 | GPL-3.0 | [GuitarML/TS-M1N3](https://github.com/GuitarML/TS-M1N3) |

### Hanspeter Portner

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Notes | 2.0 | Artistic-2.0 | [git.ventosus.ch/notes.lv2](https://git.ventosus.ch/notes.lv2) |

Notes: The address works with `git clone`, not in a browser.

### Igor Brkic

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| VocProc | — | GPL-2.0-or-later | [Stazed/vocproc](https://github.com/Stazed/vocproc) |

VocProc: The plugin's original site was hyperglitch.com. This repository is another copy of its source.

### Jacube

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| WOW | 0.0 | None found | — |

### Jan Janssen (MOD Devices)

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Compressor Advanced | 1.1 | ISC ([notice](./licenses/notices/mod-system-plugins.txt)) | [mod-audio/mod-system-plugins](https://github.com/mod-audio/mod-system-plugins) |
| Compressor | 1.1 | ISC ([notice](./licenses/notices/mod-system-plugins.txt)) | [mod-audio/mod-system-plugins](https://github.com/mod-audio/mod-system-plugins) |
| Noise Gate Advanced | 1.1 | ISC ([notice](./licenses/notices/mod-system-plugins.txt)) | [mod-audio/mod-system-plugins](https://github.com/mod-audio/mod-system-plugins) |
| Noise Gate | 1.1 | ISC ([notice](./licenses/notices/mod-system-plugins.txt)) | [mod-audio/mod-system-plugins](https://github.com/mod-audio/mod-system-plugins) |

### Jan Janssen (VeJa Plugins)

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Compressor | 1.1 | ISC ([notice](./licenses/notices/veja-compressor.txt)) | [VeJa-Plugins/Compressor](https://github.com/VeJa-Plugins/Compressor) |

### Janos Buttgereit

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Schrammel OJD | 8.9 | GPL-3.0-or-later | [JanosGit/Schrammel_OJD](https://github.com/JanosGit/Schrammel_OJD) |

### Jatin Chowdhury

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| ChowCentaur | 2.4 | BSD-3-Clause ([notice](./licenses/notices/chow-centaur.txt)) | [jatinchowdhury18/KlonCentaur](https://github.com/jatinchowdhury18/KlonCentaur) |

### Jean Pierre Cimalando

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Rézonateur stereo | 0.0 | BSL-1.0 ([notice](./licenses/notices/rezonateur.txt)) | [jpcima/rezonateur](https://github.com/jpcima/rezonateur) |
| Rézonateur | 0.0 | BSL-1.0 ([notice](./licenses/notices/rezonateur.txt)) | [jpcima/rezonateur](https://github.com/jpcima/rezonateur) |
| String machine chorus | 0.0 | GPL-2.0-or-later | [jpcima/string-machine](https://github.com/jpcima/string-machine) |
| String machine stereo chorus | 0.0 | GPL-2.0-or-later | [jpcima/string-machine](https://github.com/jpcima/string-machine) |
| String machine | 0.0 | GPL-2.0-or-later | [jpcima/string-machine](https://github.com/jpcima/string-machine) |

### Jesse Chappell; MOD port

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| SooperLooper 2x2 | 0.9 | GPL-2.0-or-later | [mod-audio/sooperlooper-lv2-plugin](https://github.com/mod-audio/sooperlooper-lv2-plugin) |
| SooperLooper | 0.9 | GPL-2.0-or-later | [mod-audio/sooperlooper-lv2-plugin](https://github.com/mod-audio/sooperlooper-lv2-plugin) |

### Jim Auge'

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| DeArmondo610 | 1.2 | ISC ¹ | [Mondomod/dearmondo610](https://github.com/Mondomod/dearmondo610) |
| Dimension IV | 1.0 | ISC ¹ | [Mondomod/dimensioniv](https://github.com/Mondomod/dimensioniv) |
| Echomatica | 2.1 | ISC ¹ | [Mondomod/Echomatica](https://github.com/Mondomod/Echomatica) |

### Lkjb

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Luftikus | — | MIT ([notice](./licenses/notices/lkjb-plugins.txt)) | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| ReFine | 2.1 | MIT ([notice](./licenses/notices/lkjb-plugins.txt)) | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |

Luftikus, ReFine: The MIT license is stated in [lkjbdsp/lkjb-plugins](https://github.com/lkjbdsp/lkjb-plugins).

### LSP Plugins

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| LSP IR Mono | 0.2 | LGPL-3.0 | [lsp-plugins/lsp-plugins](https://github.com/lsp-plugins/lsp-plugins) |
| LSP IR Stereo | 0.2 | LGPL-3.0 | [lsp-plugins/lsp-plugins](https://github.com/lsp-plugins/lsp-plugins) |

### Luciano Dato

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Noise repellent | — | LGPL-3.0 ¹ | [lucianodato/noise-repellent](https://github.com/lucianodato/noise-repellent) |

Noise repellent: The shipped version declares LGPL-3.0. The current repository is GPL-3.0-or-later.

### Martin Eastwood, falkTX

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| MVerb | 2.0 | GPL-3.0-or-later | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |

### Matthias Nagorni and AlsaModularSynth contributors; LV2 port by Aurelien Leblond

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| AMS Envelope | 1.0 | GPL-2.0 | [mod-audio/mod-ams-lv2](https://github.com/mod-audio/mod-ams-lv2) |
| AMS LFO2 - Freq | 1.0 | GPL-2.0 | [mod-audio/mod-ams-lv2](https://github.com/mod-audio/mod-ams-lv2) |
| AMS VCA Exp | 1.0 | GPL-2.0 | [mod-audio/mod-ams-lv2](https://github.com/mod-audio/mod-ams-lv2) |
| AMS VCA Lin | 1.0 | GPL-2.0 | [mod-audio/mod-ams-lv2](https://github.com/mod-audio/mod-ams-lv2) |
| AMS VCF | 1.0 | GPL-2.0 | [mod-audio/mod-ams-lv2](https://github.com/mod-audio/mod-ams-lv2) |
| AMS VCO3 | 1.0 | GPL-2.0 | [mod-audio/mod-ams-lv2](https://github.com/mod-audio/mod-ams-lv2) |

### Mayank Sanganeria, Pjotr Lasschuit

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Granulator | 1.0 | GPL-2.0 | [pjotrompet/freaked](https://github.com/pjotrompet/freaked) |

### Micah John

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Amp Profiler | — | GPL-3.0-or-later | [micahvdm/profiler](https://github.com/micahvdm/profiler) |

### Michael Willis, Rob van den Berg

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Dragonfly Early Reflections | 4.6 | GPL-3.0-or-later | [falkTX/dragonfly-reverb](https://github.com/falkTX/dragonfly-reverb) |
| Dragonfly Hall Reverb | 4.6 | GPL-3.0-or-later | [falkTX/dragonfly-reverb](https://github.com/falkTX/dragonfly-reverb) |
| Dragonfly Plate Reverb | 4.6 | GPL-3.0-or-later | [falkTX/dragonfly-reverb](https://github.com/falkTX/dragonfly-reverb) |
| Dragonfly Room Reverb | 4.6 | GPL-3.0-or-later | [falkTX/dragonfly-reverb](https://github.com/falkTX/dragonfly-reverb) |

### Mike Oliphant

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Neural Amp Modeler | 2.0 | GPL-3.0 | [mod-audio/neural-amp-modeler-lv2](https://github.com/mod-audio/neural-amp-modeler-lv2) |

### Mike Rawes, David Robillard

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Sawtooth | 0.0 | GPL-3.0-or-later | [gitlab.com/drobilla/blop.lv2](https://gitlab.com/drobilla/blop.lv2) |
| Square | 0.0 | GPL-3.0-or-later | [gitlab.com/drobilla/blop.lv2](https://gitlab.com/drobilla/blop.lv2) |
| Triangle | 0.0 | GPL-3.0-or-later | [gitlab.com/drobilla/blop.lv2](https://gitlab.com/drobilla/blop.lv2) |

### Milk Brewster, falkTX

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| MIDI Channel A/B | — | GPL-2.0-or-later ¹ | [falkTX/Carla](https://github.com/falkTX/Carla) |

### MOD

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| 2Voices | 0.4 | GPL-1.0-or-later ¹ | [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter) |
| Arpeggiator | 1.2 | GPL-2.0-or-later | [mod-audio/mod-arpeggiator-lv2](https://github.com/mod-audio/mod-arpeggiator-lv2) |
| Attenuverter Booster | 3.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| Audio to CV | 3.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| AudioToCV Pitch | 2.0 | GPL-3.0-or-later | [DISTRHO/PitchTrackingSeries](https://github.com/DISTRHO/PitchTrackingSeries) |
| BandPassFilter | 0.0 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| Cabinet Loader | 2.0 | ISC ([notice](./licenses/notices/mod-convolution-loader.txt)) | [mod-audio/mod-convolution-loader](https://github.com/mod-audio/mod-convolution-loader) |
| Capo | 0.4 | GPL-1.0-or-later ¹ | [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter) |
| Control to CV | 3.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| Convolution Loader | 2.0 | ISC ([notice](./licenses/notices/mod-convolution-loader.txt)) | [mod-audio/mod-convolution-loader](https://github.com/mod-audio/mod-convolution-loader) |
| CrossOver 2 | 1.0 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| CrossOver 3 | 1.0 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| CV ABS | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Clock | 3.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Gate | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV meter | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Parameter Modulation | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Range Divider | 3.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Round | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Switchbox 1-2 | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Switchbox 1-3 | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Switchbox 2-1 | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| CV Switchbox 3-1 | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| Drop | 0.2 | GPL-1.0-or-later ¹ | [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter) |
| DS1 | 0.0 | GPL-3.0 | [mod-audio/mod-distortion](https://github.com/mod-audio/mod-distortion) |
| Gain 2x2 | 1.0 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| Gain | 1.0 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| Harmonizer | — | GPL-1.0-or-later ¹ | [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter) |
| Harmonizer2 | — | GPL-1.0-or-later ¹ | [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter) |
| HarmonizerCS | — | GPL-1.0-or-later ¹ | [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter) |
| HighPassFilter | 0.0 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| IR loader cabsim | 1.0 | GPL-1.0-or-later ¹ | [mod-audio/mod-cabsim-IR-loader](https://github.com/mod-audio/mod-cabsim-IR-loader) |
| Logic Operators | 2.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| LowPassFilter | 0.0 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| MIDI SwitchBox 1-2 2C | 2.0 | GPL-2.0-or-later | [mod-audio/mod-midi-utilities](https://github.com/mod-audio/mod-midi-utilities) |
| MIDI SwitchBox 1-2 | 2.0 | GPL-2.0-or-later | [mod-audio/mod-midi-utilities](https://github.com/mod-audio/mod-midi-utilities) |
| MIDI SwitchBox 1-3 | 2.0 | GPL-2.0-or-later | [mod-audio/mod-midi-utilities](https://github.com/mod-audio/mod-midi-utilities) |
| MIDI SwitchBox 2-1 2C | 2.0 | GPL-2.0-or-later | [mod-audio/mod-midi-utilities](https://github.com/mod-audio/mod-midi-utilities) |
| MIDI SwitchBox 2-1 | 2.0 | GPL-2.0-or-later | [mod-audio/mod-midi-utilities](https://github.com/mod-audio/mod-midi-utilities) |
| MIDI SwitchBox 3-1 | 2.0 | GPL-2.0-or-later | [mod-audio/mod-midi-utilities](https://github.com/mod-audio/mod-midi-utilities) |
| MIDI to CV mono | 3.1 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| MIDI to CV Poly | 1.1 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| Mixer Stereo | 2.0 | GPL-3.0 ¹ | [mod-audio/mod-audio-mixer-lv2](https://github.com/mod-audio/mod-audio-mixer-lv2) |
| Mixer | 2.0 | GPL-3.0 ¹ | [mod-audio/mod-audio-mixer-lv2](https://github.com/mod-audio/mod-audio-mixer-lv2) |
| Open Big Muff | 0.0 | GPL-3.0 | [mod-audio/mod-distortion](https://github.com/mod-audio/mod-distortion) |
| Peak To CC | 0.0 | GPL-2.0-or-later | [mod-audio/mod-midi-utilities](https://github.com/mod-audio/mod-midi-utilities) |
| Random Generator | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| Slew Rate Limiter | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-cv-plugins](https://github.com/mod-audio/mod-cv-plugins) |
| Super Capo | — | GPL-1.0-or-later ¹ | [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter) |
| Super Whammy | — | GPL-1.0-or-later ¹ | [mod-audio/mod-pitchshifter](https://github.com/mod-audio/mod-pitchshifter) |
| Switchbox 1-2 ST | 1.1 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| Switchbox 1-2 | 1.1 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| Switchbox 2-1 ST | 1.1 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| Switchbox 2-1 | 1.1 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| SwitchTrigger4 | 1.1 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| ToggleSwitch | 1.1 | GPL-2.0 | [mod-audio/mod-utilities](https://github.com/mod-audio/mod-utilities) |
| Volume 2x2 | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-volume-lv2](https://github.com/mod-audio/mod-volume-lv2) |
| Volume | 1.0 | GPL-2.0-or-later ¹ | [mod-audio/mod-volume-lv2](https://github.com/mod-audio/mod-volume-lv2) |

IR loader cabsim: The author states only "GPL", with no version. Section 9 of the GPL then allows any published version.

2Voices, Capo, Drop, Harmonizer, Harmonizer2, HarmonizerCS, Super Capo, Super Whammy: The author states only "GPL", with no version. Section 9 of the GPL then allows any published version.

### ndc Plugs

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Amplitude Imposer | 0.1 | MIT ([notice](./licenses/notices/ndc-plugs.txt)) | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| Cycle Shifter | 0.1 | MIT ([notice](./licenses/notices/ndc-plugs.txt)) | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |
| Soul Force | 0.1 | MIT ([notice](./licenses/notices/ndc-plugs.txt)) | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |

### Nedko Arnaudov

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Vocoder | — | GPL-2.0-only | [sources.debian.org/src/lv2vocoder](https://sources.debian.org/src/lv2vocoder) |

### Nick Bailey

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Triceratops | — | GPL-3.0 | [thunderox/triceratops](https://github.com/thunderox/triceratops) |

### Nick Dowell

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| amsynth | 1.5 | GPL-2.0-or-later | [amsynth/amsynth](https://github.com/amsynth/amsynth) |

### OpenAV

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Bitta | 2.0 | GPL-2.0-or-later | [openAVproductions/openAV-ArtyFX](https://github.com/openAVproductions/openAV-ArtyFX) |
| Filta | 2.0 | GPL-2.0-or-later | [openAVproductions/openAV-ArtyFX](https://github.com/openAVproductions/openAV-ArtyFX) |
| Kuiza | 2.0 | GPL-2.0-or-later | [openAVproductions/openAV-ArtyFX](https://github.com/openAVproductions/openAV-ArtyFX) |
| Roomy | 2.0 | GPL-2.0-or-later | [openAVproductions/openAV-ArtyFX](https://github.com/openAVproductions/openAV-ArtyFX) |
| Sorcer | 2.0 | GPL-3.0-or-later | [openAVproductions/openAV-Sorcer](https://github.com/openAVproductions/openAV-Sorcer) |

### Patrick Kunz (TAL)

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Tal-Dub-3 | — | GPL-2.0-only | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| Tal-Filter | — | GPL-2.0-only | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| Tal-Filter-2 | — | GPL-2.0-only | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| Tal-Reverb | — | GPL-2.0-only | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| TAL-Reverb-II | — | GPL-2.0-only | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| Tal-Reverb-III | — | GPL-2.0-only | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |
| Tal-Vocoder-II | — | GPL-2.0-only | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |

### Patrick Kunz (TAL); MOD port

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Noise Maker - ME | 1.1 | GPL-2.0-only | [mod-audio/mod-tal-noisemaker](https://github.com/mod-audio/mod-tal-noisemaker) |

### Paul Ferrand

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| batteur | 1.0 | BSD-2-Clause ([notice](./licenses/notices/batteur.txt)) | [paulfd/batteur](https://github.com/paulfd/batteur) |

### Paul Kellett (Maxim Digital Audio), David Robillard

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| MDA Ambience | 0.3 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Bandisto | 0.5 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA BeatBox | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Combo | 0.4 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA De-ess | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Degrade | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Delay | 0.4 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Detune | 0.4 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Dither | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA DubDelay | 0.7 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA DX10 | 0.3 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Dynamics | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA ePiano | 0.4 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Image | 0.3 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA JX10 | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Leslie | 0.3 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Limiter | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Loudness | 0.1 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA MultiBand | 0.3 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Overdrive | 0.4 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Piano | 0.1 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA RePsycho! | 0.1 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA RezFilter | 0.1 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA RingMod | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA RoundPan | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Shepard | 0.4 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Splitter | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Stereo | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA SubSynth | 0.3 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA TalkBox | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA TestTone | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA ThruZero | 0.3 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Transient | 0.1 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA VocInput | 0.2 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |
| MDA Vocoder | 0.4 | GPL-3.0-or-later | [mod-audio/mda-lv2](https://github.com/mod-audio/mda-lv2) |

### Pilal

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Dirty Talk | 4.0 | ISC ([notice](./licenses/notices/dirty-talk.txt)) | [pilali/Dirty-Talk](https://github.com/pilali/Dirty-Talk) |

### Pjotr Lasschuit

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Freakclip | 1.2 | GPL-2.0 | [pjotrompet/freaked](https://github.com/pjotrompet/freaked) |
| Freaktail | 1.0 | GPL-2.0 | [pjotrompet/freaked](https://github.com/pjotrompet/freaked) |
| Prefreak | 0.1 | GPL-2.0 | [pjotrompet/freaked](https://github.com/pjotrompet/freaked) |

### Plainweave Software

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| JuceOPL | 2.0 | GPL-2.0-or-later | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |

### Rakarrack Team; LV2 port by Spencer Jackson

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Fuzz | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr AlienWah | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Analog Phaser | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Arpie | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Cabinet | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Coil Crafter | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr CompBand | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Compressor | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Derelict | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr DistBand | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Distortion | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Dual Flange | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Echo | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Echotron | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Echoverse | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr EQ | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Exciter | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Expander | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Flanger/Chorus | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Harmonizer (no midi) | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Infinity | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Musical Delay | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr MuTroMojo | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr OpticalTrem | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Parametric EQ | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Reverb | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Shelf Boost | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Shuffle | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr StereoHarmonizer (no midi) | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr StompBox | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Sustainer | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Synthfilter | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Valve | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr VaryBand | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Vibe | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr Vocoder | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |
| rkr WahWah | 0.0 | GPL-2.0-only | [ssj71/rkrlv2](https://github.com/ssj71/rkrlv2) |

### remaincalm.org

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| avocado | 2.0 | LGPL-3.0 | [remaincalm/dpfports](https://github.com/remaincalm/dpfports) |
| floaty | 2.0 | LGPL-3.0 | [remaincalm/dpfports](https://github.com/remaincalm/dpfports) |
| mud | 2.0 | LGPL-3.0 | [remaincalm/dpfports](https://github.com/remaincalm/dpfports) |
| paranoia | 2.0 | LGPL-3.0 | [remaincalm/dpfports](https://github.com/remaincalm/dpfports) |

### Resonant DSP

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Swanky Amp | 2.4 | GPL-3.0-or-later | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |

### Robin Gareus

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Instrument Tuner | 0.0 | GPL-2.0-or-later | [x42/tuna.lv2](https://github.com/x42/tuna.lv2) |
| Level Meter | 0.0 | GPL-2.0-or-later | [x42/modmeter.lv2](https://github.com/x42/modmeter.lv2) |
| MIDI CC Map | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI CC to Note | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Channel Filter | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Channel Map | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Channel Unisono | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Chord | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Chromatic Transpose | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Clock Generator | 0.0 | GPL-2.0-or-later | [x42/mclk.lv2](https://github.com/x42/mclk.lv2) |
| MIDI Delayline | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Duplicate Blocker | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Enforce Scale | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Event Filter | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Generator | 512.0 | GPL-2.0-or-later | [x42/midigen.lv2](https://github.com/x42/midigen.lv2) |
| MIDI Key-Range Filter | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Keysplit | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Monophonic Legato | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI N-Tap Delay | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Note to CC | 1033.32 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Note Toggle | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Note Transpose | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Note/Channel Map | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Quantization | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Remove Active Sensing | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Scale CC Value | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Simple Channel Filter | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Sostenuto | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Step Sequencer16x8 | 777.5 | GPL-2.0-or-later | [x42/stepseq.lv2](https://github.com/x42/stepseq.lv2) |
| MIDI Step Sequencer32x8 | 777.5 | GPL-2.0-or-later | [x42/stepseq.lv2](https://github.com/x42/stepseq.lv2) |
| MIDI Step Sequencer8x16 | 777.5 | GPL-2.0-or-later | [x42/stepseq.lv2](https://github.com/x42/stepseq.lv2) |
| MIDI Step Sequencer8x4 | 777.5 | GPL-2.0-or-later | [x42/stepseq.lv2](https://github.com/x42/stepseq.lv2) |
| MIDI Step Sequencer8x8 | 777.5 | GPL-2.0-or-later | [x42/stepseq.lv2](https://github.com/x42/stepseq.lv2) |
| MIDI Strum | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Timecode (MTC) Generator | 0.0 | GPL-2.0-or-later | [x42/mtc.lv2](https://github.com/x42/mtc.lv2) |
| MIDI Velocity Adjust | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Velocity Randomization | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| MIDI Velocity-Range Filter | 1033.31 | GPL-2.0-or-later | [x42/midifilter.lv2](https://github.com/x42/midifilter.lv2) |
| No Delay Line | 514.0 | GPL-2.0-or-later | [x42/nodelay.lv2](https://github.com/x42/nodelay.lv2) |
| setBfree DSP Tonewheel Organ | 2058.0 | GPL-2.0-or-later | [pantherb/setBfree](https://github.com/pantherb/setBfree) |
| setBfree Organ Overdrive | 2058.0 | GPL-2.0-or-later | [pantherb/setBfree](https://github.com/pantherb/setBfree) |
| setBfree Organ Reverb | 2058.0 | GPL-2.0-or-later | [pantherb/setBfree](https://github.com/pantherb/setBfree) |
| setBfree Whirl Speaker (Old version) | 2058.0 | GPL-2.0-or-later | [pantherb/setBfree](https://github.com/pantherb/setBfree) |
| setBfree Whirl Speaker - Extended Version | 2058.0 | GPL-2.0-or-later | [pantherb/setBfree](https://github.com/pantherb/setBfree) |
| setBfree Whirl Speaker | 2058.0 | GPL-2.0-or-later | [pantherb/setBfree](https://github.com/pantherb/setBfree) |
| Spectrum Analyzer | 517.21 | GPL-2.0-or-later | [x42/modspectre.lv2](https://github.com/x42/modspectre.lv2) |
| Stereo Balance Control | 1538.0 | GPL-2.0-or-later | [x42/balance.lv2](https://github.com/x42/balance.lv2) |
| Stereo X-Fade | 516.0 | GPL-2.0-or-later | [x42/xfade.lv2](https://github.com/x42/xfade.lv2) |
| TinyGain Mono | 770.0 | GPL-2.0-or-later | [x42/tinyamp.lv2](https://github.com/x42/tinyamp.lv2) |
| TinyGain Stereo | 770.0 | GPL-2.0-or-later | [x42/tinyamp.lv2](https://github.com/x42/tinyamp.lv2) |
| x42 - IR Convolver Mono | 1.1 | GPL-3.0-or-later | [x42/zconvo.lv2](https://github.com/x42/zconvo.lv2) |
| x42 - IR Convolver Stereo | 1.1 | GPL-3.0-or-later | [x42/zconvo.lv2](https://github.com/x42/zconvo.lv2) |
| x42-Autotune (microtonal) | 2049.11 | GPL-3.0-or-later | [x42/fat1.lv2](https://github.com/x42/fat1.lv2) |
| x42-Autotune (scales) | 2049.11 | GPL-3.0-or-later | [x42/fat1.lv2](https://github.com/x42/fat1.lv2) |
| x42-Autotune | 2049.11 | GPL-3.0-or-later | [x42/fat1.lv2](https://github.com/x42/fat1.lv2) |
| x42-eq - Parametric Equalizer Mono | 1.1 | GPL-2.0-or-later | [x42/fil4.lv2](https://github.com/x42/fil4.lv2) |
| x42-eq - Parametric Equalizer Stereo | 1.1 | GPL-2.0-or-later | [x42/fil4.lv2](https://github.com/x42/fil4.lv2) |

### Ryan Powell

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Hex Chain Amp | 2.51 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Cabinet | 1.45 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Compressor | 2.30 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Delay | 1.29 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Drive | 1.38 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Fuzz | 1.32 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Input Trim | 2.30 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Modulation | 1.34 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Nail | 1.25 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Noise Gate | 1.27 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Octave | 1.26 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Reverb | 1.32 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Chain Wah | 1.25 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |
| Hex Forge | 1.175 | GPL-3.0 | [rpowell5064/guitar-amp-mod](https://github.com/rpowell5064/guitar-amp-mod) |

### Sean Bolton, falkTX

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Nekobi | 2.1 | GPL-2.0-or-later | [DISTRHO/DPF-Plugins](https://github.com/DISTRHO/DPF-Plugins) |

### sensorium

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| TheCloud | 0.1 | GPL-3.0 | [sensorium/sensorium-plugins](https://github.com/sensorium/sensorium-plugins) |

### SHIRO

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Harmless | 2.0 | GPL-3.0 | [ninodewit/SHIRO-Plugins](https://github.com/ninodewit/SHIRO-Plugins) |
| Larynx | 2.0 | GPL-3.0 | [ninodewit/SHIRO-Plugins](https://github.com/ninodewit/SHIRO-Plugins) |
| Modulay | 2.0 | GPL-3.0 | [ninodewit/SHIRO-Plugins](https://github.com/ninodewit/SHIRO-Plugins) |
| Pitchotto | 2.0 | GPL-3.0 | [ninodewit/SHIRO-Plugins](https://github.com/ninodewit/SHIRO-Plugins) |
| Shiroverb | 2.0 | GPL-3.0 | [ninodewit/SHIRO-Plugins](https://github.com/ninodewit/SHIRO-Plugins) |

### Spencer Jackson

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| the infamous bent delay | 0.1 | GPL-2.0-or-later | [ssj71/infamousPlugins](https://github.com/ssj71/infamousPlugins) |
| the infamous ewham | 0.1 | GPL-2.0-or-later | [ssj71/infamousPlugins](https://github.com/ssj71/infamousPlugins) |
| the infamous Hip2B | 0.1 | GPL-2.0-or-later | [ssj71/infamousPlugins](https://github.com/ssj71/infamousPlugins) |
| the infamous mindi | 0.1 | GPL-2.0-or-later | [ssj71/infamousPlugins](https://github.com/ssj71/infamousPlugins) |
| the infamous power cut | 0.1 | GPL-2.0-or-later | [ssj71/infamousPlugins](https://github.com/ssj71/infamousPlugins) |
| the infamous stuck stacker | 0.1 | GPL-2.0-or-later | [ssj71/infamousPlugins](https://github.com/ssj71/infamousPlugins) |
| the infamous stuck | 0.1 | GPL-2.0-or-later | [ssj71/infamousPlugins](https://github.com/ssj71/infamousPlugins) |

### Stefan

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Boreas | 1.0 | ISC ¹ | [stefdoerr/boreas](https://github.com/stefdoerr/boreas) |

### Steve Harris

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| AM pitchshifter | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Analogue Oscillator | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Bode frequency shifter | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Comb delay line, cubic spline interpolation | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Comb delay line, linear interpolation | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Comb delay line, noninterpolating | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Crossover distortion | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Decimator | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Delayorama | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Gate | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Glame Bandpass Analog Filter | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Glame Bandpass Filter | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| GLAME Butterworth Highpass | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| GLAME Butterworth Lowpass | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Glame Butterworth X-over Filter | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| GVerb | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Karaoke | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Multivoice Chorus | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Reverse Delay | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Ringmod with LFO | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Ringmod with two inputs | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| SC1 | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| State Variable Filter | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Tape Delay Simulation | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |
| Valve saturation | — | GPL-3.0 | [swh/lv2](https://github.com/swh/lv2) |

### stevie67

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Loopor | — | MIT ([notice](./licenses/notices/loopor.txt)) | [stevie67/loopor](https://github.com/stevie67/loopor) |

### Tim Goetze; MOD port

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| C\* AmpVTS - Tube amp + Tone stack | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* AutoFilter | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* CabinetIII - Idealised loudspeaker cabinet emulation | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* CabinetIV - Idealised loudspeaker cabinet emulation | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* CEO - Chief Executive Oscillator | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* ChorusI - Mono chorus/flanger | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Click - Metronome | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Compress - Mono compressor | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* CompressX2 - Stereo compressor | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Eq10 - 10-band equalizer | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Eq10X2 - 10-band equalizer | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Fractal - Audio stream from deterministic chaos | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Narrower - Stereo image width reduction | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Noisegate - Attenuate noise resident in silence | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* PhaserII - Mono phaser modulated by a Lorenz fractal | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Plate - Versatile plate reverb | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* PlateX2 - Stereo in/out Versatile plate reverb | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Saturate | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Scape - Stereo delay + Filters | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Sin - Sine wave generator | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Spice | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* SpiceX2 | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* ToneStack - Tone stack emulation | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* White - White noise generator | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |
| C\* Wider - Stereo image Synthesis | 9.24 | GPL-3.0-or-later | [mod-audio/caps-lv2](https://github.com/mod-audio/caps-lv2) |

### Tom Szilagyi; MOD port

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| TAP AutoPanner | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Chorus/Flanger | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP DeEsser | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Equalizer | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Equalizer/BW | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Fractal Doubler | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Mono Dynamics | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Pink/Fractal Noise | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Pitch Shifter | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Reflector | 7.3 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Reverberator | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Rotary Speaker | 7.3 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Scaling Limiter | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Sigmoid Booster | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Stereo Dynamics | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Stereo Echo | 7.3 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Tremolo | 7.3 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Tubewarmth | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |
| TAP Vibrato | 7.2 | GPL-2.0-or-later | [mod-audio/tap-lv2](https://github.com/mod-audio/tap-lv2) |

### tumbetoene

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Wolpertinger | 33.0 | GPL-2.0-or-later | [DISTRHO/DISTRHO-Ports](https://github.com/DISTRHO/DISTRHO-Ports) |

### vallsv

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| MIDI display | 1.0 | GPL-3.0-or-later ¹ | [vallsv/midi-display.lv2](https://github.com/vallsv/midi-display.lv2) |
| setBfree MIDI controller | 1.0 | GPL-2.0-or-later ¹ | [vallsv/setbfree-controller.lv2](https://github.com/vallsv/setbfree-controller.lv2) |

### Vitling

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| Crypt | 0.3 | GPL-3.0-or-later | [mod-audio/crypt](https://github.com/mod-audio/crypt) |

### ZynAddSubFX Team

| Plugin | Version | License | Source |
|--------|---------|---------|--------|
| ZynAddSubFX | 7.6 | GPL-2.0-or-later | [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx) |
| ZynAlienWah | 7.0 | GPL-2.0-or-later | [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx) |
| ZynChorus | 7.0 | GPL-2.0-or-later | [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx) |
| ZynDistortion | 7.0 | GPL-2.0-or-later | [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx) |
| ZynDynamicFilter | 7.0 | GPL-2.0-or-later | [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx) |
| ZynEcho | 7.0 | GPL-2.0-or-later | [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx) |
| ZynPhaser | 7.0 | GPL-2.0-or-later | [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx) |
| ZynReverb | 7.0 | GPL-2.0-or-later | [zynaddsubfx/zynaddsubfx](https://github.com/zynaddsubfx/zynaddsubfx) |

### Plugin interface artwork

The `modgui` artwork in these bundles is from MOD (MOD Devices GmbH) and has its own license.

- **All rights reserved**: `TAL-NoiseMaker-ME.lv2`, `mod-ams.lv2`.
- **CC-BY-NC-ND-4.0**: `AudioToCVPitch.lv2`, `distrho-a-fluidsynth.lv2`, `gx_bajatubedriver.lv2`, `gx_shimmizita.lv2`, `gx_studiopre.lv2`, `gx_supersonic.lv2`, `gx_timray.lv2`, `logic-operators.lv2`, `midi-switchbox_1-2.lv2`, `midi-switchbox_1-2_2C.lv2`, `midi-switchbox_1-3.lv2`, `midi-switchbox_2-1.lv2`, `midi-switchbox_2-1_2C.lv2`, `midi-switchbox_3-1.lv2`, `mod-arpeggiator.lv2`, `mod-audio-to-cv.lv2`, `mod-cv-abs.lv2`, `mod-cv-attenuverter.lv2`, `mod-cv-clock.lv2`, `mod-cv-control.lv2`, `mod-cv-gate.lv2`, `mod-cv-meter.lv2`, `mod-cv-parameter-modulation.lv2`, `mod-cv-random.lv2`, `mod-cv-range.lv2`, `mod-cv-round.lv2`, `mod-cv-slew.lv2`, `mod-cv-switch1.lv2`, `mod-cv-switch2.lv2`, `mod-cv-switch3.lv2`, `mod-cv-switch4.lv2`, `mod-midi-to-cv-mono.lv2`, `mod-midi-to-cv-poly.lv2`, `switchbox_1-2_st.lv2`, `switchbox_2-1.lv2`, `switchbox_2-1_st.lv2`.
