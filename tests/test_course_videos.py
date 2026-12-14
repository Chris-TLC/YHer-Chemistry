"""Regression cases from the pilot, without participant data or network access."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
import numpy as np
import pytest

from adapters.store.memory import MemoryStore
from apps.demo_api import create_app
from core.learning.curriculum import CurriculumRuntime, DEFAULT_ASSET
from core.learning.item_catalog import ItemCatalog
from engine.planner import session_budget


@pytest.fixture(scope='module')
def runtime():
    return CurriculumRuntime.from_default_asset()


def route(runtime, node, tier='30min'):
    return runtime.recommend(node=node, belief=np.full(4, 0.25), grade='高二',
                             learning_purpose='review', budget=session_budget(tier),
                             seen_segments=[], session_id='test', action_id='learning')


@pytest.mark.parametrize('node, expected', [
    ('分离提纯', '分离与提纯'), ('物质检验', '物质的检验'), ('氯及其化合物', '氯及其化合物'),
    ('电解质与非电解质', '电解质与电离'), ('同分异构体', '同分异构体'), ('化学键', '共价键'),
    ('铁及其化合物', '铁及其化合物'), ('弱电解质电离平衡', '弱电解质电离平衡'),
    ('盐类水解', '盐类水解'), ('化学计量（摩尔/阿伏伽德罗）', '物质的量'),
])
def test_topic_lesson_is_not_an_eight_minute_prescription(runtime, node, expected):
    result = route(runtime, node)
    assert not result['recommendations'] and not result['bindings']
    ref = result['video_reference']
    assert expected in ref['title']
    assert ref['duration_seconds'] > 480
    assert 'rec_id' not in ref and 'completion_criterion' not in ref
    assert ref['url'].startswith('/api/demo/courses/') and '?p=' not in ref['url']
    assert not result['rec_served']


def test_old_index_and_unavailable_lessons_never_enter_evidence(runtime):
    nodes = ItemCatalog.from_default_data().open_nodes()
    for node in nodes:
        for tier in ('30min', '1h', '2h', '3h+'):
            result = route(runtime, node, tier)
            assert not result['recommendations'] and not result['bindings']
            assert not result['rec_served']
            assert bool(result.get('video_reference')) == (node not in {'物质制备', '误差分析'})


def test_unapproved_series_cannot_supply_references():
    data = json.loads(DEFAULT_ASSET.read_text(encoding='utf8'))
    for source in data['track_map']['entities']:
        if source['entity'] == 'series:1916889':
            source['needs_human'] = True
    assert not route(CurriculumRuntime(data), '分离提纯').get('video_reference')


def test_follow_cid_not_old_position_and_fail_closed(runtime, monkeypatch):
    from core.learning import course_videos

    calls = []
    parts = []

    def load(bv):
        calls.append(bv)
        return parts

    monkeypatch.setattr(course_videos, '_fetch_parts', load)
    client = TestClient(create_app(curriculum=runtime, store=MemoryStore(), static_dir=None))
    ref = route(runtime, '铁及其化合物')['video_reference']
    key = ref['url'].split('/')[-1]
    course = runtime.course(key)
    assert client.get('/api/demo/courses/anything').status_code == 404
    assert not calls
    lesson = {'page': 2, 'cid': course.cid, 'part': course.title, 'duration': course.seconds}
    parts.extend([{'page': 1, 'cid': 111, 'part': '钠及其化合物'}, lesson])
    response = client.get(ref['url'], follow_redirects=False)
    assert response.status_code == 302 and response.headers['cache-control'] == 'no-store'
    assert response.headers['location'] == f'https://www.bilibili.com/video/{course.bv}?p=2'
    assert calls == [course.bv]
    for change in ({'page': 1}, {'cid': 123}, {'part': '钠及其化合物'}, {'duration': 10}):
        parts[1] = {**lesson, **change}
        response = client.get(ref['url'], follow_redirects=False)
        assert response.status_code == 503 and 'location' not in response.headers
        assert '继续练习' in response.text
    parts[1:] = [lesson, lesson]
    assert not course_videos.checked_url(course)
    parts.clear()
    assert not course_videos.checked_url(course)

    def offline(bv):
        raise TimeoutError('offline')

    monkeypatch.setattr(course_videos, '_fetch_parts', offline)
    unavailable = client.get(ref['url'], follow_redirects=False)
    assert unavailable.status_code == 503 and 'location' not in unavailable.headers
    assert course.title in unavailable.text and '回到原页面继续练习' in unavailable.text


def test_builder_rejects_stale_positions_and_unrelated_cids(tmp_path: Path):
    from scripts.build_curriculum_runtime import build_runtime

    paths = {f'{k}_path': tmp_path / k for k in ('track_map', 'kg', 'catalog', 'organic')}
    bv = 'BV1aComYMEms'
    paths['track_map_path'].write_text(json.dumps({
        'tracks': ['foundation'], 'entities': [{
            'entity': f'bv:{bv}', 'track': 'foundation', 'reviewer': 'fixture',
            'needs_human': False, 'evidence': 'test'}]}))
    paths['organic_path'].write_text('')
    paths['catalog_path'].write_text('\n'.join(json.dumps({
        'bv': bv, 'p': p, 'cid': cid, 'part_title': title, 'part_duration_sec': 900,
        'part_degrade_state': 'real_title', 'season_order': 1, 'season_name': '合集',
    }) for p, cid, title in [(1, 111, '钠及其化合物'), (2, 222, '铁及其化合物')]))
    node = '铁及其化合物'
    paths['kg_path'].write_text(json.dumps({'node_id': node, 'recommended_videos': [
        {'bv': bv, 'p_number': 2}, {'bv': bv, 'cid': 111, 'p_number': 1},
        {'bv': bv, 'cid': 222, 'p_number': 1},
    ]}))
    payload = build_runtime(**paths)
    assert [(s['p'], s['cid']) for s in payload['segments_by_node'][node]] == [(2, 222)]
    runtime = CurriculumRuntime(payload)
    assert not route(runtime, node)['recommendations']
    rec = route(runtime, node, '1h')['recommendations'][0]
    assert rec['duration_seconds'] == rec['full_video_duration_seconds'] == 900
    assert '第1讲' not in rec['reason'] and rec['watch_scope'] == 'full_video'
