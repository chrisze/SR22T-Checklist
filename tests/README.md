# SR22T Checklist PWA — test harness

Black-box tests that drive the **built** page (`../pwa/index.html`) in jsdom
through real DOM events. Run after every build:

```
cd tests
node run-all.js        # suites A–E (behavioral + data integrity)
python3 content_scan.py  # suite G, report-only content scan -> content-scan.txt
```

- `harness.js` — jsdom loader + tiny test framework. jsdom gaps stubbed in
  `beforeParse`: `Element.prototype.scrollTo`, `window.scrollTo`, `confirm`
  (test-controlled via `window.__confirmAnswer`), `alert`. Real browsers have
  these natively; the stubs are harness-only.
- `test-a.js` — core flows: open all 177 checklists, tap/Check/Skip/uncheck/
  Reset/completion/Reset All.
- `test-b.js` — localStorage persistence, objectId keys, corrupt-state hardening.
- `test-c.js` — search known cases on real data.
- `test-d.js` — edge cases: 7 prose (0-checkable) checklists, longest checklist,
  rapid double-tap, single-item checklist, tab/search interplay.
- `test-e.js` — source.json vs baked page DATA reconciliation, id uniqueness,
  mi-flag count, slash rule, version consistency.
- Suite F (PWA/static) is verified by hand: manifest JSON parses, both weserv
  icon URLs return 200 `image/png`, sw.js cache name is
  `sr22t-checklists-<build timestamp>`, `version.txt` == baked `BUILD_V`,
  standalone HTML contains zero external references.
