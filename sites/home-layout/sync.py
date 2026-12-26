"""Copy only the dependency-free browser runtime into a site's asset directory."""
import argparse
from pathlib import Path
import shutil

SOURCE = Path(__file__).resolve().parent / 'design-system'


def sync(destination, check=False):
    destination = Path(destination)
    if not check:
        destination.mkdir(parents=True, exist_ok=True)
    stale = []
    for source in sorted(SOURCE.iterdir()):
        if source.suffix not in ('.css', '.mjs', '.js'):
            continue
        target = destination / source.name
        if target.is_file() and target.read_bytes() == source.read_bytes():
            continue
        if check:
            stale.append(source.name)
        else:
            shutil.copyfile(source, target)
    if stale:
        raise SystemExit('Missing or outdated layout assets: ' + ', '.join(stale))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--check', action='store_true', help='Report stale copies without writing')
    args = parser.parse_args()
    sync(args.destination, args.check)
