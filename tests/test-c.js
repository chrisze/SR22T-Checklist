'use strict';
const { loadPage, suite, test, assert, assertEq } = require('./harness');

function searchTitles(p, q) {
  p.setSearch(q);
  return p.rows().map(r => r.title);
}

function run() {
  suite('C. Search');
  const p = loadPage();

  test('C1: "ic" -> 13 results, includes Ice Protection Preflight, excludes any "Rich" title', () => {
    const t = searchTitles(p, 'ic');
    assertEq(t.length, 13, 'ic result count: ' + t.join(' | '));
    assert(t.includes('Ice Protection Preflight'), 'includes Ice Protection Preflight');
    assert(!t.some(x => /rich/i.test(x)), 'no result title contains "Rich": ' + t.filter(x => /rich/i.test(x)));
  });

  test('C2: "IPS failure" and "failure IPS" -> all four IPS fail/failure checklists (fail group)', () => {
    const want = JSON.stringify(['IPS QUANTITY FAIL Caution', 'Ice Protection System (IPS) Failure', 'IPS CONTROL FAIL Warning', 'IPS QUANTITY FAIL Warning']);
    assertEq(JSON.stringify(searchTitles(p, 'IPS failure')), want, 'IPS failure');
    assertEq(JSON.stringify(searchTitles(p, 'failure IPS')), want, 'failure IPS');
  });

  test('C3: "air speed" and "airspeed" return identical result sets', () => {
    const a = searchTitles(p, 'air speed');
    const b = searchTitles(p, 'airspeed');
    assert(a.length > 0, 'airspeed has results');
    assertEq(JSON.stringify(a), JSON.stringify(b), 'split vs combined word equivalence');
  });

  test('C4: "valve auto" -> exactly FUEL VALVE AUTO FAIL Caution', () => {
    assertEq(JSON.stringify(searchTitles(p, 'valve auto')), JSON.stringify(['FUEL VALVE AUTO FAIL Caution']), 'valve auto');
  });

  test('C5: broad query "ice" spans all 3 tabs; "fire" is emergency-only in this data', () => {
    // Verified against source data with an independent matcher: "ice" hits
    // all three tabs (11 checklists); "fire" hits only Emergency (5) —
    // no Normal/Abnormal title or section name contains a fire* word.
    p.setSearch('ice');
    const chips = new Set(Array.from(p.document.querySelectorAll('#listContent .chip')).map(c =>
      c.className.replace('chip chip-', '')));
    assert(chips.has('normal'), 'ice: has normal results: ' + [...chips]);
    assert(chips.has('abnormal'), 'ice: has abnormal results: ' + [...chips]);
    assert(chips.has('emergency'), 'ice: has emergency results: ' + [...chips]);
    p.setSearch('fire');
    const fireChips = new Set(Array.from(p.document.querySelectorAll('#listContent .chip')).map(c =>
      c.className.replace('chip chip-', '')));
    assertEq(JSON.stringify([...fireChips]), JSON.stringify(['emergency']), 'fire results are all emergency');
    assertEq(p.rows().length, 5, 'fire result count');
    p.setSearch('');
  });

  test('C7: variant "secure"/"securing" -> exactly Securing Airplane', () => {
    assertEq(JSON.stringify(searchTitles(p, 'secure')), JSON.stringify(['Securing Airplane']), 'secure');
    assertEq(JSON.stringify(searchTitles(p, 'securing')), JSON.stringify(['Securing Airplane']), 'securing');
  });

  test('C8: misspelling "break" finds the brakes checklist; "ice" and "icing" agree', () => {
    assert(searchTitles(p, 'break').includes('Landing With Failed Brakes'), 'break -> brakes');
    assertEq(JSON.stringify(searchTitles(p, 'brake')), JSON.stringify(searchTitles(p, 'break')), 'brake == break result set');
    const ice = searchTitles(p, 'ice'), icing = searchTitles(p, 'icing');
    assertEq(JSON.stringify(ice), JSON.stringify(icing), 'ice == icing result set');
    assert(icing.includes('Ice Protection Preflight') && icing.includes('Inadvertent Icing Encounter'), 'icing hits both ice checklists');
    const bat = searchTitles(p, 'battery');
    assert(bat.length > 0, 'battery finds checklists');
    assertEq(JSON.stringify(searchTitles(p, 'batery')), JSON.stringify(bat), 'batery == battery result set');
    assertEq(JSON.stringify(searchTitles(p, 'bat')), JSON.stringify(bat), 'bat == battery result set');
  });

  test('C9: abbreviations/synonyms: heading, weather, quantity, lost', () => {
    // HDG MISCOMP Caution was deleted 2027-01-01 (not in the AFM); 'heading' now resolves via the content fallback
    assertEq(JSON.stringify(searchTitles(p, 'heading')), JSON.stringify(['Before Taxi', 'Inadvertent IMC Encounter', 'AP/PFD DIF AHRS Caution', 'SFD PITCH MISCOMPARE Caution', 'SFD ROLL MISCOMPARE Caution']), 'heading -> content fallback set');
    assertEq(JSON.stringify(searchTitles(p, 'weather')), JSON.stringify(['Cold Wx Engine Start (DO-LIST)', 'Hot Weather Operation']), 'weather -> Wx + Weather');
    assert(searchTitles(p, 'quantity').includes('OXYGEN QTY LOW Caution'), 'quantity -> QTY');
    const lost = searchTitles(p, 'lost');
    assert(lost.includes('Loss of Reliable Airspeed Indication') && lost.length >= 5, 'lost -> Loss titles: ' + lost.length);
  });

  test('C10: misspelling "decent" finds the descent checklists', () => {
    const t = searchTitles(p, 'decent');
    assert(t.includes('AUTO DESCENT Warning') && t.includes('Emergency Descent'), 'decent -> descent: ' + t.join(' | '));
  });

  test('C6: empty and whitespace-only queries restore the tab list', () => {
    p.clickTab('abnormal');
    p.setSearch('fire');
    assert(p.rows().length < 79, 'search narrows list');
    p.setSearch('');
    assertEq(p.rows().length, 79, 'empty query restores abnormal tab list');
    assert(!/Search results/.test(p.document.querySelector('#listContent').textContent), 'no search header after clear');
    p.setSearch('fire');
    p.setSearch('   ');
    assertEq(p.rows().length, 79, 'whitespace query restores tab list');
    p.setSearch('');
  });

  test('C7: punctuation-only query does not crash and matches nothing', () => {
    const t = searchTitles(p, '!!!');
    assertEq(t.length, 0, 'punctuation-only query should match no checklists, got ' + t.length);
    assert(/No checklists match/.test(p.document.querySelector('#listContent').textContent), 'shows no-results message');
    assertEq(p.errors.length, 0, 'no page errors');
    p.setSearch('');
  });

  test('C8: nonsense word query -> no results, no crash', () => {
    const t = searchTitles(p, 'zzzzqqq');
    assertEq(t.length, 0, 'no results for nonsense');
    p.setSearch('');
  });

  test('C9: tapping a search result opens the right checklist', () => {
    p.setSearch('wing fire');
    const rows = p.rows();
    assertEq(rows.length, 1, 'one wing fire result');
    p.openRow(rows[0].id);
    assertEq(p.dTitle(), 'Wing Fire In Flight', 'opened checklist title');
    p.back();
    p.setSearch('');
  });

  test('C10: case-insensitivity — "WING FIRE" == "wing fire"', () => {
    const a = searchTitles(p, 'WING FIRE');
    const b = searchTitles(p, 'wing fire');
    assertEq(JSON.stringify(a), JSON.stringify(b), 'case-insensitive');
    p.setSearch('');
  });

  test('C11: clear (X) button clears the query on pointerdown', () => {
    p.setSearch('');
    const full = p.rows().length;
    p.setSearch('ice');
    assert(p.rows().length < full, 'search narrows the list');
    const ev = new p.window.Event('pointerdown', { bubbles: true, cancelable: true });
    p.$('clearSearch').dispatchEvent(ev);
    assertEq(p.$('search').value, '', 'query cleared');
    assertEq(p.rows().length, full, 'full list for the current tab restored');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('C16: tapping the search box puts the cursor at the END of existing text', () => {
    const inp = p.$('search');
    p.setSearch('icing');
    inp.setSelectionRange(0, 0);
    inp.dispatchEvent(new p.window.Event('focus', { bubbles: true }));
    assertEq(inp.selectionStart, 5, 'focus moves the caret to the end');
    inp.setSelectionRange(1, 1);
    inp.dispatchEvent(new p.window.Event('click', { bubbles: true }));
    assertEq(inp.selectionStart, 5, 'click moves the caret to the end');
    p.setSearch('');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('C17: "autopilot" and "ap" -> the 4 AP checklists only (no "approach" prefix collision)', () => {
    const want = JSON.stringify(['AP MISCOMPARE Caution', 'AP/PFD DIF ADC Caution', 'AP/PFD DIF AHRS Caution', 'AFCS Malfunction (Autopilot, ESP, Trim, Flaps, Throttle, Mixture)']);
    assertEq(JSON.stringify(searchTitles(p, 'autopilot')), want, 'autopilot results');
    assertEq(JSON.stringify(searchTitles(p, 'ap')), want, 'ap results');
    assertEq(p.errors.length, 0, 'no page errors');
  });

  test('C18: content fallback — "surge"/"surging" find the 3 checklists whose items mention surging', () => {
    const want = JSON.stringify(['MANIFOLD PRESSURE Caution', 'MANIFOLD PRESSURE Warning', 'Overboost / Pressure Relief Valve']);
    assertEq(JSON.stringify(searchTitles(p, 'surging')), want, 'surging results (content fallback)');
    assertEq(JSON.stringify(searchTitles(p, 'surge')), want, 'surge results (surge/surging variant group)');
    const rows = p.rows();
    assert(rows[0].el.textContent.includes('matches:'), 'fallback rows annotate the matching item');
    assertEq(JSON.stringify(searchTitles(p, 'manifold')), JSON.stringify(['MANIFOLD PRESSURE Caution', 'MANIFOLD PRESSURE Warning', 'Unexpected Loss Of Manifold Pressure (MAP)']), 'title matches do not trigger the fallback');
    assertEq(p.errors.length, 0, 'no page errors');
  });
}

module.exports = { run };
if (require.main === module) { run(); process.exit(require('./harness').summary() ? 1 : 0); }
