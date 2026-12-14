#!/usr/bin/env python3
"""Build a local v4.1 mirror without touching the official bank or an old export."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from core.data.item_bank_v4 import V4_MANIFEST, V4_USABILITY_R5

KG = REPO / 'data/knowledge_graph_150_enriched.jsonl'
CARD = REPO / 'docs/hf_dataset_card.md'
BLOCKS = ('stem_blocks', 'analysis_blocks', 'answer_blocks_effective')
SAMPLE_SEED_TAG = 'yher-public-v1'


def read_rows(path):
    with path.open(encoding='utf8') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_rows(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('x', encoding='utf8', newline='\n') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')


def pick_sample(rows):
    serve = [r for r in rows if r['r5_serve']]
    def parity(row):
        key = f"{SAMPLE_SEED_TAG}|{row['item_id']}".encode()
        return hashlib.sha256(key).digest()[0] % 2
    return sorted(serve, key=parity)[:55]


def write_parquet(folder, config, rows):
    import pyarrow as pa
    import pyarrow.parquet as pq
    # The first record omits optional fields. Infer across ALL rows, column-wise.
    columns = {}
    for name in sorted(set().union(*(r.keys() for r in rows))):
        values = [r.get(name) for r in rows]
        if name in BLOCKS:
            values = [json.dumps(x, ensure_ascii=False) if x is not None else None for x in values]
        columns[name] = values
    out = folder / config / 'train-00000-of-00001.parquet'
    out.parent.mkdir()
    pq.write_table(pa.table(columns), out, compression='zstd')
    table = pq.read_table(out)
    if table.num_rows != len(rows) or set(table.column_names) != set(columns):
        raise ValueError(f'{config}: incomplete export')
    for name in ('item_id', 'node_id', 'r5_serve', *BLOCKS):
        if name in columns and columns[name] != table.column(name).to_pylist():
            raise ValueError(f'{config}: {name} differs after conversion')


def build_export(folder, *, sample_only=False):
    folder = Path(folder).resolve()
    if folder.is_relative_to(REPO/'data') or (folder.exists() and any(folder.iterdir())):
        raise ValueError('Choose a new, empty output folder outside data/.')
    items = read_rows(V4_MANIFEST)
    kg = read_rows(KG)
    ledger = read_rows(V4_USABILITY_R5)
    r5 = {row['item_id']: row for row in ledger}
    ids = {r['item_id'] for r in items}
    if len(r5) != len(ledger) or len(ids) != len(items) or not r5.keys() <= ids:
        raise ValueError('Duplicate identifiers or orphaned ledger rows')
    for item in items:
        status = r5.get(item['item_id'], {})
        item['r5_serve'] = status.get('r5_serve') is True
        item['r5_reason'] = status.get('r5_block_reason') or ''
    counts = dict(items_v4=len(items), knowledge_graph=len(kg), ledger=len(ledger),
                  r5=sum(r['r5_serve'] for r in items))
    if tuple(counts.values()) != (3329, 135, 2526, 1202):
        raise ValueError(f'Review updated counts before release: {counts}')
    write_rows(folder/'data/samples/sample_55.jsonl', pick_sample(items))
    if sample_only:
        return
    write_rows(folder/'data/chemistry_v4_1_3329.jsonl', items)
    write_rows(folder/'data/knowledge_graph.jsonl', kg)
    write_rows(folder/'data/usability_r5_v1.jsonl', ledger)
    write_parquet(folder, 'items_v4', items)
    write_parquet(folder, 'knowledge_graph', kg)
    shutil.copyfile(CARD, folder/'README.md')
    hashes = {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(folder.rglob('*')) if p.is_file()}
    manifest = {'source': V4_MANIFEST.name, 'counts': counts, 'sha256': hashes}
    (folder/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf8')
    print(counts, folder)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    mode = args.add_mutually_exclusive_group(required=True)
    mode.add_argument('--sample-only', action='store_true')
    mode.add_argument('--build', action='store_true')
    mode.add_argument('--push', metavar='DATASET_ID', help='Build and upload after rights review')
    args.add_argument('--output', type=Path, default=REPO/'dist/hf-v4.1')
    args.add_argument('--rights-reviewed', action='store_true')
    options = args.parse_args()
    if options.push and not options.rights_reviewed:
        args.error('Review third-party redistribution permissions before using --push --rights-reviewed.')
    build_export(options.output, sample_only=options.sample_only)
    if options.push:
        from huggingface_hub import HfApi
        HfApi().upload_folder(repo_id=options.push, repo_type='dataset', folder_path=str(options.output),
                              commit_message='Publish v4.1 with separate item and graph configurations')


if __name__ == '__main__':
    main()
