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

## Live quality controls for the two-screen view

In System Settings, open Remote Desktop. Set Quality from 50 to 100 and click
Apply. This build reads the saved video settings every half second. With
automatic adjustment off, 100 keeps the original image detail. Lower values
reduce fine detail in moving areas. Stationary areas return to full detail.
The view stays at the native size of the two displays. Ctrl+Alt+scroll and
Ctrl+Alt+Left/Right still switch pairs.

With automatic adjustment on, the slider sets the ceiling. KRdp checks how
many TCP bytes are waiting to be sent, lowers moving detail under sustained
pressure, and raises it gradually as the queue clears. The floor is 50.

This slider only controls video. The private server starts krdp-audio-capture
when the client requests remote audio. In Windows Remote Desktop Connection,
use Show Options > Local Resources > Remote audio > Settings > Play on this
computer. The private build prefers 44.1 kHz stereo. View current negotiation
and playback queue reports with `tail -f ~/.local/state/krdp/server.log`.
Use the existing krdp-start and krdp-stop commands on this SysV host.

## Remote audio

Open System Settings > Remote Desktop. Under Remote audio, check Send desktop
sound to the remote computer and click Apply. The checkbox defaults to on.
The status below it shows whether the remote monitor is active or muted.
A client must request audio for the channel to open. Turning off the checkbox
mutes the remote monitor and stops recording in the updated capture helper.
The routing lease keeps home speakers muted until the last user disconnects.

The System Settings launcher in ~/.local/bin prepends the private KRdp plugin
directory to QT_PLUGIN_PATH for System Settings only. Keep ~/.local/bin first
in PATH. Fully close System Settings before reopening it after an upgrade.

## Remote monitor layout

In System Settings > Remote Desktop, choose RDP monitor view, click Apply
and reconnect. The default shows DP-3 and HDMI-A-1 side by side at 3840 × 1080
on this desktop. Choose the other pair to start on HDMI-A-1 and DP-1, a
single display at 1920 × 1080, or all three at 5760 × 1080. Each client gets
one continuous image. Use Ctrl+Alt+scroll or Ctrl+Alt+Left/Right to slide
the one- or two-monitor view. Only the initial view changes. This setting
is not an access restriction. The physical displays keep their configuration.

The choices use detected output names. If an output disappears the view
falls back to available screens. The launcher keeps DP-3, HDMI-A-1, DP-1
in that order. Video quality and the audio checkbox apply immediately.

## Audio bitrate and playback buffer

Choose the preferred 16-bit PCM bitrate and the playback buffer target,
click Apply and reconnect. The default is 44.1 kHz stereo (1411.2 kbps)
with a 200 ms queue target. For a slower connection, try 22.05 kHz stereo
(705.6 kbps) or 16 kHz mono (256 kbps). The client must accept the format.
If it declines, KRdp tries 44.1 kHz stereo, then 48 kHz stereo. The audio
status line reports the negotiated PCM bitrate, excluding RDP overhead.

The 150–500 ms setting controls the target used to drain excess queued
audio. A higher value tolerates more delay before correction. It cannot
guarantee a specific end-to-end delay. Recovery starts after two seconds
above the target plus 100 ms, with at least ten seconds between corrections.

## RDP Server tray icon

The normal icon means the server is idle. The icon turns green when the
first authenticated RDP client connects. It stays green until the last
client disconnects, even when audio is off or the video stream is paused.
Hover over it to check the connection status. Plasma can hide the idle icon.
