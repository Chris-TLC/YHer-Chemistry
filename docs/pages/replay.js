/* global REPLAYS */
'use strict';
const $ = (selector) => document.querySelector(selector);
const phases = {diagnostic: '诊断', learning: '例题讲解', practice: '随堂练习', held_out: '独立验证', report: '复盘'};
const examples = {
  redox: 'H₂S 中硫从 −2 价升到 +6 价，每个硫失去 8 个电子。O₂F₂ 中每个氧得到 1 个电子，故两种反应物的物质的量之比为 1∶4。',
  mole: '需 H₂SO₄ 0.150 mol，即 14.7 g。除以质量分数 0.98，再除以密度 1.84 g/mL，得到约 8.2 mL。',
  iron: '铁与高温水蒸气反应生成四氧化三铁和氢气。注意题目要求生成氧化物，而非氢氧化物。',
};
const recap = {
  redox: '四道诊断题已满足提前停止条件。两道新题也都答对了，一周后可换一组反应再判断电子转移。',
  mole: '这次验证的两道题都答对了，但累计估计仍分散在两种状态。下次可以重算一次配液体积，核对小数点和单位。',
  iron: '滴定算出的是 25.00 mL 中的量。换回 250 mL 原液要乘 10。下次换一道涉及分取的题再试。',
};
const labels = ['已掌握', '前置知识欠缺', '推理不稳定', '未掌握'];
let name, data, index, frames;

function note(step) {
  if (step.phase === 'report') return recap[name];
  if (step.phase === 'learning') return examples[name];
  if (step.phase === 'held_out') return '这道题来自开场时预留的独立题族，没有用于诊断或练习。' +
    (step.key === '4581b258' ? '本题已补回原卷中前一小问后的滴定数据。' : '');
  if (step.phase === 'practice') return step.scored ? '练习计入状态估计，但不计入独立验证的通过题数。' : '这是一道简答自查题。引擎记录回答，不自动判分，四个权重保持不变。';
  if (step.key === 'e6aebd48') return `填 82，下一题改问氧同位素。另跑一次，只把这一步改为 8.2，下一题是：${data.alternative}`;
  const next = frames[index + 1];
  if (next.phase === 'learning') return next.early ?
    `已取得 ${next.direct} 次直接作答，最高状态权重达到 80% 的停止线。诊断提前结束，不必做满 ${data.capacity} 题。` :
    `本轮可供诊断的 ${data.capacity} 个题族已经用完。保留练习和验证题，不再追加诊断。`;
  if (index === 0) return '四种状态从各 25% 起步。引擎依据作答更新权重，再从剩余题族中选择预期信息增益高的题。';
  return '还未满足停止条件。下一题：' + next.title;
}

function show(i) {
  index = i;
  const step = frames[i];
  const summary = step.phase === 'report';
  const learning = step.phase === 'learning';
  const result = data.verification;
  const anchor = learning ? frames.find(s => s.key === step.key) : step;
  $('#phase').textContent = phases[step.phase];
  $('#number').textContent = `${i + 1} / ${frames.length}`;
  $('#title').textContent = summary ? `${data.outcome === 'verified' ? '验证通过' : '继续补强'} · ${result.correct}/${result.total}` : step.title;
  $('#source').textContent = summary ? data.topic : `${anchor.source} · ${step.key}`;
  const verdict = !step.scored ? '未判分' : step.correct ? '答对' : '答错';
  $('#answer').classList.toggle('wrong', !learning && !summary && step.correct === false);
  $('#answer').textContent = summary ? `诊断 ${data.correct}/${data.count}　独立验证 ${result.correct}/${result.total}` :
    learning ? `例题解析摘要　参考答案 ${step.answer}` : `作答 ${step.response}　参考 ${step.answer}　${verdict}`;
  $('#reason').textContent = note(step);
  $('#gain').textContent = step.gain == null ? '' : `选题时预期信息增益 ${step.gain.toFixed(3)} bit`;
  $('.belief').replaceChildren(...labels.map((label, j) => {
    const row = document.createElement('div');
    const bar = document.createElement('span');
    const value = document.createElement('b');
    const pct = (step.state[j] * 100).toFixed(1) + '%';
    bar.style.setProperty('--weight', pct);
    value.textContent = pct;
    row.append(label, bar, value);
    return row;
  }));
  $('#prev').disabled = i === 0;
  $('#end').disabled = summary;
  $('#next span').textContent = summary ? '重新回放' : '下一步';
  Array.from($('.timeline').children).forEach((btn, j) => {
    btn.classList.toggle('seen', j < i);
    btn.setAttribute('aria-current', j === i ? 'step' : 'false');
  });
}

function load() {
  const key = location.hash.slice(1);
  name = Object.hasOwn(REPLAYS, key) ? key : 'redox';
  data = REPLAYS[name];
  frames = [...data.steps, {phase: 'report', state: data.steps.at(-1).state}];
  document.querySelectorAll('.cases a').forEach(link => {
    link.setAttribute('aria-current', link.hash === '#' + name ? 'page' : 'false');
  });
  $('.timeline').replaceChildren(...frames.map((step, j) => {
    const button = document.createElement('button');
    button.title = `第 ${j + 1} 步 · ${phases[step.phase]}`;
    button.setAttribute('aria-label', button.title);
    button.addEventListener('click', () => show(j));
    return button;
  }));
  show(0);
}

$('#next').addEventListener('click', () => show((index + 1) % frames.length));
$('#prev').addEventListener('click', () => show(index - 1));
$('#end').addEventListener('click', () => show(frames.length - 1));
window.addEventListener('hashchange', load);
load();
