"""Render a small, allowlisted view of synthetic sessions. Never open a student store."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adapters.store.memory import MemoryStore
from core.learning.events import all_events
from core.learning.item_catalog import ItemCatalog
from core.learning.session_service import SessionService
from engine.selector import MIN_DIRECT_ANSWERS, TOP1_STOP

OUT = ROOT / 'docs/pages/traces.js'
MOLE = '化学计量（摩尔/阿伏伽德罗）'
CASES = [
    ('redox', '氧化还原反应', {}, 'e6685d60', 4, 2),
    ('mole', MOLE, {'e6aebd48': '82', '8c874712': 'A'}, 'e6aebd48', 6, 2),
    ('iron', '铁及其化合物', {'4581b258': '0.001'}, '6dd22ea9', 4, 1),
]
# Editorial summaries, keyed to specific source records, not quotations from the bank.
CAPTIONS = {
    '93ec0354': '比较几种促进碳中和的措施。',
    '223eeb45': '判断指定物质在给定条件下能否完全消耗。',
    '107f3585': '根据还原性顺序，找出不能发生的反应。',
    'e6685d60': '从 H₂S 与 O₂F₂ 的反应判断氧化剂和还原剂的用量关系。',
    'b452fd66': 'NaH 遇水放出氢气，哪种物质是还原剂？',
    'd382a403': '根据 N₂H₄ 与 NO₂ 生成氮气的反应判断化合价变化。',
    '22c7004d': '分析含碘化合物与 HI 反应时的电子转移。',
    'e6aebd48': '用 98% 的浓硫酸配制 100 mL、1.50 mol/L 的溶液，需要多少毫升原液？密度为 1.84 g/mL。',
    '39c3906a': '比较同温、同压、同体积下两种氧同位素单质的电子数。',
    '8c874712': '比较不同物质中的微粒数，找出一定相等的一组。',
    '41572cee': '比较等容器中氨气和氢氧混合气体的微粒数。',
    'b0d0bb4a': '过氧化钠与水反应时，怎样用阿伏加德罗常数表示微粒数？',
    'a4969324': '判断有关阿伏加德罗常数的四个说法。',
    '6fd5464c': '在指定条件下，用阿伏加德罗常数核算粒子数。',
    'f3e682b4': '比较用质量分数和物质的量浓度分别配制的两份 NaCl 溶液。',
    'f96bbeae': '辨析摩尔、物质的量和微粒数的关系。',
    '2b35f8de': '从白铜的成分出发，判断有关合金性质的说法。',
    '2678440d': '为什么高铁酸钠可以用作净水剂？',
    '6dd22ea9': '哪种金属可以与水反应生成金属氧化物和氢气？',
    '48165629': '辨别铁及其化合物的性质，包括铁红的成分。',
    '1759b359': '铁与足量溶液反应后，哪种情形一定有固体剩余？',
    '4581b258': '绿锈样品配成 250 mL 溶液，取 25.00 mL 滴定，耗去 20.00 mL 的 0.0100 mol/L 酸性高锰酸钾。求原样中 Fe²⁺ 的物质的量。',
    '3ac6eb1a': '从多种试剂中选出能检验硫酸亚铁溶液中 Fe³⁺ 的试剂。',
}


def session(bank, topic, errors, anchor):
    store = MemoryStore()
    svc = SessionService(bank, store, clock=lambda: 1_800_000_000, synthetic=True)
    sid = svc.start_session('simulation', topic, '30min', grade='高三')['session_id']
    initial = store.load_session(sid)
    capacity = min(initial['budget']['diagnostic_items'], len(initial['partitions']['diagnostic']['ids']))
    families, items, steps = set(), {}, []

    def belief():
        return svc._belief('simulation', topic).round(6).tolist()

    for n in range(18):
        step = svc.next_assignment(sid)
        if step.get('done'):
            break
        phase = step['phase']
        if phase == 'learning':
            example = step['explanation']['example']
            if example['source'] != items[anchor].source_label or example['prompt'][:12] not in items[anchor].stem_text:
                raise ValueError('Recheck the worked example')
            direct = store.load_session(sid)['direct_diagnostic_answers']
            early = len(steps) < capacity
            if early and (direct < MIN_DIRECT_ANSWERS or max(belief()) < TOP1_STOP):
                raise ValueError('Unexpected stop condition')
            steps.append(dict(phase=phase, key=anchor, title=CAPTIONS[anchor], state=belief(),
                              early=early, direct=direct, answer=items[anchor].answer_values[0]))
            svc.ack_learning(sid, step['action_id'])
            continue
        aid = step['assignment_id']
        assignment = store.load_session(sid)['assignments'][aid]
        item = svc.catalog.items[assignment['item_id']]
        key = item.item_id[:8]
        if item.family_id in families or key in items:
            raise ValueError('Overlapping question families or ambiguous prefix')
        families.add(item.family_id)
        items[key] = item
        answer = item.answer_values[0]
        response = errors.get(key, answer)
        svc.submit(sid, aid, str(n), response)
        event = next(e for e in all_events(store, 'simulation')
                     if e['kind'] == 'answer_scored' and e['assignment_id'] == aid)
        if event['correct'] != ((key not in errors) if item.deterministic else None):
            raise ValueError(f'Unexpected scoring for {key}')
        eig = assignment['selector_eig']
        steps.append(dict(phase=phase, key=key, title=CAPTIONS[key], source=item.source_label,
                          response=response, answer=answer, correct=event['correct'],
                          scored=event['update_applied'], state=belief(),
                          gain=round(eig, 5) if eig is not None else None))
    else:
        raise ValueError('Incomplete synthetic session')
    if not errors.keys() <= items.keys():
        raise ValueError('An intended mistake was not exercised')
    report = svc.report(sid)
    diagnostic = [x for x in steps if x['phase'] == 'diagnostic']
    return dict(topic=topic, capacity=capacity, steps=steps, count=len(diagnostic),
                correct=sum(x['correct'] for x in diagnostic), outcome=report['outcome'],
                verification=report['verification'])


def render():
    bank = ItemCatalog.from_default_data()
    data = {}
    for name, topic, errors, anchor, length, held in CASES:
        case = session(bank, topic, errors, anchor)
        if case['count'] != length or case['verification'] != {'correct': held, 'total': 2}:
            raise ValueError(f'Review changed results for {name}')
        data[name] = case
    control = session(bank, MOLE, {}, 'a4969324')
    if control['steps'][0]['key'] != data['mole']['steps'][0]['key'] or control['steps'][1]['key'] == data['mole']['steps'][1]['key']:
        raise ValueError('Recheck the comparison path')
    data['mole']['alternative'] = control['steps'][1]['title']
    return '// Generated by scripts/build_web_replays.py. Synthetic responses only.\n' + \
        'const REPLAYS = ' + json.dumps(data, ensure_ascii=False, indent=2) + ';\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    payload = render()
    if args.check:
        if OUT.read_text(encoding='utf-8') != payload:
            raise SystemExit('Stale web replay data')
    else:
        OUT.write_text(payload, encoding='utf-8')
