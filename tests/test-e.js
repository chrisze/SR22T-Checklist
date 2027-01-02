'use strict';
/* Data integrity: source.json vs the DATA baked into the built page. */
const fs = require('fs');
const path = require('path');
const { suite, test, assert, assertEq } = require('./harness');

function extractData(html) {
  const m = html.match(/const DATA = (\{.*\});\nconst BUILD_V = '([0-9]+\.[0-9]+)';/s);
  if (!m) throw new Error('DATA block not found in built page');
  return { data: JSON.parse(m[1]), buildV: m[2] };
}

function run() {
  suite('E. Data integrity');
  const src = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'source.json'), 'utf8'));
  const html = fs.readFileSync(path.join(__dirname, '..', 'pwa', 'index.html'), 'utf8');
  const { data, buildV } = extractData(html);

  const srcCls = [];
  for (const g of src.payload.groups) for (const sg of g.items) for (const cl of sg.items) srcCls.push({ g, sg, cl });
  const pageCls = [];
  for (const g of data.groups) for (const sec of g.sections) for (const cl of sec.checklists) pageCls.push({ g, sec, cl });

  test('E1: counts reconcile (172 checklists / 1689 steps / 1135 checkable / 554 comments)', () => {
    let steps = 0, check = 0, comm = 0;
    for (const { cl } of srcCls) for (const it of cl.items) {
      steps++;
      if (it.type === 'comment') comm++; else check++;
    }
    assertEq(srcCls.length, 172, "source checklists");
    assertEq(steps, 1689, "source steps");
    assertEq(check, 1135, "source checkable");
    assertEq(comm, 554, 'source comments');
    let pSteps = 0, pCheck = 0, pComm = 0;
    for (const { cl } of pageCls) for (const it of cl.items) {
      pSteps++;
      if (it.c) pComm++; else pCheck++;
    }
    assertEq(pageCls.length, 172, "page checklists");
    assertEq(pSteps, steps, 'page steps == source steps');
    assertEq(pCheck, check, 'page checkable == source checkable');
    assertEq(pComm, comm, 'page comments == source comments');
    assertEq(data.name, src.payload.metadata.name, 'set name carried through');
  });

  test('E2: every source checklist appears in the page with same id, title, tab, section, item count', () => {
    const byId = new Map(pageCls.map(x => [x.cl.id, x]));
    for (const { g, sg, cl } of srcCls) {
      const hit = byId.get(cl.objectId);
      assert(hit, 'page has checklist ' + cl.objectId);
      assertEq(hit.cl.title, cl.title.trim(), 'title for ' + cl.title);
      assertEq(hit.g.type, g.groupType, 'tab for ' + cl.title);
      assertEq(hit.sec.title, sg.title.trim(), 'section for ' + cl.title);
      assertEq(hit.cl.items.length, cl.items.length, 'item count for ' + cl.title);
    }
    assertEq(byId.size, srcCls.length, 'no extra checklists in page');
  });

  test('E3: all objectIds unique (checklists and steps)', () => {
    const ids = new Set();
    let dup = 0;
    for (const { cl } of srcCls) {
      if (ids.has(cl.objectId)) dup++;
      ids.add(cl.objectId);
      for (const it of cl.items) {
        if (ids.has(it.objectId)) dup++;
        ids.add(it.objectId);
      }
    }
    assertEq(dup, 0, 'duplicate objectIds');
    assertEq(ids.size, 172 + 1689, "total unique ids");
  });

  test('E4: no empty titles where content is required', () => {
    for (const { cl } of srcCls) {
      assert(cl.title && cl.title.trim(), 'checklist title non-empty');
      for (const it of cl.items) {
        const t = (it.title || '').trim(), d = (it.detail || '').trim(), n = (it.note || '').trim();
        if (it.type === 'comment') {
          assert(t || d, `comment in "${cl.title}" has neither title nor detail`);
        } else {
          assert(t, `checkable step in "${cl.title}" has empty title`);
        }
        assert(t || d || n, `step in "${cl.title}" is entirely empty`);
      }
    }
  });

  test('E5: exactly 59 mi flags in source and in page data', () => {
    let s = 0;
    for (const { cl } of srcCls) for (const it of cl.items) if (it.mi) s++;
    assertEq(s, 59, 'source mi flags');
    let pg = 0;
    for (const { cl } of pageCls) for (const it of cl.items) if (it.m) pg++;
    assertEq(pg, 59, 'page mi flags');
  });

  test('E6: slash rule — titles with an unspaced slash are only the two known abbreviations', () => {
    const bad = [];
    for (const { cl } of srcCls) {
      const t = cl.title;
      for (let i = 0; i < t.length; i++) {
        if (t[i] === '/' && (t[i - 1] !== ' ' || t[i + 1] !== ' ')) { bad.push(t); break; }
      }
    }
    assertEq(JSON.stringify(bad.sort()),
      JSON.stringify(['AP/PFD DIF ADC Caution', 'AP/PFD DIF AHRS Caution', 'Emergency Landing w/o Power']),
      'unspaced-slash titles (AP/PFD DIF AHRS Caution is the verbatim CAS annunciation, renamed per Christoph 2027-01-01)');
  });

  test('E7: version.txt matches the baked BUILD_V', () => {
    const vt = fs.readFileSync(path.join(__dirname, '..', 'pwa', 'version.txt'), 'utf8').trim();
    assertEq(vt, buildV, 'version.txt vs BUILD_V');
    const vf = fs.readFileSync(path.join(__dirname, '..', 'VERSION'), 'utf8').trim();
    assertEq(vf, buildV, 'VERSION file vs BUILD_V');
    assert(/^\d{5}\.\d+$/.test(buildV), 'BUILD_V follows the [julian].[revision] scheme: ' + buildV);
  });

  test('E8: linked checklists — 30 tagged steps, every target resolves, no self-links', () => {
    const ids = new Set(srcCls.map(({ cl }) => cl.objectId));
    let tagged = 0;
    for (const { cl } of srcCls) {
      for (const it of cl.items) {
        if (!it.link) continue;
        tagged++;
        const targets = Array.isArray(it.link) ? it.link : [it.link];
        assert(targets.length >= 1 && targets.length <= 3, 'link arity 1..3');
        for (const t of targets) {
          assert(ids.has(t), `link target ${t} exists (from ${cl.title})`);
          assert(t !== cl.objectId, `no self-link in ${cl.title}`);
        }
      }
    }
    assertEq(tagged, 30, 'tagged steps in source');
    // the page data must carry the same links ("l" key)
    let pTagged = 0;
    for (const { cl } of pageCls) for (const it of cl.items) if (it.l) pTagged++;
    assertEq(pTagged, 30, 'tagged steps in page data');
  });

  test('E10: hidden detail view cannot intercept touches (scroll-after-Back fix)', () => {
    const html = fs.readFileSync(path.join(__dirname, '..', 'pwa', 'index.html'), 'utf8');
    assert(/#detailView\{[^}]*pointer-events:none/.test(html),
      'base #detailView rule disables pointer events while hidden');
    assert(/#split\.show-detail #detailView\{[^}]*pointer-events:auto/.test(html),
      'shown detail view re-enables pointer events');
    assert(/\.linkbtn\{[^}]*width:44px;height:44px/.test(html), 'link pill is 44px');
    assert(/\.chevdraw\{[^}]*rotate\(45deg\)/.test(html), 'link chevron is CSS-drawn and centered');
  });

  test('E11: rows carry no standing background transition (resume-fade fix)', () => {
    const html = fs.readFileSync(path.join(__dirname, '..', 'pwa', 'index.html'), 'utf8');
    const rowRule = html.match(/\.row\{[^}]*\}/);
    assert(rowRule && rowRule[0].indexOf('transition') === -1,
      'base .row rule has no transition (a standing one fades the iOS resume repaint)');
    assert(/\.row\.tapped\{[^}]*transition:none/.test(html),
      '.row.tapped keeps transition:none (flash appears instantly)');
    assert(/\.row\.fading\{[^}]*transition:background-color \.4s/.test(html),
      '.row.fading carries the fade transition for flash dismissal only');
  });

  test('E12: advisory headers (Note/Caution/Warning) render capitalized and centered in the note layout (web style only)', () => {
    const html = fs.readFileSync(path.join(__dirname, '..', 'pwa', 'index.html'), 'utf8');
    assert(/\.comment\.note\.adv \.ctitle2\{[^}]*text-align:center[^}]*text-transform:uppercase/.test(html),
      'adv header rule centers and uppercases the header word');
    assert(html.indexOf('isAdv') !== -1, 'renderer tags advisory note blocks with the adv class');
    assert(/\.comment \.cdetail\{[^}]*text-align:left/.test(html),
      'explanatory note body text is left-aligned in every comment layout');
  });

  test('E9: .fmd export round-trips against source.json (export_fmd.py --check)', () => {
    const { execFileSync } = require('child_process');
    const out = execFileSync('python3',
      [path.join(__dirname, '..', 'export_fmd.py'), '--check'],
      { encoding: 'utf8', timeout: 60000 });
    assert(out.indexOf('OK: export round-trips (172 checklists, 1689 steps)') !== -1,
      'export check output: ' + out.trim());
  });
}

module.exports = { run };
if (require.main === module) { run(); process.exit(require('./harness').summary() ? 1 : 0); }
