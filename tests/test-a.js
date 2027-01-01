'use strict';
const { loadPage, suite, test, assert, assertEq } = require('./harness');

function allChecklists(p) {
  const out = [];
  for (const tab of ['normal', 'abnormal', 'emergency']) {
    p.clickTab(tab);
    for (const r of p.rows()) out.push({ tab, id: r.id, title: r.title });
  }
  return out;
}

function run() {
  suite('A. Core flows');
  const p = loadPage();
  const all = allChecklists(p);

  test('A0: 171 checklists enumerated across 3 tabs', () => {
    assertEq(all.length, 171, "total");
    assertEq(all.filter(x => x.tab === 'normal').length, 34, 'normal');
    assertEq(all.filter(x => x.tab === 'abnormal').length, 78, 'abnormal');
    assertEq(all.filter(x => x.tab === 'emergency').length, 59, 'emergency');
  });

  test('A1: sweep — open all 171, title matches, pointer/progress sane, back works', () => {
    for (const c of all) {
      p.clickTab(c.tab);
      p.openRow(c.id);
      assertEq(p.dTitle(), c.title, 'title for ' + c.id);
      const items = p.detailItems();
      const n = items.length;
      const m = p.progText().match(/^(\d+) \/ (\d+) checked$/);
      assert(m, 'progText format for ' + c.title + ': ' + p.progText());
      assertEq(Number(m[2]), n, 'progText total for ' + c.title);
      if (n > 0) {
        const cur = p.currentIdx();
        assert(items.some(i => i.idx === cur), 'a current item exists for ' + c.title);
        assert(!items.find(i => i.idx === cur).checked, 'current item is unchecked for ' + c.title);
      } else {
        assert(p.checkBtn().disabled && p.skipBtn().disabled, 'buttons disabled for prose ' + c.title);
      }
      p.back();
      assert(!p.isDetailShown(), 'back returns to list for ' + c.title);
    }
    assertEq(p.errors.length, 0, 'page errors: ' + p.errors.join('; '));
  });

  test('A2: tap checks + advances; Check button checks current; progress text/bar update', () => {
    p.clickTab('emergency');
    const wf = all.find(c => c.title === 'Wing Fire In Flight');
    p.openRow(wf.id);
    p.$('dReset').click();
    const items = p.detailItems();
    assert(items.length >= 3, 'wing fire has >=3 checkable');
    const first = items[0].idx;
    assertEq(p.currentIdx(), first, 'pointer starts at first checkable');
    p.tapIdx(first);
    let now = p.detailItems();
    assert(now.find(i => i.idx === first).checked, 'tapped item is checked');
    assertEq(p.progText(), `1 / ${items.length} checked`, 'progText after 1 check');
    assertEq(p.$('progFill').style.width, Math.round(100 / items.length) + '%', 'prog bar width');
    const cur = p.currentIdx();
    assert(cur !== first && !now.find(i => i.idx === cur).checked, 'pointer advanced to next unchecked');
    p.checkBtn().click();
    now = p.detailItems();
    assert(now.find(i => i.idx === cur).checked, 'Check button checked the current item');
    assertEq(p.progText(), `2 / ${items.length} checked`, 'progText after Check button');
    p.back();
  });

  test('A3: Skip advances without checking (incl. wrap-around from last)', () => {
    p.clickTab('emergency');
    const wf = all.find(c => c.title === 'Wing Fire In Flight');
    p.openRow(wf.id);
    p.$('dReset').click();
    const items = p.detailItems();
    const start = p.currentIdx();
    p.skipBtn().click();
    assertEq(p.detailItems().filter(i => i.checked).length, 0, 'skip checks nothing');
    assert(p.currentIdx() !== start, 'skip advanced pointer');
    // one skip already done above; items.length - 1 more completes the cycle -> wraps to first checkable
    for (let k = 0; k < items.length - 1; k++) p.skipBtn().click();
    assertEq(p.currentIdx(), items[0].idx, 'skip wraps to first checkable');
    assertEq(p.detailItems().filter(i => i.checked).length, 0, 'still nothing checked after wrap');
    p.back();
  });

  test('A4: tapping a checked item unchecks it and makes it current', () => {
    p.clickTab('emergency');
    const wf = all.find(c => c.title === 'Wing Fire In Flight');
    p.openRow(wf.id);
    p.$('dReset').click();
    const items = p.detailItems();
    p.tapIdx(items[0].idx);
    p.tapIdx(items[1].idx);
    assertEq(p.progText(), `2 / ${items.length} checked`, 'two checked');
    p.tapIdx(items[0].idx); // uncheck first
    const now = p.detailItems();
    assert(!now.find(i => i.idx === items[0].idx).checked, 'item unchecked');
    assertEq(p.currentIdx(), items[0].idx, 'unchecked item becomes current');
    assertEq(p.progText(), `1 / ${items.length} checked`, 'progText decremented');
    p.back();
  });

  test('A5: completion — banner shows, Check disabled + label Done, list row shows Done', () => {
    p.clickTab('emergency');
    const spin = all.find(c => c.title === 'Inadvertent Spin Entry');
    p.openRow(spin.id);
    p.$('dReset').click();
    let guard = 0;
    while (!p.checkBtn().disabled && guard++ < 50) p.checkBtn().click();
    const items = p.detailItems();
    assert(items.every(i => i.checked), 'all items checked');
    assert(p.bannerShown(), 'completion banner visible');
    assert(p.checkBtn().disabled, 'Check disabled at 100%');
    assertEq(p.checkBtn().textContent, 'Done ✓', 'Check label at completion');
    assertEq(p.progText(), `${items.length} / ${items.length} checked`, 'progText at completion');
    p.back();
    const row = p.rows().find(r => r.id === spin.id);
    assert(/Done/.test(row.el.textContent), 'list row shows Done');
    // cleanup for other tests
    p.openRow(spin.id);
    p.$('dReset').click();
    p.back();
  });

  test('A6: unchecking after completion hides banner and re-enables Check', () => {
    p.clickTab('emergency');
    const spin = all.find(c => c.title === 'Inadvertent Spin Entry');
    p.openRow(spin.id);
    let guard = 0;
    while (!p.checkBtn().disabled && guard++ < 50) p.checkBtn().click();
    assert(p.bannerShown(), 'banner at completion');
    const items = p.detailItems();
    p.tapIdx(items[0].idx);
    assert(!p.bannerShown(), 'banner hidden after uncheck');
    assert(!p.checkBtn().disabled, 'Check re-enabled after uncheck');
    p.$('dReset').click();
    p.back();
  });

  test('A7: Reset clears only the open checklist', () => {
    p.clickTab('emergency');
    const wf = all.find(c => c.title === 'Wing Fire In Flight');
    const spin = all.find(c => c.title === 'Inadvertent Spin Entry');
    p.openRow(spin.id); p.checkBtn().click(); p.back();
    p.openRow(wf.id);
    p.$('dReset').click(); // isolate from earlier tests' Wing Fire state
    p.checkBtn().click(); p.checkBtn().click();
    assertEq(p.progText().startsWith('2 /'), true, 'wing fire 2 checked');
    p.$('dReset').click();
    assertEq(p.progText().startsWith('0 /'), true, 'wing fire reset to 0');
    assertEq(p.currentIdx(), p.detailItems()[0].idx, 'pointer back at first item after reset');
    p.back();
    const st = p.lsState();
    assertEq((st.checked[spin.id] || []).length, 1, 'other checklist state untouched');
    p.openRow(spin.id); p.$('dReset').click(); p.back();
  });

  test('A8: Reset All honours confirm() answer', () => {
    p.clickTab('normal');
    const first = p.rows()[0];
    p.openRow(first.id);
    if (!p.checkBtn().disabled) p.checkBtn().click();
    p.back();
    assert(Object.keys(p.lsState().checked).length > 0, 'state non-empty before Reset All');
    p.window.__confirmAnswer = false;
    p.$('resetAll').click();
    assert(Object.keys(p.lsState().checked).length > 0, 'cancel keeps state');
    p.window.__confirmAnswer = true;
    p.$('resetAll').click();
    assertEq(Object.keys(p.lsState().checked).length, 0, 'confirm clears all state');
  });
}

module.exports = { run };
if (require.main === module) { run(); process.exit(require('./harness').summary() ? 1 : 0); }
