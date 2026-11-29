"""Assemble the editable slide sources and embed their media in one offline HTML."""
from __future__ import annotations
import argparse
import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'
TOKEN = re.compile(r'\{\{(include|asset):([\w./+-]+)\}\}')
MIME = {'png':'image/png','webp':'image/webp','svg':'image/svg+xml','webm':'video/webm','ttf':'font/ttf','woff2':'font/woff2'}

def render(path: Path, stack: tuple[Path, ...] = ()) -> str:
    if path in stack:
        raise ValueError(f'Cyclic include: {path.name}')
    def resolve(match: re.Match[str]) -> str:
        kind, name = match.groups()
        target = (SRC / name).resolve()
        if SRC not in target.parents:
            raise ValueError('Reference outside src')
        if kind == 'include':
            return render(target, (*stack, path))
        mime = MIME[target.suffix[1:]]
        return 'data:' + mime + ';base64,' + base64.b64encode(target.read_bytes()).decode('ascii')
    return TOKEN.sub(resolve, path.read_text(encoding='utf-8'))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'index.html')
    parser.add_argument('--check', action='store_true', help='Check the existing output without writing it')
    args = parser.parse_args()
    content = render(SRC / 'deck.html').encode('utf-8')
    if args.check:
        if args.output.read_bytes() != content:
            raise SystemExit('Output differs from sources')
        print('OK: reproducible build')
    else:
        args.output.write_bytes(content)
        print(args.output.name)
