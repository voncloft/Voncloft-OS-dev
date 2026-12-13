# HVR2255 radio support

Tested board: Hauppauge WinTV-HVR2255, subsystem 0070:f111, model 151061.
Tested running kernel: 6.19.0. The patch deliberately limits radio registration
to this board. Other cards retain their normal TV interface.

The radio uses the existing NXP7164-2010-03-10.1.fw from core/tuner-firmware.
It does not require a new firmware blob. The driver exposes the onboard Si4702
at /dev/radioX; audio uses the existing first /dev/videoX MPEG capture node.
These are device files, not TCP/UDP ports. No network service is installed.

The Si4702 register protocol and firmware unit 0x29 / audio input 8 routing were
checked against the official hcw89 Windows driver and the physical card.
Radio is exclusively owned while open. Existing DVB recording blocks FM;
FM ownership blocks new DVB feeds. The app releases FM and capture on Stop.
The encoder's analog IF configuration is returned to digital mode on release.
The TV Si2157 and LGDT3306A driver sources and firmware are unchanged.

Build needs the prepared source and Module.symvers for the target kernel at
/lib/modules/KERNEL/build. RADIO_KERNEL_VERSION may select a non-running kernel;
otherwise uname -r is used. The package places a matching module in updates/
and keeps the original kernel/drivers/media/pci/saa7164/saa7164.ko intact.
Install/upgrade only run depmod; they never interrupt a TV session. Reboot once
to pick up an installed module. Thereafter no unload/reload is needed to switch.
The stock PCI alias handles boot loading; no SysV daemon or boot script is needed.

core/linux-desktop depends on this package and calls apply-radio-support on its
build source before compiling. This builds support into every subsequent desktop
kernel. The helper dry-runs the entire patch, tolerates an already-applied patch,
and fails closed on incompatible source. The server kernel is not modified.
Rebuild this package if you change to an older/unpatched kernel ABI.

To undo the current-kernel override: remove only
/lib/modules/KERNEL/updates/voncloft-radio/saa7164.ko, run depmod -a KERNEL, and
reboot. The original module remains available. To undo future kernel integration,
remove the radio-support dependency and apply-radio-support line from the desktop
kernel recipe, then rebuild that kernel. Keep tuner-firmware for television.

Verification must distinguish tune/readback and noise capture from reception of
a broadcast: a connected FM antenna and actual station audio are needed for the
latter. Signal strength of zero is not evidence of hearing 98.9 The Bear.
