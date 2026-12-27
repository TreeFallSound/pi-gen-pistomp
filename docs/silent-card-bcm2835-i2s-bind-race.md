# The silent card: a bind race in bcm2835-i2s

**Symptom:** on some boots, most likely the first, the splash stops and there is no sound. A power cycle fixes it.

**Status:** diagnosed on a Pi 3A+ with an IQaudio CODEC, kernel 6.18.36. `pistomp-pcm-check` repairs it at boot. The kernel is not fixed: `raspberrypi/linux` `rpi-6.18.y` still had the old order on 2026-12-27. Issue #158 tracks shipping a fixed driver.

## Recognising it

`/proc/asound/cards` and `aplay -l` list the card, and the kernel logs nothing, but every open fails:

```
$ aplay -D hw:0,0 /dev/zero
aplay: main:850: audio open error: Invalid argument
```

`lsmod` shows a reference count of 1 for `snd_soc_bcm2835_i2s`; a working card has 2.

## Cause

A sound card needs a CPU DAI, a codec and a platform (the DMA engine). `snd_soc_add_pcm_runtime()` waits for a missing CPU DAI or codec, but not for a missing platform: it binds the card without one.

`bcm2835_i2s_probe()` registers the CPU DAI first and the DMA platform a few lines later, on the same device tree node. `iqaudio-codec.c` finds its platform by that node. If it binds between the two, it takes the CPU DAI as its platform, and the card has no DMA.

At boot, the codec finishing its probe can trigger that bind on another CPU. PREEMPT_RT widens the window. It failed on one of ten recorded boots, the only first boot in that set, and later on one of 14 ordinary boots in a row.

To reproduce it every time, rebind the i2s device on a Pi 3:

```bash
echo 3f203000.i2s | sudo tee /sys/bus/platform/drivers/bcm2835-i2s/unbind
echo 3f203000.i2s | sudo tee /sys/bus/platform/drivers/bcm2835-i2s/bind
```

## The repair we ship

`pistomp-pcm-check` opens the card before JACK does. On `EINVAL` it unbinds and rebinds the machine driver, up to three times, then restores the mixer. By then both parts are registered, so one rebind is enough. It tries the card every 50 ms after a rebind, so a repair takes about 0.6 s on a Pi 3A+. It leaves USB cards alone.

It must run before `pistomp-audio-irq`, because a rebind recreates the DMA interrupt threads and drops their priority from 90 to 50.

## The upstream fix

Swap the two calls, so the platform exists before the CPU DAI appears:

```c
ret = devm_snd_dmaengine_pcm_register(&pdev->dev, NULL, 0);           /* first */
...
ret = devm_snd_soc_register_component(&pdev->dev,
                &bcm2835_i2s_component, &bcm2835_i2s_dai, 1);         /* second */
```

There is precedent: `9c3ad33b5a41` (`fsl_sai`) and `d18ca8635db2` (`davinci-mcasp`) fixed the same race the same way. The order dates from the driver's first commit, `c6aeb7de226d`. Send the patch to the ASoC maintainers as `ASoC: bcm2835-i2s: register platform component before registering cpu dai`, and to `raspberrypi/linux` as well.

Not measured: a Pi 4, and the HiFiBerry and AudioInjector cards. The repair covers them if they have the fault.
