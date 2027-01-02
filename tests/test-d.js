'use strict';
const { loadPage, suite, test, assert, assertEq } = require('./harness');

const PROSE = [
  'Crosswind Landing',
  'Stalls',
  'Hot Weather Operation',
];

function run() {
  suite('D. Edge cases');

  test('D1: the 3 prose checklists (0 checkable steps) open without wedging', () => {
    const p = loadPage();
    p.clickTab('normal');
    for (const title of PROSE) {
      const row = p.rows().find(r => r.title === title);
      assert(row, 'prose row exists: ' + title);
      p.openRow(row.id);
      assertEq(p.dTitle(), title, 'title');
      assertEq(p.detailItems().length, 0, 'no checkable items in ' + title);
      assert(p.detailComments().length > 0, 'has comment content in ' + title);
      assertEq(p.progText(), '0 / 0 checked', 'progText for ' + title);
      assert(!p.bannerShown(), 'no completion banner for 0-step ' + title);
      assert(p.checkBtn().disabled, 'Check disabled for ' + title);
      assert(p.skipBtn().disabled, 'Skip disabled for ' + title);
      p.$('dReset').click(); // must not crash
      assertEq(p.progText(), '0 / 0 checked', 'progText after Reset for ' + title);
      p.back();
    }
    assertEq(p.errors.length, 0, 'no page errors: ' + p.errors.join(';'));
  });

  test('D2: longest checklist (Preflight Inspection, 125 items) — check/advance works deep in the list', () => {
    const p = loadPage();
    p.clickTab('normal');
    const row = p.rows().find(r => r.title === 'Preflight Inspection');
    p.openRow(row.id);
    const total = p.detailItems().length;
    assert(total > 50, 'many checkable items: ' + total);
    for (let k = 0; k < 30; k++) p.checkBtn().click();
    assertEq(p.progText(), `30 / ${total} checked`, 'progText after 30 checks');
    const cur = p.currentIdx();
    assert(cur > 0, 'pointer advanced deep');
    assert(!p.detailItems().find(i => i.idx === cur).checked, 'current is unchecked');
    // skip repeatedly — must never wedge or lose the current item
    for (let k = 0; k < 40; k++) p.skipBtn().click();
    assert(p.currentIdx() >= 0, 'still has a current item after 40 skips');
    assertEq(p.detailItems().filter(i => i.checked).length, 30, 'skips checked nothing');
    p.back();
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('D3: rapid double-tap on the same item toggles twice (net: unchecked, current)', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const row = p.rows().find(r => r.title === 'Wing Fire In Flight');
    p.openRow(row.id);
    const first = p.detailItems()[0].idx;
    const el = () => p.document.querySelector(`#detailContent .item[data-idx="${first}"]`);
    el().click();
    // NOTE: after first click the DOM re-renders; re-query (as a real second tap would hit the new node)
    el().click();
    const now = p.detailItems().find(i => i.idx === first);
    assert(!now.checked, 'double tap nets unchecked');
    assertEq(p.currentIdx(), first, 'pointer back on the item');
    assertEq(p.progText().startsWith('0 /'), true, 'count back to 0');
    p.back();
  });

  test('D4: double-clicking Check in immediate succession checks two distinct items', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const row = p.rows().find(r => r.title === 'Wing Fire In Flight');
    p.openRow(row.id);
    p.checkBtn().click();
    p.checkBtn().click();
    assertEq(p.detailItems().filter(i => i.checked).length, 2, 'two distinct items checked');
    p.back();
  });

  test('D5: open A, Back, open B — independent state and titles', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const a = p.rows().find(r => r.title === 'Wing Fire In Flight');
    const b = p.rows().find(r => r.title === 'Cabin Fire In Flight');
    p.openRow(a.id);
    p.checkBtn().click();
    p.back();
    p.openRow(b.id);
    assertEq(p.dTitle(), 'Cabin Fire In Flight', 'B title');
    assertEq(p.detailItems().filter(i => i.checked).length, 0, 'B starts unchecked');
    p.back();
    p.openRow(a.id);
    assertEq(p.detailItems().filter(i => i.checked).length, 1, 'A kept its check');
    p.back();
  });

  test('D6: single-checkable-item checklist — Skip does not wedge', () => {
    const p = loadPage();
    // find a checklist with exactly 1 checkable item by scanning tabs
    let found = null;
    for (const tab of ['normal', 'abnormal', 'emergency']) {
      p.clickTab(tab);
      for (const r of p.rows()) {
        p.openRow(r.id);
        const n = p.detailItems().length;
        p.back();
        if (n === 1) { found = { tab, id: r.id, title: r.title }; break; }
      }
      if (found) break;
    }
    assert(found, 'a 1-item checklist exists');
    p.clickTab(found.tab);
    p.openRow(found.id);
    const only = p.detailItems()[0].idx;
    p.skipBtn().click(); p.skipBtn().click();
    assertEq(p.currentIdx(), only, 'skip stays on the only item');
    assertEq(p.detailItems().filter(i => i.checked).length, 0, 'skip checked nothing');
    p.checkBtn().click();
    assert(p.bannerShown(), 'completes after checking the only item');
    p.back();
  });

  test('D7: tab switching while a search is active, then clearing, keeps list consistent', () => {
    const p = loadPage();
    p.setSearch('fire');
    const n = p.rows().length;
    assert(n > 0, 'search results present');
    p.clickTab('normal'); // tabs call renderList; search input still has text
    assertEq(p.rows().length, n, 'search results unchanged by tab click while searching');
    p.setSearch('');
    assertEq(p.rows().length, 34, 'clearing restores the newly selected tab');
  });

  test('D8: flooded-engine section in Engine Start is one block with the 4 procedure steps bolded', () => {
    const p = loadPage();
    const row = p.rows().find(r => r.title === 'Engine Start (DO-LIST)');
    p.openRow(row.id);
    const blocks = p.detailComments().filter(el => el.textContent.indexOf('Weak intermittent firing') !== -1);
    assertEq(blocks.length, 1, 'exactly one block carries the flooded-engine section');
    const el = blocks[0];
    assert(el.textContent.indexOf('When engine starts, release starter') !== -1, 'closing paragraph is in the same block');
    const bolds = Array.from(el.querySelectorAll('.cdetail b')).map(b => b.textContent);
    assertEq(bolds.length, 4, 'four numbered steps are bolded');
    assert(bolds[0].indexOf('1. Turn fuel pump off.') === 0, 'step 1 bold text');
    assert(bolds[3].indexOf('4. Crank the engine') === 0, 'step 4 bold text');
  });

  test('D9: sentence-style instruction lines use the note layout regardless of length (Ice Protection Preflight verify lines)', () => {
    const p = loadPage();
    const row = p.rows().find(r => r.title === 'Ice Protection Preflight');
    p.openRow(row.id);
    const verify = p.detailComments().filter(el => el.textContent.indexOf('Verify evidence of deicing fluid') !== -1);
    assertEq(verify.length, 3, 'three verify-evidence lines');
    for (const el of verify) assert(el.classList.contains('note'), 'verify-evidence line renders as a note, not a bar');
    const raise = p.detailComments().filter(el => el.textContent.indexOf('Raise Lift Transducer stall vane.') !== -1);
    assertEq(raise.length, 1, 'one raise-vane line in this checklist');
    assert(raise[0].classList.contains('note'), 'raise-vane line renders as a note');
  });

  test('D10: condition header blocks render identically in sibling Caution/Warning checklists', () => {
    const p = loadPage();
    p.clickTab('abnormal');
    let row = p.rows().find(r => r.title === 'MANIFOLD PRESSURE Caution');
    p.openRow(row.id);
    const c0 = p.detailComments()[0];
    assert(c0.textContent.indexOf('Manifold Pressure High') !== -1, 'caution condition block found');
    assert(!c0.classList.contains('note'), 'caution condition block uses the header layout');
    p.back();
    p.clickTab('emergency');
    row = p.rows().find(r => r.title === 'MANIFOLD PRESSURE Warning');
    p.openRow(row.id);
    const w0 = p.detailComments()[0];
    assert(w0.textContent.indexOf('Manifold Pressure High') !== -1, 'warning condition block found');
    assert(!w0.classList.contains('note'), 'warning condition block uses the header layout');
  });

  test('D11: all-caps list details render as bullet items in both takeoff checklists', () => {
    const p = loadPage();
    for (const name of ['Before Takeoff (DO-LIST)', 'Takeoff Into Known Ice (DO-LIST)']) {
      const row = p.rows().find(r => r.title === name);
      p.openRow(row.id);
      const blocks = p.detailComments().map(el => el.textContent);
      const briefing = blocks.find(t => t.indexOf('TYPE & RUNWAY') !== -1);
      assert(briefing && briefing.indexOf('• TYPE & RUNWAY') !== -1, name + ': briefing lines bulleted');
      assert(briefing.indexOf('• ABNORMAL/EMERGENCY ACTION') !== -1, name + ': last briefing line bulleted');
      const finals = blocks.find(t => t.indexOf('WIND CORRECTION') !== -1);
      assert(finals && finals.indexOf('• FUEL') !== -1, name + ': final items bulleted');
      assert(finals.indexOf('• WIND CORRECTION') !== -1, name + ': last final item bulleted');
      p.back();
    }
  });

  test('D12: audit fixes — MAP bars normal case, mixed-case lists bulleted, condition sentences left-aligned', () => {
    const fs = require('fs');
    const path = require('path');
    const html = fs.readFileSync(path.join(__dirname, '..', 'pwa', 'index.html'), 'utf8');
    assert(/\.comment\.bar\{[^}]*text-transform:none/.test(html), 'bar-flag blocks render normal case');
    const p = loadPage();
    let row = p.rows().find(r => r.title === 'Flight In Icing Conditions (FIKI)');
    p.openRow(row.id);
    let blocks = p.detailComments().map(el => el.textContent);
    assert(blocks.some(t => t.indexOf('• Normal Flow') !== -1), 'FIKI operating-time list bulleted');
    assert(blocks.some(t => t.indexOf('• NORM') !== -1), 'FIKI endurance list bulleted');
    p.back();
    p.clickTab('abnormal');
    row = p.rows().find(r => r.title === 'Heated Lift Transducer Malfunction');
    p.openRow(row.id);
    blocks = p.detailComments().map(el => el.textContent);
    assert(blocks.some(t => t.indexOf('• Impending Stall Warning') !== -1), 'This includes list bulleted');
    p.back();
    row = p.rows().find(r => r.title === 'NO ADC MODES Caution');
    p.openRow(row.id);
    assert(p.detailComments()[0].classList.contains('note'), 'NO ADC condition sentence uses the note layout');
    p.back();
    p.clickTab('emergency');
    row = p.rows().find(r => r.title === 'FUEL LOW LEFT Warning');
    p.openRow(row.id);
    const cond = p.detailComments().find(el => el.textContent.indexOf('less than 1 gallon') !== -1);
    assert(cond && cond.classList.contains('note'), 'FUEL LOW condition sentence uses the note layout');
  });

  test('D13: prose paragraphs are never bold; only short headings over a body are', () => {
    const fs = require('fs');
    const path = require('path');
    const html = fs.readFileSync(path.join(__dirname, '..', 'pwa', 'index.html'), 'utf8');
    assert(/\.comment\.bar\{[^}]*font-weight:700/.test(html), 'bar-flag cause headers render bold');
    const p = loadPage();
    let row = p.rows().find(r => r.title === 'Engine Start (DO-LIST)');
    p.openRow(row.id);
    const warm = p.detailComments().find(el => el.textContent.indexOf('If the engine is warm') !== -1);
    assert(warm, 'warm-engine paragraph found');
    assert(!warm.querySelector('.ctitle2'), 'title-only prose paragraph is not rendered as a bold title');
    assert(warm.querySelector('.cbody'), 'title-only prose paragraph renders as body text');
    p.back();
    row = p.rows().find(r => r.title === 'Ice Protection Preflight');
    p.openRow(row.id);
    const verify = p.detailComments().find(el => el.textContent.indexOf('Verify LH and RH Operation.') !== -1);
    assert(verify && !verify.querySelector('.ctitle2'), 'verify sentence is not bold');
    p.back();
    p.clickTab('emergency');
    row = p.rows().find(r => r.title === 'Unexpected Loss Of Manifold Pressure (MAP)');
    p.openRow(row.id);
    const cause = p.detailComments().find(el => el.textContent.indexOf('1. A leak or rupture') !== -1);
    assert(cause && cause.classList.contains('bar'), 'MAP cause header keeps the bar-flag layout (bold via CSS)');
    const sub = p.detailComments().find(el => el.textContent.indexOf('a. This condition does not usually') !== -1);
    assert(sub && !sub.querySelector('.ctitle2'), 'MAP sub-paragraph is not bold');
  });
}

module.exports = { run };
if (require.main === module) { run(); process.exit(require('./harness').summary() ? 1 : 0); }
