#!/bin/sh
set -e
for radio_module in /lib/modules/*/updates/voncloft-radio/saa7164.ko; do
    [ -f "$radio_module" ] || continue
    radio_kernel=${radio_module#/lib/modules/}
    depmod -a "${radio_kernel%%/*}"
done
# PCI alias autoloads the driver at boot. Never unload an active TV device here.
