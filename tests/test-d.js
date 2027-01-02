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
}

module.exports = { run };
if (require.main === module) { run(); process.exit(require('./harness').summary() ? 1 : 0); }
