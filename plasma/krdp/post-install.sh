#!/bin/sh
set -eu
exec /usr/bin/python3 -I /usr/share/krdp/home-setup/install-home.py --restart
