'use strict';
const { loadPage, suite, test, assert, assertEq } = require('./harness');

function run() {
  suite('B. Persistence');

  test('B1: checked state survives a localStorage round-trip into a fresh page', () => {
    const p1 = loadPage();
    p1.clickTab('emergency');
    const wfRow = p1.rows().find(r => r.title === 'Wing Fire In Flight');
    p1.openRow(wfRow.id);
    p1.checkBtn().click();
    p1.checkBtn().click();
    const items = p1.detailItems();
    const checkedIdx = items.filter(i => i.checked).map(i => i.idx);
    assertEq(checkedIdx.length, 2, 'two items checked in page 1');
    const raw = p1.lsRaw();
    assert(raw, 'localStorage written');

    const p2 = loadPage({ seedLocalStorage: { 'sr22t.checklists.v1': raw } });
    // saved tab (emergency) is restored too
    const wfRow2 = p2.rows().find(r => r.title === 'Wing Fire In Flight');
    assert(wfRow2, 'wing fire row visible on restored tab without tab click');
    p2.openRow(wfRow2.id);
    const items2 = p2.detailItems();
    const checkedIdx2 = items2.filter(i => i.checked).map(i => i.idx);
    assertEq(JSON.stringify(checkedIdx2), JSON.stringify(checkedIdx), 'same items checked after reload');
    assertEq(p2.progText(), `2 / ${items2.length} checked`, 'progText after reload');
    assertEq(p2.errors.length, 0, 'no page errors on reload');
  });

  test('B2: state keys are checklist objectIds, never titles', () => {
    const p = loadPage();
    const ids = new Set();
    const titles = new Set();
    for (const tab of ['normal', 'abnormal', 'emergency']) {
      p.clickTab(tab);
      for (const r of p.rows()) { ids.add(r.id); titles.add(r.title); }
    }
    p.clickTab('normal');
    const r0 = p.rows()[0];
    p.openRow(r0.id);
    if (!p.checkBtn().disabled) p.checkBtn().click();
    p.back();
    const st = p.lsState();
    const keys = Object.keys(st.checked);
    assert(keys.length > 0, 'at least one state key');
    for (const k of keys) {
      assert(/^[0-9a-f]{32}$/.test(k), 'key looks like an objectId: ' + k);
      assert(ids.has(k), 'key is a known checklist objectId');
      assert(!titles.has(k), 'key is not a title');
    }
    // stored values are item indices within range
    const n = (() => { p.openRow(r0.id); const c = p.detailItems().length; p.back(); return c; })();
    for (const v of st.checked[r0.id]) assert(Number.isInteger(v) && v >= 0, 'stored index is a non-negative int');
    assert(st.checked[r0.id].length <= n + 100, 'stored indices plausible');
  });

  test('B3: corrupted localStorage does not break the app', () => {
    const p = loadPage({ seedLocalStorage: { 'sr22t.checklists.v1': '{not json!!' } });
    assertEq(p.rows().length, 34, 'list renders despite corrupt state');
    const r = p.rows()[0];
    p.openRow(r.id);
    assert(p.dTitle().length > 0, 'detail renders despite corrupt state');
    p.back();
    const p2 = loadPage({ seedLocalStorage: { 'sr22t.checklists.v1': '{"checked":{"deadbeefdeadbeefdeadbeefdeadbeef":[0,1]},"tab":"bogus"}' } });
    assertEq(p2.rows().length, 34, 'bogus tab falls back to Normal list (34 rows)');
    assertEq(p2.errors.length, 0, 'no page errors with bogus state');
    // non-array / non-integer stored values must be dropped, not crash checkedSet
    const p3 = loadPage();
    const anyId = p3.rows()[0].id;
    const p4 = loadPage({ seedLocalStorage: { 'sr22t.checklists.v1': JSON.stringify({ checked: { [anyId]: 5 }, tab: 'normal' }) } });
    assertEq(p4.rows().length, 34, 'list renders with non-array checked value');
    p4.openRow(anyId);
    assertEq(p4.detailItems().filter(i => i.checked).length, 0, 'non-array value ignored');
    assertEq(p4.errors.length, 0, 'no page errors with non-array value');
  });

  test('B5: resume — an open checklist is persisted and reopened on load', () => {
    const p0 = loadPage();
    const row = p0.rows()[0];
    p0.openRow(row.id);
    assertEq(p0.lsState().open, row.id, 'open id persisted on open');
    p0.back();
    assertEq(p0.lsState().open, null, 'open cleared on back');
    const seed = JSON.stringify({ tab: 'normal', checked: {}, open: row.id });
    const p = loadPage({ seedLocalStorage: { 'sr22t.checklists.v1': seed } });
    assertEq(p.dTitle(), row.title, 'resumed checklist title matches');
    assert(p.detailItems().length > 0, 'resumed checklist items rendered');
    assertEq(p.errors.length, 0, 'no page errors on resume');
  });

  test('B7: theme cycles Auto -> Night -> Day, persists, applies on load', () => {
    const p = loadPage();
    // jsdom reports prefers-color-scheme: light, so Auto = day here.
    assert(!p.document.body.classList.contains('night'), 'auto starts in day (light system)');
    assertEq(p.$('nightBtnList').textContent, '◐', 'auto glyph shown');
    p.$('nightBtnList').click();
    assert(p.document.body.classList.contains('night'), 'night after first tap');
    assertEq(p.lsState().mode, 'night', 'night mode persisted');
    assertEq(p.$('nightBtnDetail'), null, 'no theme button in the detail header');
    p.$('nightBtnList').click();
    assert(!p.document.body.classList.contains('night'), 'day after second tap');
    assertEq(p.lsState().mode, 'day', 'day mode persisted');
    p.$('nightBtnList').click();
    assertEq(p.lsState().mode, 'auto', 'back to auto on third tap');
    const seed = JSON.stringify({ tab: 'normal', checked: {}, mode: 'night' });
    const p2 = loadPage({ seedLocalStorage: { 'sr22t.checklists.v1': seed } });
    assert(p2.document.body.classList.contains('night'), 'forced night applied on load');
    assertEq(p2.errors.length, 0, 'no page errors');
  });

  test('B8: landing step offers Ditching + Emergency Landing chooser; choice jumps; Back returns', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const row = p.rows().find(r => r.title === 'Engine Failure in Flight');
    assert(row, 'source checklist row found');
    p.openRow(row.id);
    assertEq(p.dTitle(), 'Engine Failure in Flight', 'source open');
    const link = p.document.querySelector('#detailContent .linkbtn[data-link]');
    assert(link, 'link pill rendered on the referral step');
    link.click();
    assert(p.$('chooser').classList.contains('show'), 'chooser sheet shown');
    const opts = Array.from(p.document.querySelectorAll('#chooserList .opt'));
    assertEq(opts.length, 2, 'two options offered');
    assert(opts.some(o => o.textContent.includes('Ditching')), 'Ditching offered');
    opts.find(o => o.textContent.includes('Emergency Landing w/o Power')).click();
    assertEq(p.dTitle(), 'Emergency Landing w/o Power', 'jumped to linked checklist');
    p.back();
    assertEq(p.dTitle(), 'Engine Failure in Flight', 'Back returns to the referring checklist');
    const items = p.detailItems();
    assertEq(items.filter(i => i.checked).length, 0, 'using the link did not check anything');
    p.back();
    assert(!p.document.querySelector('#split').classList.contains('show-detail') || p.rows().length > 0, 'second Back reaches the list');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('B9: chooser step offers both targets and jumps to the chosen one', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const row = p.rows().find(r => r.title === 'Engine Partial Power Loss');
    p.openRow(row.id);
    const links = Array.from(p.document.querySelectorAll('#detailContent [data-link]'));
    const chooserLink = links.find(el => el.getAttribute('data-link').split(',').length === 2);
    assert(chooserLink, 'two-target link rendered');
    chooserLink.click();
    assert(p.$('chooser').classList.contains('show'), 'chooser sheet shown');
    const opts = Array.from(p.document.querySelectorAll('#chooserList .opt'));
    assertEq(opts.length, 2, 'two options offered');
    opts.find(o => o.textContent.includes('Ditching')).click();
    assertEq(p.dTitle(), 'Ditching', 'jumped to the chosen checklist');
    assert(!p.$('chooser').classList.contains('show'), 'chooser closed after choice');
    p.back();
    assertEq(p.dTitle(), 'Engine Partial Power Loss', 'Back returns to the referring checklist');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('B10: comment-block link jumps (spin note -> CAPS) and Back returns', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const row = p.rows().find(r => r.title === 'Inadvertent Spin Entry');
    p.openRow(row.id);
    const block = p.document.querySelector('#detailContent .comment[data-link]');
    assert(block, 'linked comment block rendered');
    block.click();
    assertEq(p.dTitle(), 'CAPS Deployment', 'jumped from comment block');
    p.back();
    assertEq(p.dTitle(), 'Inadvertent Spin Entry', 'Back returns to the spin checklist');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('B11: nested jumps unwind one level per Back (cross-tab chain)', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const row = p.rows().find(r => r.title === 'MAIN BUS 2 VOLTS Warning');
    p.openRow(row.id);
    p.document.querySelector('#detailContent .linkbtn[data-link]').click();
    assertEq(p.dTitle(), 'MAIN BUS 1 VOLTS Warning', 'first jump');
    p.document.querySelector('#detailContent .linkbtn[data-link]').click();
    assertEq(p.dTitle(), 'ALTERNATOR 1 CURRENT Caution', 'second jump lands cross-tab in Abnormal');
    p.back();
    assertEq(p.dTitle(), 'MAIN BUS 1 VOLTS Warning', 'Back unwinds one level');
    p.back();
    assertEq(p.dTitle(), 'MAIN BUS 2 VOLTS Warning', 'Back unwinds to the origin');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('B12: chooser Cancel leaves the current checklist untouched', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const row = p.rows().find(r => r.title === 'Engine Partial Power Loss');
    p.openRow(row.id);
    const chooserLink = Array.from(p.document.querySelectorAll('#detailContent [data-link]'))
      .find(el => el.getAttribute('data-link').split(',').length === 2);
    chooserLink.click();
    assert(p.$('chooser').classList.contains('show'), 'chooser shown');
    p.$('chooserCancel').click();
    assert(!p.$('chooser').classList.contains('show'), 'chooser dismissed');
    assertEq(p.dTitle(), 'Engine Partial Power Loss', 'still on the referring checklist');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('B13: tapping the row body of a linked step still checks it (pill vs row)', () => {
    const p = loadPage();
    p.clickTab('emergency');
    const row = p.rows().find(r => r.title === 'Engine Failure in Flight');
    p.openRow(row.id);
    p.tapIdx(13);
    const it = p.detailItems().find(i => i.idx === 13);
    assert(it && it.checked, 'row tap checked the referral step');
    assertEq(p.dTitle(), 'Engine Failure in Flight', 'row tap did not navigate');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('B14: in-progress checklists float to the top of the list, across tabs', () => {
    const p0 = loadPage();
    p0.clickTab('emergency');
    const em = p0.rows()[0];
    const seed = JSON.stringify({ tab: 'normal', checked: { [em.id]: [0] }, open: null });
    const p = loadPage({ seedLocalStorage: { 'sr22t.checklists.v1': seed } });
    const heads = Array.from(p.document.querySelectorAll('.secthead')).map(e => e.textContent);
    assert(heads.some(t => t.indexOf('In progress') === 0), 'In progress header shown on the Normal tab');
    assert(p.document.querySelector('.secthead.inprog'), 'In progress header carries the inprog accent class');
    const ipRow = p.rows().find(r => r.id === em.id);
    assert(ipRow, 'emergency checklist appears in the list while on the Normal tab');
    assert(ipRow.el.textContent.indexOf('1/') !== -1, 'in-progress row shows its progress: ' + ipRow.el.textContent);
    // completing it removes it from the section
    p.openRow(em.id);
    for (let guard = 0; guard < 300; guard++) {
      const it = p.detailItems().find(i => !i.checked);
      if (!it) break;
      p.tapIdx(it.idx);
    }
    assert(p.detailItems().every(i => i.checked), 'checklist completed');
    p.back();
    const heads2 = Array.from(p.document.querySelectorAll('.secthead')).map(e => e.textContent);
    assert(!heads2.some(t => t.indexOf('In progress') === 0), 'In progress header gone once nothing is started');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('B6: a bogus stored open id is ignored', () => {
    const seed = JSON.stringify({ tab: 'normal', checked: {}, open: 'deadbeefdeadbeefdeadbeefdeadbeef' });
    const p = loadPage({ seedLocalStorage: { 'sr22t.checklists.v1': seed } });
    assertEq(p.detailItems().length, 0, 'no detail items for bogus open id');
    assertEq(p.rows().length, 34, 'list renders normally');
    assertEq(p.errors.length, 0, 'no page errors');
  });
}

module.exports = { run };
if (require.main === module) { run(); process.exit(require('./harness').summary() ? 1 : 0); }
