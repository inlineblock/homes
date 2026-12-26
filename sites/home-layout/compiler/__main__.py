"""Compile a home folder or repository slug to a static floor-plan explorer."""
import argparse
from pathlib import Path
import sys
from xml.etree.ElementTree import ParseError

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import HOMES, compile_home


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('home', type=Path, help='Folder or slug from homes/')
    parser.add_argument('--out', required=True, type=Path, help='Dedicated output directory')
    parser.add_argument('--hotspots', type=Path, help='Optional normalized room map by level ID')
    args = parser.parse_args()
    home = args.home if args.home.is_dir() else HOMES / args.home
    try:
        sheets = compile_home(home, args.out, args.hotspots)
    except (OSError, ValueError, KeyError, ParseError, TypeError) as error:
        parser.error(str(error))
    for sheet in sheets:
        dimensions = sum(bool(h.get('dimensions')) for h in sheet['hotspots'])
        print(f'{sheet["title"]}: {len(sheet["hotspots"])} targets, {dimensions} dimensioned')
    print(args.out.resolve() / 'index.html')


if __name__ == '__main__':
    main()
