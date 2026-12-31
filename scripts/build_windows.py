"""Build the Windows one-file EXE, then test the actual executable."""
import argparse
import hashlib
import json
import os
import platform
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {'standard': ((3,12), 'MicroScribeCalibrationLab-Win10-x64'),
            'legacy': ((3,8), 'MicroScribeCalibrationLab-Legacy-x64')}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', choices=PROFILES, required=True)
    args = parser.parse_args()
    version, name = PROFILES[args.profile]
    if sys.platform != 'win32' or sys.version_info[:2] != version or struct.calcsize('P') != 8:
        parser.error('Use 64-bit Windows Python %s.%s for this profile' % version)
    os.chdir(str(ROOT))
    dist = ROOT / 'dist' / args.profile
    work = ROOT / 'build' / args.profile
    dist.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    exe = dist / (name + '.exe')
    report = dist / 'self-test.json'
    checksum = dist / 'SHA256SUMS.txt'
    for stale in (exe, report, checksum):
        if stale.exists():
            stale.unlink()
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], check=True)
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile',
           '--windowed', '--noupx', '--name', name, '--distpath', str(dist),
           '--workpath', str(work), '--specpath', str(work),
           '--hidden-import', 'serial.tools.list_ports_windows',
           '--add-data', str(ROOT/'assets') + ';assets', str(ROOT/'app.py')]
    subprocess.run(cmd, check=True)
    if not exe.is_file():
        raise RuntimeError('Expected EXE missing')
    # No Python is launched here: test the frozen executable itself.
    subprocess.run([str(exe), '--self-test', str(report)], check=True, timeout=180)
    result = json.loads(report.read_text(encoding='utf-8'))
    if result.get('passed') is not True or result.get('frozen') is not True:
        raise RuntimeError('Packaged self-test did not pass: ' + str(result))
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    checksum.write_text(digest + '  ' + exe.name + '\n', encoding='ascii')
    print('Built and smoke-tested:', exe)
    print('Build host:', platform.platform())
    print('SHA256:', digest)

if __name__ == '__main__':
    main()
