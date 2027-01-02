"""Run with python3 test_xr_update.py /path/to/original/fanx2.bin.

All writes are to temporary files. No instrument, CF card or installer is used.
"""
from hashlib import sha256
from pathlib import Path
from struct import iter_unpack
from tempfile import TemporaryDirectory
import subprocess
import sys
import shutil

HERE = Path(__file__).resolve().parent
SOURCE = 'a7c684c8de7431155779356be9907b925992d133c798512e2f50b01d063402ef'
OUTPUT = '60253975e8a2337bd24d7e4a6e564876d3e599339593c31105dfd7483c648cf7'
PROGRAM = 'bcff328b46fa13c93b46191feef536bb42350bb9f603f720988c38bedb43a546'
SUCCESS = (r'Update built successfully. Copy to ROLAND\LINE\fanx.bin on your CF card '
           'and power on your Fantom-XR with the card inserted to update.')


def check(condition, reason):
    if not condition:
        raise AssertionError(reason)


def check_messages(result, args):
    wrote_update = result.returncode == 0 and not any(
        flag in args for flag in ('--dry-run', '--verify', '--make-patch', '--prg-only'))
    text = result.stdout + result.stderr
    check(text.count('Update built successfully.') == int(wrote_update), 'unexpected success count')
    if wrote_update:
        check(result.stdout.splitlines()[-1:] == [SUCCESS], 'missing or incorrect final instructions')
    else:
        check(r'ROLAND\LINE\fanx.bin' not in text, 'unexpected CF instructions')


def inspect(data, stock):
    start = 0x6D9CFD
    check(len(data) == len(stock) == 11705607, 'archive size')
    check(data[:3] == b'KAR' and data[-10:-2] == b'ENDOFKAR', 'archive markers')
    check(data[3:start] == stock[3:start], 'other entries or headers changed')
    check(int.from_bytes(data[44:48], 'big') == len(data) - 48, 'declared size')
    check(sum(data[:-2]) % 65536 == int.from_bytes(data[-2:], 'big'), 'archive sum')
    program = data[start:-10]
    check(len(program) == 0x450000 and program[:68] == stock[start:start+68], 'program header')
    check(program[-16:-2] == stock[-26:-12], 'program trailer')
    words = iter_unpack('>H', memoryview(program)[:-2])
    check(sum(v for v, in words) % 65536 == int.from_bytes(program[-2:], 'big'), 'program sum')
    return sha256(program).hexdigest()


def baseline_script(folder):
    script = folder / 'build_xr_update.py'
    shutil.copyfile(HERE / script.name, script)
    return script


def exercise(folder, stock):
    script = baseline_script(folder)
    source = folder / 'fanx2.bin'
    source.write_bytes(stock)
    out, alt = folder / 'fanx.bin', folder / 'test-only.bin'

    def run(*args, reject=False, optimize=False):
        cmd = [sys.executable, '-B'] + (['-O'] if optimize else [])
        cmd += [str(script), source.name, str(HERE / 'v300.patch'), *args]
        r = subprocess.run(cmd, cwd=folder, capture_output=True, text=True)
        check((r.returncode != 0) == reject, (cmd, r.returncode, r.stdout[-700:], r.stderr[-700:]))
        check('Traceback' not in r.stderr, r.stderr[-700:])
        check_messages(r, args)

    run('--dry-run')
    check(not out.exists(), 'dry run created output')
    run()
    expected = out.read_bytes()
    check(inspect(expected, stock) == PROGRAM, 'packed M102 program')
    check(sha256(expected).hexdigest() == OUTPUT, 'default output digest')
    run('--verify', out.name)
    run(reject=True)
    run('-o', 'missing/fanx.bin', reject=True)
    check(out.read_bytes() == expected, 'overwrote an existing output')
    print('PASS exact M102 program and archive, both sums, dry run, verification and overwrite refusal.')

    check(source.read_bytes() == stock and out.read_bytes() == expected, 'input or output altered')
    wrong = bytearray(stock)
    i = next(i for i in range(0x4000, 0x5000) if wrong[i] != wrong[i+1])
    wrong[i], wrong[i+1] = wrong[i+1], wrong[i]
    source.write_bytes(wrong)  # Same outer sum, different SHA-256.
    run('-o', alt.name, reject=True)
    run('-o', alt.name, reject=True, optimize=True)
    check(not alt.exists() and source.read_bytes() == wrong, 'wrong input accepted or modified')
    print('PASS source digest check with and without -O.')


def auto(folder, stock):
    folder.mkdir()
    script = baseline_script(folder)
    source = folder / 'fanx2.bin'
    source.write_bytes(stock)
    output = folder / 'fanx.bin'

    def invoke(*args, cwd=folder, response='', reject=False):
        r = subprocess.run([sys.executable, '-B', str(script), *args],
                           cwd=cwd, input=response, capture_output=True, text=True, timeout=180)
        check((r.returncode != 0) == reject and 'Traceback' not in r.stderr,
              (args, r.returncode, r.stdout[-700:], r.stderr[-700:]))
        check_messages(r, args)
        return r.stdout + r.stderr

    elsewhere = folder / 'empty'
    elsewhere.mkdir()
    invoke(reject=True)
    (folder / '._AppleDouble.patch').write_bytes(b'ignored')
    good = folder / 'v300.patch'
    shutil.copyfile(HERE / good.name, good)
    invoke()
    check(sha256(output.read_bytes()).hexdigest() == OUTPUT, 'auto mode')
    target = folder / 'FANX.PRG'
    output.unlink()
    invoke('--prg-only')
    check(not output.exists(), 'PRG-only mode also wrote the installer')
    check(sha256(target.read_bytes()).hexdigest() == PROGRAM, 'wrong program output')
    invoke('--prg-only', reject=True)
    invoke('--prg-only', '--verify', target.name)
    invoke('--prg-only', '--make-patch', target.name, '-o', 'bad.patch', reject=True)
    invoke()
    check(target.read_bytes() == output.read_bytes()[0x6D9CFD:-10], 'PRG differs from installer')
    print('PASS standalone PRG, verification, overwrite refusal and archive comparison.')
    authored = folder / 'test.patch'
    invoke(source.name, '--make-patch', target.name, '-o', authored.name)
    check(authored.is_file(), 'patch creation')
    invoke(source.name, authored.name, '--verify', output.name)
    authored.unlink()
    output.unlink()
    bad = folder / '00 broken.PATCH'
    damaged = bytearray(good.read_bytes())
    damaged[180] ^= 1
    bad.write_bytes(damaged)
    invoke(response='q\n', reject=True)
    invoke(response='', reject=True)
    invoke(response='1\n', reject=True)
    check(not output.exists(), 'cancel or corrupt patch created output')
    text = invoke('--auto', response='x\n0\n99\n2\n', cwd=elsewhere)
    check('00 broken.PATCH' in text and 'v300.patch' in text, 'patch list')
    check(sha256(output.read_bytes()).hexdigest() == OUTPUT, 'wrong patch selection')
    check(not (elsewhere / output.name).exists(), 'wrong auto output folder')
    check(source.read_bytes() == stock, 'source changed')
    print('PASS single and multiple patches, script folder fallback, cancel, EOF, retry and damaged patch.')

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    original = Path(sys.argv[1]).read_bytes()
    check(sha256(original).hexdigest() == SOURCE, 'Expected the stock Fantom-XR 2.02 update')
    with TemporaryDirectory(prefix='xr-patcher-check-') as tmp:
        exercise(Path(tmp), original)
        auto(Path(tmp) / "auto test", original)
    print('PASS CF instructions only after successfully writing an update.')
