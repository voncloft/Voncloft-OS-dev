#!/usr/bin/env python3
"""Deploy the KRdp home profile as its owner, never into root's home."""
import argparse
import configparser
import datetime
import os
from pathlib import Path
import pwd
import runpy
import shutil
import signal
import socket
import subprocess
import tempfile
import time

ALIAS_START = '# >>> KRdp home setup >>>'
ALIAS_END = '# <<< KRdp home setup <<<'
ALIAS_BLOCK = '''# >>> KRdp home setup >>>
alias krdp-start='"$HOME/.local/bin/krdp-control" start'
alias krdp-stop='"$HOME/.local/bin/krdp-control" stop'
# <<< KRdp home setup <<<
'''


class HomeSetup:
    def __init__(self, home):
        self.home = home
        self.backup = home / '.local/state/krdp' / ('package-backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))

    def put(self, destination, content, mode=0o700):
        if destination.exists():
            if destination.read_bytes() == content:
                destination.chmod(mode)
                return
            backup = self.backup / destination.relative_to(self.home)
            backup.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            shutil.copy2(destination, backup)
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.' + destination.name + '-', delete=False) as stream:
            temp = Path(stream.name)
            try:
                stream.write(content)
                stream.flush()
                os.fchmod(stream.fileno(), mode)
                os.replace(temp, destination)
            finally:
                temp.unlink(missing_ok=True)

    def aliases(self):
        bashrc = self.home / '.bashrc'
        text = bashrc.read_text() if bashrc.exists() else ''
        if ALIAS_START in text:
            start = text.index(ALIAS_START)
            end = text.index(ALIAS_END, start) + len(ALIAS_END)
            text = text[:start] + ALIAS_BLOCK.rstrip('\n') + text[end:]
        else:
            text = text.rstrip('\n') + '\n\n' + ALIAS_BLOCK
        mode = bashrc.stat().st_mode & 0o777 if bashrc.exists() else 0o644
        self.put(bashrc, text.encode(), mode)

    def configure(self):
        config = self.home / '.config/krdpserverrc'
        text = config.read_text() if config.exists() else ''
        parsed = configparser.ConfigParser(interpolation=None, strict=False)
        parsed.optionxform = str
        parsed.read_string(text)
        general = dict(parsed['General']) if parsed.has_section('General') else {}
        data = self.home / '.local/share/krdpserver'
        defaults = {'ListenPort': '3390', 'Certificate': str(data / 'server.crt'),
                    'CertificateKey': str(data / 'server.key'), 'AutogenerateCertificates': 'false',
                    'Users': '', 'SystemUserEnabled': 'true', 'Autostart': 'true',
                    'ExclusiveMode': 'false', 'Quality': '75', 'AdaptiveQuality': 'true'}
        values = defaults | general
        cert, key = Path(values['Certificate']), Path(values['CertificateKey'])
        if not cert.is_file() or not key.is_file():
            # New machines get a fresh identity; never ship a user's private key.
            for path in (cert, key):
                if not path.is_relative_to(self.home):
                    raise RuntimeError('Missing certificate outside the home directory: ' + str(path))
            data.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tempfile.TemporaryDirectory(dir=data, prefix='.certificate-') as temporary:
                temporary = Path(temporary)
                # Minimal LFS installations may not have /etc/ssl/openssl.cnf.
                (temporary / 'openssl.cnf').write_text('[req]\ndistinguished_name=dn\n[dn]\n')
                args = ['openssl', 'req', '-config', str(temporary / 'openssl.cnf'),
                        '-x509', '-sha256', '-days', '3650',
                        '-subj', '/CN=' + socket.gethostname(), '-out', str(temporary / 'server.crt')]
                if key.is_file():
                    args += ['-key', str(key)]
                else:
                    args += ['-newkey', 'rsa:3072', '-nodes', '-keyout', str(temporary / 'server.key')]
                subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                if (temporary / 'server.key').exists():
                    self.put(key, (temporary / 'server.key').read_bytes(), 0o600)
                self.put(cert, (temporary / 'server.crt').read_bytes(), 0o600)
        missing = {name: value for name, value in defaults.items() if name not in general}
        if missing:
            lines = text.splitlines(keepends=True)
            try:
                start = next(i for i, line in enumerate(lines) if line.strip() == '[General]') + 1
                end = next((i for i in range(start, len(lines)) if lines[i].lstrip().startswith('[')), len(lines))
            except StopIteration:
                if text and not text.endswith('\n'):
                    lines.append('\n')
                lines.append('[General]\n')
                end = len(lines)
            if end and not lines[end - 1].endswith('\n'):
                lines[end - 1] += '\n'
            lines[end:end] = [name + '=' + value + '\n' for name, value in missing.items()]
            self.put(config, ''.join(lines).encode(), 0o600)

    def install(self, payload):
        # Validate all payload files before changing the user's setup.
        copies = [('kcm_krdpserver.so', '.local/lib/krdp-vonos/plugins/plasma/kcms/systemsettings/kcm_krdpserver.so'),
                  ('systemsettings', '.local/bin/systemsettings'),
                  ('krdp-session', '.local/bin/krdp-session'),
                  ('krdp-control', '.local/bin/krdp-control'),
                  ('desktop-audio-restore', '.local/bin/desktop-audio-restore'),
                  ('krdp-audio-capture', '.local/lib/krdp-vonos/krdp-audio-capture'),
                  ('krdpserver', '.local/lib/krdp-vonos/krdpserver'),
                  ('libKRdp.so.6', '.local/lib/krdp-vonos/libKRdp.so.6')]
        content = [(self.home / dest, (payload / source).read_bytes()) for source, dest in copies]
        self.configure()
        for destination, data in content:
            self.put(destination, data)
        self.aliases()
        for filename, title, program, arguments in (
                ('krdp-server.desktop', 'KRdp Remote Desktop', 'krdp-session', ''),
                ('desktop-audio-restore.desktop', 'Desktop Audio Recovery', 'desktop-audio-restore', ' --ensure-running')):
            executable = str(self.home / '.local/bin' / program)
            escaped = executable.replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$').replace('%', '%%')
            desktop = ('[Desktop Entry]\nType=Application\nName=' + title + '\n'
                       'Exec="' + escaped + '"' + arguments + '\n'
                       'Terminal=false\nOnlyShowIn=KDE;\nX-KDE-autostart-phase=2\n')
            if program == 'krdp-session':
                desktop += 'X-KDE-Wayland-Interfaces=zkde_screencast_unstable_v1\n'
            self.put(self.home / '.config/autostart' / filename, desktop.encode(), 0o644)
        return self.backup if self.backup.exists() else None


def select_account(requested):
    if os.getuid() != 0:
        account = pwd.getpwuid(os.getuid())
        if requested and requested != account.pw_name:
            raise RuntimeError('Cannot set up another user without root')
        return account
    username = requested or os.environ.get('KRDP_SETUP_USER') or os.environ.get('SUDO_USER')
    if not username or username == 'root':
        username = 'von'
    account = pwd.getpwnam(username)
    if account.pw_uid == 0:
        raise RuntimeError('KRdp must be installed in a desktop user home, not root')
    return account


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restart', action='store_true')
    parser.add_argument('--user')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    payload = Path(__file__).resolve().parent
    account = select_account(args.user)
    controls = runpy.run_path(str(payload / 'krdp-control'))
    session = controls['session_environment'](account.pw_uid)
    if args.dry_run:
        print(f'KRdp home: {account.pw_dir}; user: {account.pw_name}; KDE Wayland active: {bool(session)}')
        return
    if os.getuid() == 0:
        os.initgroups(account.pw_name, account.pw_gid)
        os.setgid(account.pw_gid)
        os.setuid(account.pw_uid)
        # This is a privilege change to the actual home owner, not root's shell.
        os.environ.clear()
        os.environ.update(HOME=account.pw_dir, USER=account.pw_name,
                          LOGNAME=account.pw_name, PATH='/usr/bin:/bin:/usr/sbin:/sbin', LANG='C.UTF-8')
    os.environ.update(session)
    os.umask(0o077)
    home = Path(account.pw_dir)
    setup = HomeSetup(home)
    backup = setup.install(payload)
    print('Installed KRdp custom profile in ' + str(home), flush=True)
    if backup:
        print('Previous files backed up in ' + str(backup), flush=True)
    if args.restart and session:
        control = home / '.local/bin/krdp-control'
        subprocess.run([str(control), 'stop'], check=True)
        # Replace a running old watcher only after local routing is restored.
        pid_file = Path(session['XDG_RUNTIME_DIR']) / 'desktop-audio-restore.lock'
        try:
            pid = int(pid_file.read_text())
            proc = Path('/proc') / str(pid)
            command = (proc / 'cmdline').read_bytes().split(b'\0')
            if proc.stat().st_uid == os.getuid() and os.fsencode(home / '.local/bin/desktop-audio-restore') in command:
                os.kill(pid, signal.SIGTERM)
                for _ in range(30):
                    if not proc.exists() or (proc / 'stat').read_text().rsplit(')', 1)[1].split()[0] == 'Z':
                        break
                    time.sleep(0.1)
        except (OSError, ValueError):
            pass
        subprocess.run([str(control), 'start'], check=True)
    elif args.restart:
        print('No KDE Wayland session is open; the home autostart entries will start KRdp at login.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, KeyError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        raise SystemExit('KRdp home setup failed: ' + str(error))
