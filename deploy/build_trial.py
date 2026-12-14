"""Build a local, versioned trial archive from an explicit runtime allowlist."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'YHer-Chemistry-Pilot-04'
MATERIALS = ('00-使用说明.txt',)
FILES = '''LICENSE NOTICE Start-Mac.command Start-Windows.bat deploy/start_trial.py
requirements-demo.txt apps/demo_api.py apps/demo_schemas.py apps/security.py
apps/web/index.html apps/web/benzene.png apps/web/study_text.js apps/web/app.js apps/web/rir_renderer.js apps/web/app.css
core/data/__init__.py core/data/item_bank_v4.py core/tutor/__init__.py core/tutor/profile_model.py
core/learning/assets/curriculum_runtime_v1.json data/knowledge_graph_150_enriched.jsonl
data/item_bank/chemistry_v3_6695.jsonl data/item_bank/v4/chemistry_v4_1_3329.jsonl
data/item_bank/v4/usability_r5_v1.jsonl data/item_bank/v4/service_exclusions.jsonl'''.split()


def build_trial(materials: Path, destination: Path) -> str:
    paths = {name: ROOT/name for name in FILES}
    for pat in ('engine/*.py', 'core/learning/*.py', 'adapters/store/*.py', 'apps/web/vendor/katex/**/*'):
        for p in ROOT.glob(pat):
            if p.is_file() and (p.suffix in {'.py','.woff','.woff2','.ttf','.js','.css'} or p.name == 'LICENSE'):
                paths[p.relative_to(ROOT).as_posix()] = p
    paths.update({name: materials/name for name in MATERIALS})
    if not all(p.is_file() and not p.is_symlink() for p in paths.values()):
        raise ValueError('Missing or invalid trial source: ' + str([n for n,p in paths.items() if not p.is_file() or p.is_symlink()]))
    hashes = []
    with ZipFile(destination, 'x') as archive:
        def write(name, data):
            entry = ZipInfo(f'{VERSION}/{name}', date_time=(2026,12,15,0,0,0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith('.command') else 0o100644) << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=6)
        for name, p in sorted(paths.items()):
            data = p.read_bytes()
            if name.endswith('curriculum_runtime_v1.json'):
                def portable(value):
                    if isinstance(value, str) and value.startswith(('/Users/', '/tmp/')):
                        return value.rsplit('/', 1)[-1]
                    if isinstance(value, dict):
                        return {k: portable(v) for k, v in value.items()}
                    if isinstance(value, list):
                        return [portable(v) for v in value]
                    return value
                data = json.dumps(portable(json.loads(data)), ensure_ascii=False).encode()
            if name.endswith('.bat'):
                data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
            hashes.append(f'{hashlib.sha256(data).hexdigest()}  {name}\n')
            write(name, data)
        write('SHA256SUMS.txt', ''.join(hashes).encode())
    return hashlib.sha256(destination.read_bytes()).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('materials', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    print(build_trial(args.materials, args.destination), args.destination)
