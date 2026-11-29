"""Build single-file CloudFormation IaC with current Lambda code inlined."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'src' / 'index.py'
BASE = ROOT / 'cloudformation.yaml.in'
OUTPUT = ROOT / 'cloudformation.yaml'


def render():
    code = SOURCE.read_text(encoding='utf-8').rstrip('\n')
    indented = '\n'.join('          ' + line if line else '' for line in code.split('\n'))
    template = BASE.read_text(encoding='utf-8')
    if template.count('__INLINE_PYTHON__') != 1:
        raise RuntimeError('Expected exactly one inline-code placeholder')
    return template.replace('__INLINE_PYTHON__', indented) + '\n'


if __name__ == '__main__':
    OUTPUT.write_text(render(), encoding='utf-8')
    print(f'Built {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)')
