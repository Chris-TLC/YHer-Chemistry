"""Local pilot packaging, startup, and data-export checks (no network)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from deploy import build_trial as package, start_trial as launcher
from engine import event_log
from scripts import make_hf_dataset as export


def test_trial_contents_and_manifest(tmp_path):
    for name in package.MATERIALS:
        (tmp_path / name).write_bytes(b'fixture')
    (tmp_path / 'private.json').write_text('private')
    output = tmp_path / 'pilot.zip'
    digest = package.build_trial(tmp_path, output)
    assert digest == hashlib.sha256(output.read_bytes()).hexdigest()
    with ZipFile(output) as archive:
        prefix = package.VERSION + '/'
        entries = set(archive.namelist())
        assert all(p.startswith(prefix) for p in entries)
        for name in (*package.FILES, *package.MATERIALS, 'apps/web/vendor/katex/LICENSE'):
            assert prefix + name in entries
        for name in entries:
            assert not any(part in name for part in ('.env', '.venv', 'private.json', 'local_store/', '__pycache__'))
        assert archive.getinfo(prefix + 'Start-Mac.command').external_attr >> 16 & 0o111
        script = archive.read(prefix + 'Start-Windows.bat')
        assert b'\n' not in script.replace(b'\r\n', b'')
        assert b'py -%%V' in script and b'python -X utf8 deploy\\start_trial.py' in script
        assert b'/Users/' not in archive.read(prefix + 'core/learning/assets/curriculum_runtime_v1.json')
        manifest = prefix + 'SHA256SUMS.txt'
        entries.remove(manifest)
        for line in archive.read(manifest).decode().splitlines():
            h, name = line.split('  ', 1)
            assert hashlib.sha256(archive.read(prefix + name)).hexdigest() == h
            entries.remove(prefix + name)
        assert not entries


def test_trial_requires_materials(tmp_path):
    with pytest.raises(ValueError, match='Missing'):
        package.build_trial(tmp_path, tmp_path / 'trial.zip')


@pytest.mark.parametrize('ready', [False, True])
def test_bootstrap_installs_only_if_needed(monkeypatch, tmp_path, ready):
    python = tmp_path / '试用 环境' / 'python'
    if ready:
        python.parent.mkdir()
        python.touch()
    monkeypatch.setattr(launcher, 'PYTHON', python)
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        return SimpleNamespace(returncode=int(not ready and kw.get('capture_output', False)))

    monkeypatch.setattr(launcher.subprocess, 'run', run)
    monkeypatch.setattr(launcher.subprocess, 'call', lambda cmd: calls.append(cmd) or 0)
    assert launcher.bootstrap() == 0
    assert any('venv' in cmd for cmd in calls) is not ready
    assert any('install' in cmd for cmd in calls) is not ready
    assert calls[-1][-1] == '--serve'
    assert calls[-1][0] == str(python)


def test_windows_lock_released_on_exception(tmp_path, monkeypatch):
    actions = []
    fake = SimpleNamespace(LK_LOCK=1, LK_UNLCK=0,
                           locking=lambda fd, op, n: actions.append((op, n)))
    monkeypatch.setattr(event_log, 'msvcrt', fake, raising=False)
    monkeypatch.setattr(event_log, 'os', SimpleNamespace(name='nt'))
    path = tmp_path / 'events.jsonl'
    with path.open('a+b') as fh:
        for writing in (False, True):
            with pytest.raises(RuntimeError), event_log._locked(fh, writing=writing):
                raise RuntimeError('interrupted')
    assert actions == [(1, 1), (0, 1)] * 2
    assert path.with_suffix('.jsonl.lock').exists()


def test_sample_is_current_and_non_destructive(tmp_path):
    folder = tmp_path / 'out'
    export.build_export(folder, sample_only=True)
    sample = export.read_rows(folder / 'data/samples/sample_55.jsonl')
    assert len(sample) == 55 and all(r['r5_serve'] for r in sample)
    assert [r['item_id'] for r in sample] == [r['item_id'] for r in export.read_rows(
        package.ROOT / 'data/samples/sample_55.jsonl')]
    with pytest.raises(ValueError, match='empty'):
        export.build_export(folder, sample_only=True)
    with pytest.raises(ValueError, match='outside data'):
        export.build_export(package.ROOT / 'data/new-export', sample_only=True)


def test_export_needs_explicit_permission_for_upload(tmp_path):
    result = subprocess.run([sys.executable, str(Path(export.__file__)), '--push', 'unused',
                             '--output', str(tmp_path / 'out')], capture_output=True, text=True)
    assert result.returncode == 2 and '--rights-reviewed' in result.stderr
    assert not (tmp_path / 'out').exists()


def test_export_preserves_optional_and_mixed_block_fields(tmp_path):
    pq = pytest.importorskip('pyarrow.parquet')
    rows = [{'item_id': 'i1', 'stem_blocks': ['text']},
            {'item_id': 'i2', 'stem_blocks': [{'text': '正文'}], 'optional': 5}]
    export.write_parquet(tmp_path, 'items_v4', rows)
    actual = pq.read_table(tmp_path / 'items_v4').to_pylist()
    assert [json.loads(r['stem_blocks']) for r in actual] == [r['stem_blocks'] for r in rows]
    assert [r['optional'] for r in actual] == [None, 5]
