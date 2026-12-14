// node --test tests/test_study_text.cjs
const {test} = require('node:test');
const assert = require('node:assert/strict');
global.window = {};
require('../apps/web/study_text.js');
const {chemistry, uniqueStem, lines} = window.YHerStudyText;

test('format neutral species and units without changing quantities or guessing ambiguous charges', () => {
  assert.equal(chemistry('2H2O、CH3OH、Na2FeO4、0.5 mol·L-1'), '2H₂O、CH₃OH、Na₂FeO₄、0.5 mol·L⁻¹');
  for (const raw of ['Fe3+、SO42-、NH4+', '123 mL、2.5×10-3', '¹⁸O₂、2.7g、3d5 4s2', 'CO₂、SO₄²⁻']) {
    assert.equal(chemistry(raw), raw);
  }
  assert.equal(lines('题干A. 甲B. 乙'), '题干\nA. 甲\nB. 乙');
  assert.equal(chemistry('设NA，1mol NH4F、V2O5、0.1mol SO2、1molCH4、C2H5OH'),
    '设Nₐ，1mol NH₄F、V₂O₅、0.1mol SO₂、1molCH₄、C₂H₅OH');
  assert.equal(chemistry('DNA、Na、NaCl、NaOH'), 'DNA、Na、NaCl、NaOH');
});

test('prune only matching, complete trailing plain-text option sets', () => {
  const row = text => [{kind: 'text', text}];
  const stem = row('题目'), a = row('A. H2O'), b = row('B．NH3');
  const options = [{key:'A',value:' H₂O'}, {key:'B',value:'NH₃'}];
  assert.deepEqual(uniqueStem([stem,a,b],options),[stem]);
  for (const rows of [[stem,a], [stem,b,a], [stem,a,row('B. NH4')], [stem,a,b,row('后续内容')],
    [a,b], [stem,a,[{kind:'image'}]], [stem,a,[...b,{kind:'latex'}]], [stem,[{kind:'table'}]]]) {
    assert.deepEqual(uniqueStem(rows,options),rows);
  }
});
