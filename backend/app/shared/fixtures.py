import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / 'mocks'

def fixture(name):
    return json.loads((ROOT / f'mock_{name}.json').read_text(encoding='utf-8'))
