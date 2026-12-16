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

radio-support installs only the FM driver patch, the apply-radio-support helper,
and this documentation. It depends on patch. Building the package does not need
an installed kernel, prepared kernel source, kernel headers, or Module.symvers.
It does not select a kernel using uname, compile or install a module, apply the
patch, run depmod, or load/unload drivers. There are no install/upgrade hooks.

core/linux-desktop depends on this package and tuner-firmware. It calls
apply-radio-support on its build source after make mrproper and before compiling.
The helper dry-runs the entire patch, tolerates an already-applied patch, and
fails closed on incompatible source. With CONFIG_VIDEO_SAA7164=m, the normal
kernel build compiles the patched saa7164.ko and modules_install packages it.
The server kernel is not modified.

For a fresh system, install radio-support first, then build and install
linux-desktop. No existing target kernel is required to build radio-support.
On an existing system, installing this package alone does not enable FM in an
unpatched kernel; build and boot the patched desktop kernel. The stock PCI alias
handles driver loading at boot; no SysV daemon or boot script is needed.

Release 1 also supplied an override under
/lib/modules/KERNEL/updates/voncloft-radio/saa7164.ko. Release 2 supplies no module.
For a manual migration, only remove a leftover override after confirming the
matching kernel's normal saa7164.ko includes the FM patch, then run depmod -a
KERNEL and reboot. Do not remove the sole FM-enabled module from an unpatched
kernel. To undo future kernel integration, remove the radio-support dependency
and apply-radio-support line from the desktop kernel recipe, then rebuild that
kernel. Keep tuner-firmware for television.

Verification must distinguish tune/readback and noise capture from reception of
a broadcast: a connected FM antenna and actual station audio are needed for the
latter. Signal strength of zero is not evidence of hearing 98.9 The Bear.

Changelog:
- 1.0.0-2: Package only the patch, helper, and documentation. Remove standalone
  module compilation, kernel ABI requirements, and install/upgrade hooks.
