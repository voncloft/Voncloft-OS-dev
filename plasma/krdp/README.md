# KRdp home setup

Scratch installs the standard KRdp package and keeps an inactive home-profile
payload under `/usr/share/krdp/home-setup`. Both `post-install.sh` and
`post-upgrade.sh` deploy that payload into the desktop user's home, then start or
restart KRdp in the existing KDE Wayland session. No custom system-wide launcher,
autostart entry, audio watcher or PAM policy is installed.

The target is `KRDP_SETUP_USER` when provided, otherwise the user who invoked
sudo, otherwise `von`. Root is rejected. Setup drops root privileges before
writing any home files. For another user, run:

```sh
sudo env KRDP_SETUP_USER=username scratch install krdp
```

When no KDE Wayland session is open, setup still installs the home files and
aliases. The server starts at the next KDE login. This shares an existing
desktop; it does not create a login session or use systemd.

## Installed in the user's home

- `~/.local/bin/krdp-session`: launcher for port 3390, SharedAccess, Linux/PAM login.
- `~/.local/bin/krdp-control`: start, stop, restart and status commands.
- `~/.local/bin/desktop-audio-restore`: independent audio recovery watcher.
- `~/.local/lib/krdp-vonos/`: matched custom server, library and audio capture helper.
- `~/.config/krdpserverrc`: initial defaults, with existing settings preserved.
- `~/.config/autostart/krdp-server.desktop` and `desktop-audio-restore.desktop`.
- `~/.local/share/krdpserver/server.crt` and `server.key`: generated on the target
  machine if needed. Existing certificates and keys are retained; none are in
  the repository or package.
- A managed `krdp-start` / `krdp-stop` alias block in `~/.bashrc`.

Open a new terminal or run `source ~/.bashrc`, then use `krdp-start` or
`krdp-stop`. Stopping KRdp also waits for local audio restoration. The watcher
survives a forced kill of the RDP process group and restores the previous local
output, playback streams and mute settings after the final audio owner exits.

Changed home files are backed up under
`~/.local/state/krdp/package-backup-TIMESTAMP/`. Settings, unrelated `.bashrc`
content and existing TLS identity are preserved on upgrade. Logs are
`~/.local/state/krdp/server.log` and `audio-restore.log`.

## Included custom source

`krdp-vonos.patch` is built against KRdp 6.8.4 with zero patch fuzz. It includes
the working input/output mapping, changed-region video updates, two-screen
viewport over `DP-3,HDMI-A-1,DP-1` (Ctrl+Alt+scroll switches the view), and
RemoteFX Progressive through `KRDP_DISABLE_H264=1`. Stereo PCM prefers 44.1 kHz;
playback recovery targets 200 ms, triggers after more than 300 ms for two
seconds, and spaces corrections by at least ten seconds.

The standard system binary/library are built before the patch is applied.
The custom binary and library are rebuilt together and run only from the home
profile, so no old private-library hash override is needed. When updating the
upstream version, rebase and check the source patch instead of bypassing a
failed patch. Keep `options="!checksum"` in the Scratch recipe.
