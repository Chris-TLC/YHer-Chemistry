"""Pilot regressions using the shipped data, with no access to a student store."""
from dataclasses import replace

import pytest

from adapters.store.memory import MemoryStore
from core.learning.item_catalog import ItemCatalog
from core.learning.scoring import parse_scalar_answer, score_item
from core.learning.session_service import AssignmentError, SessionError, SessionService


@pytest.fixture(scope='module')
def bank():
    return ItemCatalog.from_default_data()


def find(bank, prefix):
    item, = (i for key, i in bank.items.items() if key.startswith(prefix))
    return item


def test_orbitals_are_not_numbers(bank):
    item = find(bank, '6205650c09')
    assert item.deterministic and item.scoring_mode == 'orbital'
    for text in ('3d⁵4s²', '3d⁵ 4s²', '3d5 4s2', '3d54s2', '3d^5 4s^2'):
        assert score_item(item, text).correct is True
    for text in ('3.001d54s2', '3d4 4s2', '3d5 4s1', '3d5 4s2 mol', '3d54s2x'):
        assert score_item(item, text).correct is not True
    assert parse_scalar_answer('3d⁵4s²') is None
    assert parse_scalar_answer('45°C以下水浴加热') is None
    assert score_item(find(bank, 'e6aebd48d9'), '8.2 mL').correct


def test_missing_material_and_conflicts_never_become_evidence(bank):
    service = SessionService(bank, MemoryStore())
    held = ['f1d94c7c6c', '0a412bb27d', 'a129ae576a', '7fbcf9d8fc', '579ebab9fb',
            'c4764cf155', '2de28c8203', 'ad313ccb93', '37f5287877', '433175f25f',
            '3968f9d0ab', '1fb38ec6c1', 'f834b811f8']
    families = {find(bank, k).family_id for k in held}
    assert not families.intersection(i.family_id for i in service.catalog.items.values())
    for key in held:
        result = score_item(find(bank, key), 'D')
        assert result.correct is None and not result.update_allowed
    for node in ('基本操作', '同分异构体'):
        with pytest.raises(SessionError):
            service.start_session('qa', node, '30min')
    for node in service.catalog.open_nodes():
        sid = service.start_session('qa', node, '30min')['session_id']
        for part in service.store.load_session(sid)['partitions'].values():
            assert not families.intersection(part['families'])


def test_titration_context_reaches_both_text_and_rendered_blocks(bank):
    service = SessionService(bank, MemoryStore())
    item = find(service.catalog, '4581b2584c')
    for material in ('250 mL', '25.00 mL', '0.0100', '20.00 mL', 'MnO₄⁻'):
        assert material in item.public_question()['stem_text']
        assert material in str(item.public_question()['stem_blocks'])
    assert '0.01 mol' not in item.stem_text
    assert score_item(item, '0.01 mol').correct
    assert not score_item(find(bank, '4581b2584c'), '不会').update_allowed
    assert not score_item(replace(item, stem_blocks=item.stem_blocks[-1:]), '0.01').update_allowed


def test_checked_key_is_still_available_for_review_when_there_are_no_steps(bank):
    item = find(bank, '0cdcf11be0')
    assert item.authoritative_solution is None
    assert item.review_reference == 'B'
    assert not replace(item, answer_verification_status='needs_review').review_reference
    assert not find(bank, '2de28c8203').review_reference
    assert not find(bank, '4581b2584c').review_reference
    assert 'reference' not in item.public_question()


def test_original_and_superscript_input_give_the_same_diagnosis(bank):
    def run(text):
        svc = SessionService(bank, MemoryStore(), clock=lambda: 1000, synthetic=True)
        sid = svc.start_session('qa', '化学键', '30min')['session_id']
        trace = []
        for n in range(20):
            step = svc.next_assignment(sid)
            if step.get('done'):
                break
            if step['phase'] == 'learning':
                svc.ack_learning(sid, step['action_id'])
                continue
            aid = step['assignment_id']
            item = svc.catalog.items[svc.store.load_session(sid)['assignments'][aid]['item_id']]
            trace.append(item.item_id)
            answer = text if item.scoring_mode == 'orbital' else item.answer_values[0]
            svc.submit(sid, aid, str(n), answer)
        assert find(bank, '6205650c09').item_id in trace
        report = svc.report(sid)
        assert not report['review_topics']
        return trace, report['belief'], report['outcome']
    assert run('3d5 4s2') == run('3d⁵4s²')


def test_resume_never_scores_a_pre_correction_assignment(bank):
    svc = SessionService(bank, MemoryStore())
    sid = svc.start_session('qa', '铁及其化合物', '30min')['session_id']
    aid = svc.next_assignment(sid)['assignment_id']
    old = svc.store.load_session(sid)
    old['assignments'][aid]['view']['question']['stem_text'] = '旧题面'
    svc.store.save_session(sid, old)
    with pytest.raises(AssignmentError, match='开始新一轮'):
        svc.submit(sid, aid, '1', 'A')
    assert not svc.store.load_session(sid)['assignments'][aid]['submitted']


def test_reference_material_only_after_completion(bank):
    svc = SessionService(bank, MemoryStore(), synthetic=True)
    sid = svc.start_session('qa', '物质检验', '30min')['session_id']
    missed = []
    for n in range(20):
        step = svc.next_assignment(sid)
        if step.get('done'):
            break
        with pytest.raises(AssignmentError):
            svc.report(sid)
        assert 'review_items' not in step
        if step['phase'] == 'learning':
            svc.ack_learning(sid, step['action_id'])
            continue
        aid = step['assignment_id']
        item = svc.catalog.items[svc.store.load_session(sid)['assignments'][aid]['item_id']]
        answer = item.answer_values[0]
        if n == 0 or step['phase'] == 'held_out':
            answer = 'B' if answer == 'A' else 'A'
            missed.append(item.stem_text)
        if step['phase'] == 'practice':
            assert not item.deterministic
            answer = 'private text'
        result = svc.submit(sid, aid, str(n), answer)
        assert 'review_items' not in result and 'reference' not in result
    report = svc.report(sid)
    review = report['review_items']
    assert [r['prompt'] for r in review if r['status']=='incorrect'] == missed
    assert [r['phase'] for r in review if r['status']=='unscored'] == ['practice']
    assert all(r['reference'] and r['source'] for r in review)
    assert not any(s in str(review) for s in ('private text','item_id','rubric','analysis_blocks'))
    assert report == svc.report(sid)


def test_only_single_question_analysis_with_key_agreement(bank):
    item = find(bank, 'a49693244d')
    steps = item.authoritative_solution['solution_steps']
    assert len(steps) == 4 and all(s.startswith(k) for s,k in zip(steps, 'ABCD'))
    for suspect in (replace(item, answer_values=('D',)),
                    replace(item, analysis_blocks=(*item.analysis_blocks, {'para':[{'type':'text','text':'下一题'}]}))):
        assert suspect.authoritative_solution['solution_steps'] == list(item.solution_steps)


@pytest.mark.parametrize('paused', [False, True])
def test_five_hour_gap_and_pause_are_distinct(bank, paused):
    now = [1000]
    svc = SessionService(bank, MemoryStore(), clock=lambda: now[0])
    sid = svc.start_session('qa', '铁及其化合物', '30min')['session_id']
    first = svc.next_assignment(sid)
    if paused:
        svc.pause_session(sid)
    now[0] += 5 * 3600
    if paused:
        svc.resume_session(sid)
    current = svc.next_assignment(sid)
    assert current['assignment_id'] == first['assignment_id']
    assert current['timing']['remaining_minutes'] == (30 if paused else 0)
    svc.submit(sid, first['assignment_id'], 'one', 'A')
    step = svc.next_assignment(sid)
    assert step['budget_exhausted'] is not paused
    if not paused:
        svc.resume_session(sid)
        assert svc.next_assignment(sid)['phase'] == 'learning'
