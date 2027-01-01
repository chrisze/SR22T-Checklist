'use strict';
/* Loads the BUILT pwa/index.html into jsdom and drives the real app JS
   through DOM events only (black-box). Accommodations for jsdom gaps
   (scrollTo, confirm) are stubbed in beforeParse — real browsers have
   these natively, so stubs are harness-only, not app changes. */
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const PAGE = fs.readFileSync(path.join(__dirname, '..', 'pwa', 'index.html'), 'utf8');
const URL = 'https://chrisze.github.io/SR22T-Checklist/';

function loadPage(opts = {}) {
  const errors = [];
  const dom = new JSDOM(PAGE, {
    url: URL,
    runScripts: 'dangerously',
    pretendToBeVisual: true,
    beforeParse(window) {
      // jsdom lacks element scrolling; the app calls scrollTo for cosmetics only.
      window.Element.prototype.scrollTo = function () {};
      window.scrollTo = function () {};
      // confirm() is test-controlled.
      window.__confirmAnswer = opts.confirmAnswer !== undefined ? opts.confirmAnswer : true;
      window.confirm = () => window.__confirmAnswer;
      window.alert = () => {};
      if (opts.seedLocalStorage) {
        for (const [k, v] of Object.entries(opts.seedLocalStorage)) {
          window.localStorage.setItem(k, v);
        }
      }
      window.addEventListener('error', e => errors.push(String(e.message || e.error)));
    },
  });
  const { window } = dom;
  const { document } = window;
  const $ = id => document.getElementById(id);
  const api = {
    dom, window, document, $, errors,
    clickTab(type) {
      document.querySelector(`#tabs button[data-tab="${type}"]`).click();
    },
    rows() {
      return Array.from(document.querySelectorAll('#listContent [data-open]')).map(r => ({
        id: r.getAttribute('data-open'),
        title: (r.querySelector('.grow') ? r.querySelector('.grow').childNodes[0].textContent : r.textContent).trim(),
        el: r,
      }));
    },
    openRow(id) {
      const r = document.querySelector(`#listContent [data-open="${id}"]`);
      if (!r) throw new Error('row not found for ' + id);
      r.click();
    },
    detailItems() {
      return Array.from(document.querySelectorAll('#detailContent .item')).map(el => ({
        idx: Number(el.getAttribute('data-idx')),
        checked: el.classList.contains('checked'),
        current: el.classList.contains('current'),
        mi: el.classList.contains('mi'),
        el,
      }));
    },
    detailComments() {
      return Array.from(document.querySelectorAll('#detailContent .comment'));
    },
    currentIdx() {
      const c = document.querySelector('#detailContent .item.current');
      return c ? Number(c.getAttribute('data-idx')) : -1;
    },
    progText() { return $('progText').textContent; },
    bannerShown() { return $('completeBanner').classList.contains('show'); },
    checkBtn() { return $('dCheck'); },
    skipBtn() { return $('dSkip'); },
    tapIdx(idx) {
      const el = document.querySelector(`#detailContent .item[data-idx="${idx}"]`);
      if (!el) throw new Error('no item idx ' + idx);
      el.click();
    },
    back() { $('backBtn').click(); },
    setSearch(q) {
      const inp = $('search');
      inp.value = q;
      inp.dispatchEvent(new window.Event('input', { bubbles: true }));
    },
    lsRaw() { return window.localStorage.getItem('sr22t.checklists.v1'); },
    lsState() { return JSON.parse(window.localStorage.getItem('sr22t.checklists.v1') || '{}'); },
    isDetailShown() { return $('split').classList.contains('show-detail'); },
    dTitle() { return $('dTitle').textContent; },
  };
  return api;
}

/* tiny test framework */
const results = [];
let currentSuite = '';
function suite(name) { currentSuite = name; }
function test(name, fn) {
  try {
    fn();
    results.push({ suite: currentSuite, name, ok: true });
    console.log(`  PASS ${name}`);
  } catch (e) {
    results.push({ suite: currentSuite, name, ok: false, err: e.message });
    console.log(`  FAIL ${name}: ${e.message}`);
  }
}
function assert(cond, msg) { if (!cond) throw new Error(msg || 'assertion failed'); }
function assertEq(a, b, msg) {
  if (a !== b) throw new Error(`${msg || 'not equal'}: expected ${JSON.stringify(b)}, got ${JSON.stringify(a)}`);
}
function summary() {
  const by = {};
  for (const r of results) {
    by[r.suite] = by[r.suite] || { pass: 0, fail: 0 };
    by[r.suite][r.ok ? 'pass' : 'fail']++;
  }
  console.log('\n==== SUMMARY ====');
  let tp = 0, tf = 0;
  for (const [s, c] of Object.entries(by)) {
    console.log(`${s}: ${c.pass} passed, ${c.fail} failed`);
    tp += c.pass; tf += c.fail;
  }
  console.log(`TOTAL: ${tp} passed, ${tf} failed`);
  return tf;
}

module.exports = { loadPage, suite, test, assert, assertEq, summary };
