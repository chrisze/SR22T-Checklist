#!/usr/bin/env python3
"""Build a single self-contained offline HTML checklist page from the decrypted ForeFlight .fmd JSON (/tmp/pt.json)."""
import json, pathlib, datetime, re

SRC = pathlib.Path(__file__).parent / 'source.json'
OUT = pathlib.Path(__file__).parent.parent / 'your_files/SR22T-Checklists.html'

obj = json.load(open(SRC))
payload = obj['payload']
name = payload['metadata']['name']

LABELS = {'normal': 'Normal', 'abnormal': 'Abnormal', 'emergency': 'Emergency'}

groups = []
n_cl = n_steps = n_check = n_comment = 0
for g in payload['groups']:
    gtype = g['groupType']
    sections = []
    for sg in g['items']:
        checklists = []
        for cl in sg['items']:
            items = []
            for it in cl['items']:
                d = {'t': (it.get('title') or '').strip()}
                detail = (it.get('detail') or '').strip()
                note = (it.get('note') or '').strip()
                if detail:
                    d['d'] = detail
                if note:
                    d['n'] = note
                if it.get('type') == 'comment':
                    d['c'] = 1
                    n_comment += 1
                else:
                    n_check += 1
                if it.get('mi'):
                    d['m'] = 1
                if it.get('bar'):
                    d['b'] = 1
                if it.get('link'):
                    d['l'] = it['link']
                items.append(d)
                n_steps += 1
            checklists.append({'id': cl['objectId'], 'title': cl['title'].strip(), 'items': items})
            n_cl += 1
        sections.append({'title': sg['title'].strip(), 'checklists': checklists})
    groups.append({'type': gtype, 'label': LABELS[gtype], 'sections': sections})

data = {'name': name, 'groups': groups}
data_json = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

# Build version scheme (Christoph, 2027-01-01): [Julian date].[revision],
# e.g. 27001.1 = first build on day 001 of 2027. The revision increments
# per build within a day and resets to 1 on a new day. Baked into the
# page as a string, written to version.txt, shown in the list header.
# The page probes version.txt whenever it comes to the foreground and
# reloads itself when the server's version string differs.
VF = pathlib.Path(__file__).parent / 'VERSION'
_now = datetime.datetime.now()
_julian = '%02d%03d' % (_now.year % 100, _now.timetuple().tm_yday)
_prev = VF.read_text().strip() if VF.exists() else ''
_m = re.match(r'^(\d{5})\.(\d+)$', _prev)
_rev = int(_m.group(2)) + 1 if (_m and _m.group(1) == _julian) else 1
BUILD_V = '%s.%d' % (_julian, _rev)
VF.write_text(BUILD_V)

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#17334d">
<title>__NAME__ — Checklists</title>
<style>
html{-webkit-text-size-adjust:100%;text-size-adjust:100%;}
*{box-sizing:border-box;margin:0;padding:0;}
html,body{height:100%;}
/* iOS standalone viewport bug (WebKit 313800): with viewport-fit=cover +
   black-translucent, WebKit reports innerHeight/dvh one status-bar strip
   (62px here) short of the screen. 100vh in standalone resolves against
   the full screen and iOS grows the viewport to match shortly after
   launch. Fix per LivingSparks10/ios-pwa-status-bar-gap + pi-web #547. */
@media (display-mode: standalone), (display-mode: fullscreen){
  html,body{height:100vh;}
  #split{height:100vh;}
}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:#17334d;color:#111;overscroll-behavior:none;touch-action:manipulation;-webkit-tap-highlight-color:transparent;}
#split{position:fixed;inset:0;overflow:hidden;background:#17334d;}
#track{position:relative;height:100%;}
.view{position:absolute;inset:0;display:flex;flex-direction:column;background:#17334d;visibility:hidden;}
#listView{visibility:visible;z-index:1;}
#detailView{z-index:2;opacity:0;visibility:hidden;pointer-events:none;transition:opacity .25s ease,visibility 0s linear .25s;}
#split.show-detail #detailView{opacity:1;visibility:visible;pointer-events:auto;transition:opacity .25s ease;}
#detailPlaceholder{display:none;}
.scroll{flex:1;overflow-y:auto;-webkit-overflow-scrolling:touch;background:#fff;}
/* Always bounce: when a checklist's content fits the screen exactly,
   iOS gives the scroller no travel and no rubber-band — the pane feels
   nailed down. Forcing the content 1px taller than the viewport gives
   it a hair of travel, so it always bounces like a native list. */
#detailContent,#listContent{min-height:calc(100% + 1px);}
/* ---------- header ---------- */
.topbar{background:linear-gradient(#21425f,#17334d);color:#fff;padding-top:env(safe-area-inset-top);}
.topbar .title{text-align:center;font-size:19px;font-weight:600;padding:12px 12px 10px;}
.searchbox{flex:1;min-width:0;display:flex;align-items:center;gap:8px;background:#fff;border-radius:10px;height:46px;padding:0 6px 0 12px;}
.searchbox svg{flex:none;width:19px;height:19px;fill:#8a97a3;display:block;}
#search{flex:1;min-width:0;height:100%;border:none;outline:none;background:transparent;color:#111;font-size:17px;padding:0;-webkit-appearance:none;appearance:none;border-radius:0;}
#search::-webkit-search-cancel-button,#search::-webkit-search-decoration{-webkit-appearance:none;appearance:none;display:none;}
#clearSearch{flex:none;width:32px;height:32px;border:none;border-radius:50%;background:#c7d0d8;color:#fff;font-size:18px;line-height:1;padding:0;display:none;cursor:pointer;}
/* Keyboard up: the search box docks directly above the results list
   (right over the "Search results" header), vertically centered in a
   full-width navy band that fully covers the tab bar underneath.
   Band and box positions come from JS-measured CSS variables. */
#listView.searching::before{content:'';position:absolute;left:0;right:0;top:var(--bandTop,0px);height:60px;background:#0d1b29;z-index:39;}
#listView.searching #searchForm{position:absolute;top:var(--dockTop,0px);left:12px;right:12px;z-index:40;box-shadow:0 6px 20px rgba(0,0,0,.4);}

/* ---------- tabs ---------- */
.tabbar{background:#0d1b29;padding:6px 8px calc(6px + 0px);}
.tabs{display:flex;background:#000;border-radius:10px;overflow:hidden;}
.tabs button{flex:1;min-width:0;border:none;background:transparent;color:#fff;font-size:16px;font-weight:600;padding:11px 2px;cursor:pointer;}
.tabs button.sel-normal{background:#fff;color:#111;}
.tabs button.sel-abnormal{background:#f2b544;color:#111;}
.tabs button.sel-emergency{background:#d84a35;color:#fff;}
/* ---------- list ---------- */
.secthead{background:#e9eff4;color:#63798c;font-size:15px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;padding:14px 16px 10px;border-bottom:1px solid #d7dfe6;}
.secthead .cat{float:right;letter-spacing:.03em;}
.secthead.t-abnormal{background:#f7e2a0;color:#7a5b12;}
.secthead.t-emergency{background:#f6c5bf;color:#8c2f28;}
.secthead.inprog{background:#ffe066;color:#664d03;border-bottom-color:#e0b73c;}
.secthead.inprog::before{content:'';display:inline-block;width:8px;height:8px;border-radius:50%;background:currentColor;margin-right:9px;vertical-align:2px;}
.comment.t-abnormal{background:#f7e2a0;color:#7a5b12;}
.comment.t-emergency{background:#f6c5bf;color:#8c2f28;}
.row{display:flex;align-items:center;gap:10px;width:100%;text-align:left;border:none;border-bottom:1px solid #dde3e8;padding:15px 16px;font-size:17px;cursor:pointer;color:#111;}
.row.tapped{background:#c9d6e4;transition:none;}
.row.fading{transition:background-color .4s ease;}
.row .grow{flex:1;min-width:0;}
.row .sub{display:block;font-size:13px;color:#7c8a96;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.row .prog{font-size:14px;color:#7c8a96;white-space:nowrap;}
.row .prog.done{color:#2e9e4f;font-weight:700;}
.row .chev{color:#b9c6cf;font-size:22px;line-height:1;}
.tint-normal{background:#ffffff;}
.tint-abnormal{background:#fff6dc;}
.tint-emergency{background:#fdeceb;}
.chip{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;border-radius:6px;padding:2px 6px;margin-left:8px;vertical-align:2px;}
.chip-normal{background:#e8edf1;color:#54687a;}
.chip-abnormal{background:#f7df9e;color:#7a5a00;}
.chip-emergency{background:#f6c1bb;color:#8c2318;}
.noresults{padding:34px 20px;text-align:center;color:#63798c;font-size:16px;background:#fff;}
/* ---------- bottom bars ---------- */
.bottombar{background:#17334d;padding:10px 12px calc(10px + env(safe-area-inset-bottom));display:flex;align-items:center;gap:10px;}
.btn{border:none;border-radius:8px;font-size:17px;font-weight:700;padding:14px 18px;cursor:pointer;min-width:0;}
.btn-reset{background:#9aa3ab;color:#fff;}
.btn-skip{background:#f0a13c;color:#fff;flex:1;}
.btn-check{background:#35b558;color:#fff;flex:1;}
.btn:disabled{opacity:.45;}
#resetAll{height:46px;padding-top:0;padding-bottom:0;}
.topbar .countnote{color:#9fb4c6;font-size:13px;text-align:center;padding:0 12px 9px;max-width:920px;margin:0 auto;}
/* ---------- detail ---------- */
.detailhead{background:linear-gradient(#21425f,#17334d);color:#fff;padding-top:env(safe-area-inset-top);}
.detailhead .bar{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:10px;padding:10px 12px 4px;}
.backbtn{justify-self:start;border:none;background:#0d1b29;color:#fff;font-size:16px;font-weight:600;border-radius:8px;padding:10px 14px;cursor:pointer;}
.detailhead .hgroup{flex:1;min-width:0;text-align:center;}
.detailhead .ctitle{font-size:18px;font-weight:700;line-height:1.2;}
.detailhead .csub{font-size:13px;color:#c8d6e2;margin-top:2px;}
.detailhead .progwrap{padding:8px 12px 12px;display:flex;align-items:center;gap:10px;}
.progtrack{flex:1;height:5px;border-radius:3px;background:#0d1b29;overflow:hidden;}
.progfill{height:100%;background:#35b558;width:0%;transition:width .2s;}
.progtext{font-size:13px;color:#c8d6e2;white-space:nowrap;}
.completebanner{display:none;background:#e5f6ea;color:#1d7a38;font-size:16px;font-weight:700;text-align:center;padding:13px 16px;border-bottom:1px solid #cdeeda;}
.completebanner.show{display:block;}
.item{display:flex;gap:12px;width:100%;text-align:left;border:none;border-bottom:1px solid #dde3e8;padding:14px 16px;cursor:pointer;align-items:center;background:#ffffff;}
.item.tint-abnormal{background:#fff6dc;}
.item.tint-emergency{background:#fdeceb;}
.item.tint-normal{background:#ffffff;}
.item .circle{flex:none;width:27px;height:27px;border:2px solid #aeb9c2;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;font-size:16px;font-weight:700;background:transparent;}
.item.checked .circle{background:#34a853;border-color:#34a853;}
.item .main{flex:1;min-width:0;}
.item .line{display:flex;gap:12px;align-items:center;}
.item .challenge{flex:1;min-width:0;font-size:17px;color:#111;white-space:pre-line;}
.item .response{flex:none;max-width:47%;font-size:15px;font-weight:600;color:#3d4b57;text-align:right;text-transform:uppercase;line-height:1.3;white-space:pre-line;}
.item.mi .challenge{font-weight:700;}
.item.mi .response{font-weight:700;}
.item .note{font-size:14px;color:#7a8794;margin-top:5px;line-height:1.35;white-space:pre-wrap;}
.item.checked .challenge{color:#77828c;}
.item.checked .response{color:#9aa6af;}
.item.current{background:#00a0e0;}
.item.current .challenge{color:#fff;}
.item.current .response{color:#fff;}
.item.current .note{color:#dff3ff;}
.item.current .circle{border-color:#fff;}
.item.current.checked .circle{background:#34a853;border-color:#fff;}
@keyframes flashpulse{0%{box-shadow:inset 0 0 0 3px #f2b544;}100%{box-shadow:inset 0 0 0 0 transparent;}}
.item.flash{animation:flashpulse 1.4s ease-out 2;}
.comment{background:#e9eff4;color:#5f7688;padding:13px 16px;border-bottom:1px solid #d7dfe6;font-size:15px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;text-align:center;line-height:1.35;}
.comment .cdetail{display:block;margin-top:5px;font-weight:400;letter-spacing:0;text-transform:none;font-size:15px;color:#54687a;white-space:pre-wrap;text-align:left;}
.comment.note{text-align:left;text-transform:none;letter-spacing:0;}
.comment.bar{text-align:left;text-transform:none;font-weight:700;letter-spacing:0;}
.comment.note .ctitle2{font-weight:700;color:#43586a;}
.comment.note .cbody{display:block;font-weight:400;color:#54687a;white-space:pre-wrap;}
.comment.note.adv .ctitle2{display:block;text-align:center;text-transform:uppercase;letter-spacing:.04em;}
/* ---------- linked checklists ---------- */
.linkbtn{flex:none;width:36px;height:36px;border-radius:50%;background:#17334d;color:#fff;display:flex;align-items:center;justify-content:center;}
.linkbtn .chevdraw{width:11px;height:11px;border-top:3.5px solid currentColor;border-right:3.5px solid currentColor;transform:translateX(-3.9px) rotate(45deg);}
.item.current .linkbtn{background:#fff;color:#00a0e0;}
.comment.linked{cursor:pointer;}
.comment .linkchev{float:right;font-size:20px;font-weight:700;opacity:.6;margin-left:10px;line-height:1.2;}
#chooser{position:fixed;inset:0;background:rgba(4,10,16,.55);display:none;align-items:flex-end;justify-content:center;z-index:60;}
#chooser.show{display:flex;}
#chooser .sheet{background:#fff;width:100%;max-width:560px;border-radius:16px 16px 0 0;padding:10px 12px calc(12px + env(safe-area-inset-bottom));}
#chooser .sheettitle{font-size:14px;font-weight:700;color:#63798c;text-transform:uppercase;letter-spacing:.05em;text-align:center;padding:8px 0 10px;}
#chooser .opt{display:block;width:100%;text-align:left;border:none;background:#eef3f7;border-radius:10px;padding:15px 16px;font-size:17px;font-weight:600;color:#111;margin-bottom:8px;cursor:pointer;}
#chooser .opt .sub{display:block;font-size:13px;color:#63798c;font-weight:400;margin-top:2px;}
#chooserCancel{display:block;width:100%;border:none;background:transparent;color:#0077b6;font-size:17px;font-weight:700;padding:13px;cursor:pointer;}
body.night .linkbtn{background:#2c4a63;}
body.night .item.current .linkbtn{background:#fff;color:#0b4a73;}
body.night #chooser .sheet{background:#0d141b;}
body.night #chooser .opt{background:#16222d;color:#d7e1ea;}
body.night #chooser .opt .sub{color:#71879a;}
body.night #chooser .sheettitle{color:#71879a;}
/* ---------- night mode ---------- */
.topbar{position:relative;}
.nightbtn{width:38px;height:38px;border-radius:50%;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.08);color:#ffe1a8;font-size:19px;line-height:1;cursor:pointer;display:flex;align-items:center;justify-content:center;padding:0;}
.topbar .nightbtn{position:absolute;right:12px;top:calc(env(safe-area-inset-top) + 8px);}
body.night{color-scheme:dark;background:#05080b;}
body.night #split,body.night .view{background:#05080b;}
body.night .topbar,body.night .detailhead{background:#0a1219;}
body.night .tabbar{background:#04070a;}
body.night .tabs button.sel-normal{background:#33475e;color:#e6eef5;}
body.night .tabs button.sel-abnormal{background:#6e5518;color:#ffe9b0;}
body.night .tabs button.sel-emergency{background:#6e241c;color:#ffd9d2;}
body.night .scroll{background:#05080b;}
body.night .secthead{background:#0b1218;color:#6d8296;border-bottom-color:#16212c;}
body.night .secthead.t-abnormal{background:#191304;color:#b98e35;}
body.night .secthead.t-emergency{background:#1a0b09;color:#b05548;}
body.night .secthead.inprog{background:#2e2305;color:#ffd94d;border-bottom-color:#57460f;}
body.night .row{color:#c3cfd9;border-bottom-color:#141e27;}
body.night .tint-normal,body.night .item.tint-normal{background:#0a0f14;}
body.night .tint-abnormal,body.night .item.tint-abnormal{background:#141003;}
body.night .tint-emergency,body.night .item.tint-emergency{background:#150a09;}
body.night .row .sub,body.night .row .prog{color:#5f7282;}
body.night .row .prog.done{color:#35a05a;}
body.night .row .chev{color:#2c4252;}
body.night .row.tapped{background:#22384e;}
body.night .chip-normal{background:#1a2632;color:#8ba0b3;}
body.night .chip-abnormal{background:#2a2008;color:#d3a94f;}
body.night .chip-emergency{background:#2b100d;color:#d97a6c;}
body.night .noresults{background:#05080b;color:#6d8296;}
body.night .searchbox{background:#101820;}
body.night #search{color:#d7e1ea;}
body.night .searchbox svg{fill:#5f7282;}
body.night #clearSearch{background:#2a3947;}
body.night #listView.searching::before{background:#04070a;}
body.night .bottombar{background:#0a1219;}
body.night .btn-reset{background:#26313c;color:#c3cfd9;}
body.night .btn-skip{background:#9c6414;color:#ffe9c4;}
body.night .btn-check{background:#1e7a3c;color:#d9f5e0;}
body.night .backbtn{background:#131e28;color:#d7e1ea;}
body.night .progtrack{background:#000000;}
body.night .progfill{background:#2fa84f;}
body.night .progtext{color:#7d92a5;}
body.night .topbar .countnote{color:#5f7282;}
body.night .completebanner{background:#0a2013;color:#4cc26e;border-bottom-color:#12351f;}
body.night .item{border-bottom-color:#141e27;}
body.night .item .challenge{color:#ccd6df;}
body.night .item .response{color:#93a7b8;}
body.night .item .note{color:#66798a;}
body.night .item .circle{border-color:#4a5d6e;}
body.night .item.checked .circle{background:#237a3c;border-color:#237a3c;}
body.night .item.checked .challenge{color:#5d6d7a;}
body.night .item.checked .response{color:#4d5d69;}
body.night .item.current{background:#0b4a73;}
body.night .item.current .note{color:#bfe0f2;}
body.night .comment{background:#0d141b;color:#71879a;border-bottom-color:#16212c;}
body.night .comment .cdetail{color:#66798a;}
body.night .comment.note .ctitle2{color:#93a7b8;}
body.night .comment.t-abnormal{background:#241a05;color:#c49a3f;}
body.night .comment.t-emergency{background:#230d0a;color:#cf6f60;}
body.night #detailPlaceholder{background:#05080b;color:#5f7282;}
/* ---------- wide screens / iPad ---------- */
.topbar .title{max-width:920px;margin:0 auto;}
.tabs{max-width:920px;margin:0 auto;}
#listContent,#detailContent,.completebanner{max-width:920px;margin:0 auto;}
.detailhead .bar,.detailhead .progwrap{max-width:920px;margin:0 auto;width:100%;}
.barinner{flex:1;min-width:0;max-width:920px;margin:0 auto;width:100%;display:flex;align-items:center;gap:10px;}
@media (min-width:700px){
  .row{font-size:18px;padding:17px 20px;}
  .item{padding:16px 20px;}
  .item .challenge{font-size:18px;}
  .item .response{font-size:16px;}
  .secthead{font-size:16px;padding:16px 20px 11px;}
  .comment{font-size:16px;}
  .tabs button{font-size:17px;padding:13px 2px;}
}
/* ---------- iPad: master / detail, no transition ---------- */
@media (min-width:768px) and (min-height:601px){
  #track{display:flex;}
  #listView,#detailView{position:relative;inset:auto;visibility:visible;opacity:1;transition:none;pointer-events:auto;}
  #listView{flex:0 0 375px;border-right:1px solid #0a1622;}
  #detailView{flex:1;min-width:0;}
  .backbtn{display:none;}
  #detailView.empty .detailhead,#detailView.empty .scroll,#detailView.empty .bottombar{display:none;}
  #detailView.empty #detailPlaceholder{display:flex;flex:1;align-items:center;justify-content:center;background:#fff;color:#63798c;font-size:17px;}
  .topbar .title,.tabs,#listContent,#detailContent,.completebanner,.detailhead .bar,.detailhead .progwrap,.barinner{max-width:none;}
}
</style>
</head>
<body>

<div id="split">
<div id="track">
<div class="view" id="listView">
  <div class="topbar">
    <div class="title">__NAME__</div>
    <div class="countnote" id="countNote"></div>
    <button class="nightbtn" id="nightBtnList" aria-label="Toggle night mode">☾</button>
  </div>
  <div class="tabbar">
    <div class="tabs" id="tabs">
      <button data-tab="normal">Normal</button>
      <button data-tab="abnormal">Abnormal</button>
      <button data-tab="emergency">Emergency</button>
    </div>
  </div>
  <div class="scroll" id="listScroll"><div id="listContent"></div></div>
  <div class="bottombar"><div class="barinner">
    <button class="btn btn-reset" id="resetAll">Reset All</button>
    <form class="searchbox" id="searchForm" role="search">
      <svg viewBox="0 0 24 24"><path d="M15.5 14h-.79l-.28-.27a6.5 6.5 0 1 0-.7.7l.27.28v.79l5 4.99L20.49 19zm-6 0A4.5 4.5 0 1 1 14 9.5 4.5 4.5 0 0 1 9.5 14z"/></svg>
      <input id="search" type="search" placeholder="Search checklists…" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search">
      <button id="clearSearch" type="button" aria-label="Clear search">×</button>
    </form>
  </div></div>
</div>

<div class="view empty" id="detailView">
  <div id="detailPlaceholder">Select a checklist</div>
  <div class="detailhead">
    <div class="bar">
      <button class="backbtn" id="backBtn">Back</button>
      <div class="hgroup">
        <div class="ctitle" id="dTitle"></div>
      </div>
      <div></div>
    </div>
    <div class="progwrap">
      <div class="progtrack"><div class="progfill" id="progFill"></div></div>
      <div class="progtext" id="progText"></div>
    </div>
  </div>
  <div class="scroll" id="detailScroll">
    <div class="completebanner" id="completeBanner">✓ Checklist complete</div>
    <div id="detailContent"></div>
  </div>
  <div class="bottombar"><div class="barinner">
    <button class="btn btn-reset" id="dReset">Reset</button>
    <button class="btn btn-skip" id="dSkip">Skip</button>
    <button class="btn btn-check" id="dCheck">Check</button>
  </div></div>
</div>
</div>
</div>

<div id="chooser"><div class="sheet">
  <div class="sheettitle">Open checklist</div>
  <div id="chooserList"></div>
  <button id="chooserCancel">Cancel</button>
</div></div>

<script>
const DATA = __DATA__;
const BUILD_V = __VERSION__;
const LS_KEY = 'sr22t.checklists.v1';
let state = {tab:'normal', checked:{}, open:null, mode:'auto'};
try{ const s = JSON.parse(localStorage.getItem(LS_KEY) || '{}');
  if(s.checked && typeof s.checked === 'object'){
    /* Keep only well-formed entries: known checklist id -> array of
       non-negative integer item indices. Anything else is dropped so a
       corrupt or foreign stored state can never wedge rendering. */
    const valid = {};
    DATA.groups.forEach(g => g.sections.forEach(sec => sec.checklists.forEach(cl => { valid[cl.id] = 1; })));
    Object.keys(s.checked).forEach(k => {
      if(valid[k] && Array.isArray(s.checked[k])) state.checked[k] = s.checked[k].filter(i => Number.isInteger(i) && i >= 0);
    });
    if(typeof s.open === 'string' && valid[s.open]) state.open = s.open;
  }
  if(s.tab && DATA.groups.some(g => g.type === s.tab)) state.tab = s.tab;
  if(s.mode === 'auto' || s.mode === 'night' || s.mode === 'day') state.mode = s.mode;
}catch(e){}
function save(){ try{ localStorage.setItem(LS_KEY, JSON.stringify({checked:state.checked, tab:state.tab, open:state.open, mode:state.mode})); }catch(e){} }

const CL = {};
let totalChecklists = 0;
DATA.groups.forEach(g => g.sections.forEach(sec => sec.checklists.forEach(cl => {
  CL[cl.id] = {cl:cl, type:g.type, label:g.label, section:sec.title};
  totalChecklists++;
})));

let openId = null, pointer = -1, flashIdx = -1;

const $ = id => document.getElementById(id);
const splitEl = $('split');
const splitMQ = window.matchMedia('(min-width: 768px) and (min-height: 601px)');
const listView = $('listView'), detailView = $('detailView');
const listContent = $('listContent'), listScroll = $('listScroll');
const detailContent = $('detailContent'), detailScroll = $('detailScroll');
const searchInput = $('search'), clearBtn = $('clearSearch');

function esc(s){ return String(s==null?'':s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function fmtD(d){
  const lines = String(d).split('\n');
  const capsList = lines.length >= 2 && lines.every(l => !l.trim() || (/[A-Z]/.test(l) && !/[a-z]/.test(l)));
  const shortList = lines.length >= 2 && lines.every(l => !l.trim() || (l.length <= 45 && !/\.\s*$/.test(l.trim()) && !/^\d+\.\s/.test(l)));
  return lines.map(l => {
    const e = esc(l);
    if (/^\d+\.\s/.test(l)) return '<b>' + e + '</b>';
    if ((capsList || shortList) && l.trim()) return '• ' + e;
    return e;
  }).join('\n');
}
function norm(s){ return String(s||'').toLowerCase(); }
function checkedSet(id){ return new Set(state.checked[id] || []); }
function storeChecked(id, set){ state.checked[id] = Array.from(set).sort((a,b)=>a-b); save(); }
function checkableIdx(cl){ const r=[]; cl.items.forEach((it,i)=>{ if(!it.c) r.push(i); }); return r; }
function firstUnchecked(cl, set){ const ci = checkableIdx(cl); for(const i of ci){ if(!set.has(i)) return i; } return -1; }
function nextUncheckedAfter(cl, set, from){ const ci = checkableIdx(cl); for(const i of ci){ if(i>from && !set.has(i)) return i; } return firstUnchecked(cl, set); }
function nextCheckableAfter(cl, from){ const ci = checkableIdx(cl); for(const i of ci){ if(i>from) return i; } return ci.length ? ci[0] : -1; }

/* ---------------- list view ---------------- */
function progressHTML(id, cl){
  const set = checkedSet(id); const total = checkableIdx(cl).length;
  if(total && set.size >= total) return '<span class="prog done">✓ Done</span>';
  if(set.size) return '<span class="prog">' + set.size + '/' + total + '</span>';
  return '';
}
function rowHTML(cl, type, sub){
  return '<button class="row tint-' + type + '" data-open="' + cl.id + '">' +
    '<span class="grow">' + esc(cl.title) + (sub ? '<span class="sub">' + esc(sub) + '</span>' : '') + '</span>' +
    progressHTML(cl.id, cl) + '<span class="chev">›</span></button>';
}
function renderTabs(){
  document.querySelectorAll('#tabs button').forEach(b => {
    b.className = (b.dataset.tab === state.tab) ? ('sel-' + state.tab) : '';
  });
}
function renderList(){
  renderTabs();
  const q = norm(searchInput.value.trim());
  clearBtn.style.display = searchInput.value ? 'block' : 'none';
  let html = '';
  if(q){
    const results = searchChecklists(q);
    html += '<div class="secthead">Search results<span class="cat">' + results.length + ' found</span></div>';
    if(!results.length){
      html += '<div class="noresults">No checklists match &ldquo;' + esc(searchInput.value.trim()) + '&rdquo;</div>';
    } else {
      results.forEach(r => {
        const meta = CL[r.cl.id];
        const sub = meta.label + ' · ' + meta.section + (r.itemTitle ? ' · matches: ' + r.itemTitle : '');
        html += '<button class="row tint-' + meta.type + '" data-open="' + r.cl.id + '" data-focus="' + (r.itemIdx==null?'':r.itemIdx) + '">' +
          '<span class="grow">' + esc(r.cl.title) + '<span class="chip chip-' + meta.type + '">' + meta.label + '</span>' +
          '<span class="sub">' + esc(sub) + '</span></span>' + progressHTML(r.cl.id, r.cl) + '<span class="chev">›</span></button>';
      });
    }
    $('countNote').textContent = results.length + ' of ' + totalChecklists + ' checklists';
  } else {
    /* In progress: started but unfinished checklists from ALL tabs,
       floated to the top so an interrupted flow is one tap to resume. */
    const inProg = [];
    for(const id in CL){
      const meta = CL[id], total = checkableIdx(meta.cl).length;
      if(!total) continue;
      const n = checkedSet(id).size;
      if(n > 0 && n < total) inProg.push(meta);
    }
    if(inProg.length){
      html += '<div class="secthead inprog">In progress<span class="cat">' + inProg.length + ' started</span></div>';
      inProg.forEach(meta => {
        const sub = meta.label + ' · ' + meta.section;
        html += '<button class="row tint-' + meta.type + '" data-open="' + meta.cl.id + '">' +
          '<span class="grow">' + esc(meta.cl.title) + '<span class="chip chip-' + meta.type + '">' + meta.label + '</span>' +
          '<span class="sub">' + esc(sub) + '</span></span>' + progressHTML(meta.cl.id, meta.cl) + '<span class="chev">›</span></button>';
      });
    }
    const g = DATA.groups.find(x => x.type === state.tab);
    g.sections.forEach(sec => {
      html += '<div class="secthead' + (g.type !== 'normal' ? ' t-' + g.type : '') + '">' + esc(sec.title) + '</div>';
      sec.checklists.forEach(cl => { html += rowHTML(cl, g.type, ''); });
    });
    $('countNote').textContent = totalChecklists + ' checklists · ' + DATA.name + ' · v' + BUILD_V;
  }
  listContent.innerHTML = html;
  /* iOS-table-style tap feedback: the opened row stays highlighted in
     split view; on the phone it flashes on return, then fades out. */
  const markId = splitMQ.matches ? openId : flashRowId;
  if(markId){
    const row = listContent.querySelector('[data-open="' + markId + '"]');
    if(row){
      row.classList.add('tapped');
      if(!splitMQ.matches){
        flashRowId = null;
        setTimeout(() => dismissTap(row), 120);
      }
    } else if(!splitMQ.matches) flashRowId = null;
  }
}
/* Word-variation dictionary (approved by Christoph 2027-01-01): groups
   of equivalent words — word forms, abbreviations/synonyms, and common
   misspellings. Query and title words are canonicalized to the group's
   first word before prefix matching, so any member finds any other.
   Curated only, no fuzzy matching: "ic" still cannot match "rich".
   ALT is deliberately NOT grouped with altitude (ALT = alternator). */
const VARIANT_GROUPS = [
  ['secure','securing','secured'], ['land','landing','landings'],
  ['fail','fails','failed','failure','failures','fault'],
  ['start','starts','started','starting','starter'],
  ['takeoff','takeoffs'], ['climb','climbing'],
  ['brake','brakes','braking','break','breaks'],
  ['flap','flaps'], ['stall','stalls','stalled'], ['spin','spins','spinning'],
  ['warning','warnings'], ['caution','cautions'], ['advisory','advisories'],
  ['check','checking'], ['inspection','inspections','inspect'],
  ['preparation','prepare','preparing'], ['departure','depart','departing'],
  ['approach','approaches'],
  ['descent','descend','descending','decent','desent'],
  ['deployment','deploy','deploying'], ['engaged','engage','engaging'],
  ['rejected','reject'], ['balked','balk'], ['reduced','reduce'],
  ['expanded','expand'], ['extended','extend'],
  ['accumulation','accumulate'], ['activating','activate','activated'],
  ['indication','indications','indicate'], ['inhibit','inhibited'],
  ['overheat','overheated','overheating'], ['overboost','overboosted'],
  ['heat','heated'], ['running','run','runs'], ['park','parking'],
  ['taxi','taxiing'], ['brief','briefing'], ['open','opening','opened'],
  ['loss','lost'], ['forced','force'], ['ditching','ditch'],
  ['disagree','disagrees'], ['battery','batteries','battrey','batery','bat'],
  ['alternator','alternators','alternater'], ['door','doors'],
  ['sensor','sensors'], ['display','displays'], ['mode','modes'],
  ['system','systems'], ['condition','conditions'], ['level','levels'],
  ['procedure','procedures'], ['technique','techniques'],
  ['characteristic','characteristics'], ['malfunction','malfunctions'],
  ['operation','operations','operating'], ['ice','icing','iced','iceing'],
  ['qty','quantity'], ['wx','weather'],
  ['emer','emergency','emergencies','emergancy'],
  ['temp','temperature','temprature'], ['prop','propeller','propellor'],
  ['turbo','turbocharger'], ['miscomp','miscompare'],
  ['ap','autopilot'], ['hdg','heading'], ['vert','vertical'],
  ['comms','communication','communications'], ['electric','electrical'],
  ['environment','environmental'], ['auto','automatic'],
  ['airplane','aircraft'], ['windshield','windscreen'],
  ['tire','tires','tyre','tyres'], ['oxygen','o2','oxigen'],
  ['volts','voltage'], ['speed','airspeed'],
  ['pressure','presure'], ['governor','governer'], ['manifold','manafold'],
  ['surge','surging']
];
const CANON = {};
VARIANT_GROUPS.forEach(g => { const head = g.reduce((a, b) => b.length > a.length ? b : a); g.forEach(w => { CANON[w] = head; }); });
const canonWord = w => CANON[w] || w;
function searchChecklists(q){
  /* Prefix word matching over canonicalized words: every query word
     must be a prefix of some word in the checklist title or its section
     name, in any order — "IPS failure" finds "Ice Protection System
     (IPS) Failure", "ic" matches "ice"/"icing" but not "rich", and
     "secure" finds "Securing" via the variation dictionary. */
  const words = q.split(/[^a-z0-9]+/).filter(Boolean).map(canonWord);
  if(!words.length) return []; /* punctuation-only query matches nothing, not everything */
  const out = [];
  DATA.groups.forEach(g => g.sections.forEach(sec => sec.checklists.forEach(cl => {
    const hay = norm(cl.title + ' ' + sec.title).split(/[^a-z0-9]+/).filter(Boolean).map(canonWord);
    /* Tokens include each pair of adjacent words joined, so a combined
       word and its split form match each other: "air speed" finds
       "Airspeed" and "airspeed" finds "Air Speed". */
    const tokens = hay.slice();
    for(let i = 0; i + 1 < hay.length; i++) tokens.push(hay[i] + hay[i + 1]);
    const ok = words.every(w => tokens.some(t => t.startsWith(w)))
      || (words.length > 1 && tokens.some(t => t.startsWith(canonWord(words.join('')))));
    if(ok) out.push({cl:cl, itemIdx:null, itemTitle:''});
  })));
  if(out.length) return out;
  /* Fallback: no title or section matched — search checklist contents.
     A checklist matches when every query word is a prefix of some word
     in its items (challenge, response or note); the first item that
     contains a query word is reported for the row's "matches:" line
     and the open-at-item focus. */
  DATA.groups.forEach(g => g.sections.forEach(sec => sec.checklists.forEach(cl => {
    const union = [];
    let firstIdx = null, firstTitle = '';
    cl.items.forEach((it, idx) => {
      const hay = norm((it.t || '') + ' ' + (it.d || '') + ' ' + (it.n || '')).split(/[^a-z0-9]+/).filter(Boolean).map(canonWord);
      const toks = hay.slice();
      for(let i = 0; i + 1 < hay.length; i++) toks.push(hay[i] + hay[i + 1]);
      for(const t of toks) union.push(t);
      if(firstIdx === null && words.some(w => toks.some(t => t.startsWith(w)))){ firstIdx = idx; firstTitle = it.t || ''; }
    });
    const ok = words.every(w => union.some(t => t.startsWith(w)))
      || (words.length > 1 && union.some(t => t.startsWith(canonWord(words.join('')))));
    if(ok) out.push({cl:cl, itemIdx:firstIdx, itemTitle:firstTitle});
  })));
  return out;
}

/* ---------------- detail view ---------------- */
function clearSearchFocus(){
  if(document.activeElement === searchInput) searchInput.blur();
  const lv = $('listView');
  lv.classList.remove('searching');
  lv.style.removeProperty('--bandTop');
  lv.style.removeProperty('--dockTop');
}
let lastTapId = null, flashRowId = null;
/* Keep the screen awake while a checklist is open (cockpit use: hands
   busy, no dimming mid-procedure). The lock releases itself when the
   page hides; it is re-requested on return and on navigation. */
let wakeLock = null;
async function requestWake(){
  try{
    if('wakeLock' in navigator && !wakeLock){
      wakeLock = await navigator.wakeLock.request('screen');
      wakeLock.addEventListener('release', () => { wakeLock = null; });
    }
  }catch(e){}
}
function releaseWake(){
  if(wakeLock){ try{ wakeLock.release(); }catch(e){} wakeLock = null; }
}
let navStack = [];
function openChecklist(id, focusIdx, keepStack){
  clearSearchFocus();
  if(!keepStack) navStack = [];
  lastTapId = id;
  state.open = id; save();
  requestWake();
  openId = id; flashIdx = (focusIdx==null || focusIdx==='') ? -1 : Number(focusIdx);
  const cl = CL[id].cl, set = checkedSet(id);
  if(flashIdx >= 0 && !cl.items[flashIdx].c) pointer = flashIdx;
  else pointer = firstUnchecked(cl, set);
  detailView.classList.remove('empty');
  renderDetail(true);
  if(!splitMQ.matches) splitEl.classList.add('show-detail');
}
function closeChecklist(){
  clearSearchFocus();
  flashRowId = lastTapId;
  state.open = null; save();
  releaseWake();
  openId = null; flashIdx = -1; pointer = -1;
  splitEl.classList.remove('show-detail');
  detailView.classList.add('empty');
  renderList();
  /* iOS can leave an internal scroller's touch layer detached after the
     keyboard closes; toggling overflow forces it to re-attach. */
  listScroll.style.overflowY = 'hidden';
  requestAnimationFrame(() => { listScroll.style.overflowY = ''; });
}
let bannerWas = false;
function healDetailScroll(){
  /* Same cure as the v39 list fix: force iOS to re-attach the
     scroller's touch layer by toggling overflow for one frame. */
  detailScroll.style.overflowY = 'hidden';
  requestAnimationFrame(() => { detailScroll.style.overflowY = ''; });
}
function renderDetail(scrollNow){
  const meta = CL[openId], cl = meta.cl, set = checkedSet(openId);
  const ci = checkableIdx(cl), done = ci.filter(i => set.has(i)).length;
  $('dTitle').textContent = cl.title;
  $('progFill').style.width = ci.length ? Math.round(done/ci.length*100) + '%' : '0%';
  $('progText').textContent = done + ' / ' + ci.length + ' checked';
  const bannerShow = !!(ci.length && done === ci.length);
  $('completeBanner').className = 'completebanner' + (bannerShow ? ' show' : '');
  /* The banner appearing/disappearing changes the content height
     discontinuously; on a short checklist that transition can wedge
     iOS's scroller (dead pane, no bounce). Heal it on every flip. */
  if(bannerShow !== bannerWas){ bannerWas = bannerShow; healDetailScroll(); }
  $('dCheck').disabled = pointer < 0;
  $('dSkip').disabled = pointer < 0;
  $('dCheck').textContent = pointer < 0 ? 'Done ✓' : 'Check';
  let html = '';
  cl.items.forEach((it, i) => {
    const linkAttr = it.l ? ' data-link="' + (Array.isArray(it.l) ? it.l.join(',') : it.l) + '"' : '';
    if(it.c){
      const isAdvTitle = /^(note|caution|warning)$/i.test((it.t || '').trim());
      const headBody = it.t && it.d && it.t.length <= 70 && !isAdvTitle;
      const condSentence = it.t && !it.d && !/[:.]\s*$/.test(it.t.trim()) && /\b(is|are)\b|\bless than\b|\bgreater than\b|\bnot available\b|\bnot in\b|\bNot (Set|in)\b/.test(it.t);
      const isLong = !it.b && !headBody && ((it.t && it.t.length > 70) || (it.d && it.d.length > 120) || (it.t && !it.d && /\.\s*$/.test(it.t.trim())) || condSentence);
      const chev = it.l ? '<span class="linkchev">›</span>' : '';
      if(isLong){
        const isAdv = /^(note|caution|warning)$/i.test((it.t || '').trim());
        html += '<div class="comment note' + (isAdv ? ' adv' : '') + (meta.type !== 'normal' ? ' t-' + meta.type : '') + (it.m ? ' mi' : '') + (it.l ? ' linked' : '') + '"' + linkAttr + '>' + chev + (it.t ? '<span class="' + ((it.d && it.t.length <= 70) ? 'ctitle2' : 'cbody') + '">' + esc(it.t) + '</span>' : '') +
          (it.d ? '<span class="cdetail">' + fmtD(it.d) + '</span>' : '') + '</div>';
      } else {
        html += '<div class="comment' + (it.b ? ' bar' : '') + (meta.type !== 'normal' ? ' t-' + meta.type : '') + (it.m ? ' mi' : '') + (it.l ? ' linked' : '') + '"' + linkAttr + '>' + chev + esc(it.t) + (it.d ? '<span class="cdetail">' + fmtD(it.d) + '</span>' : '') + '</div>';
      }
    } else {
      const isChecked = set.has(i);
      html += '<button class="item tint-' + meta.type + (isChecked ? ' checked' : '') + (i === pointer ? ' current' : '') + (i === flashIdx ? ' flash' : '') + (it.m ? ' mi' : '') + '" data-idx="' + i + '">' +
        '<span class="circle">' + (isChecked ? '✓' : '') + '</span>' +
        '<span class="main"><span class="line"><span class="challenge">' + esc(it.t) + '</span>' +
        (it.d ? '<span class="response">' + esc(it.d) + '</span>' : '') + '</span>' +
        (it.n ? '<span class="note">' + esc(it.n) + '</span>' : '') + '</span>' +
        (it.l ? '<span class="linkbtn" data-link="' + (Array.isArray(it.l) ? it.l.join(',') : it.l) + '"><span class="chevdraw"></span></span>' : '') + '</button>';
    }
  });
  detailContent.innerHTML = html;
  if(scrollNow){
    const target = detailContent.querySelector('.item.flash') || detailContent.querySelector('.item.current');
    if(target) scrollDetailTo(target, false);
    else detailScroll.scrollTop = 0;
  }
  flashIdx = -1;
}
function scrollDetailTo(target, smooth){
  const r = target.getBoundingClientRect(), c = detailScroll.getBoundingClientRect();
  /* Already fully on screen: do not scroll at all. Issuing a clamped
     smooth scrollTo on a short list (target already visible, nowhere
     to go) can leave iOS's scroller inert — no scroll, no bounce. */
  if(r.top >= c.top - 4 && r.bottom <= c.bottom + 4) return;
  const top = detailScroll.scrollTop + (r.top - c.top) - (detailScroll.clientHeight - r.height) / 2;
  detailScroll.scrollTo({top: Math.max(0, top), behavior: smooth ? 'smooth' : 'auto'});
}
function afterAction(){
  renderDetail(false);
  const target = detailContent.querySelector('.item.current');
  if(target) scrollDetailTo(target, true);
}
function tapItem(i){
  const cl = CL[openId].cl, set = checkedSet(openId);
  if(set.has(i)){ set.delete(i); pointer = i; }
  else { set.add(i); pointer = nextUncheckedAfter(cl, set, i); }
  storeChecked(openId, set); afterAction();
}
function doCheck(){
  if(pointer < 0) return;
  const cl = CL[openId].cl, set = checkedSet(openId);
  set.add(pointer); pointer = nextUncheckedAfter(cl, set, pointer);
  storeChecked(openId, set); afterAction();
}
function doSkip(){
  if(pointer < 0) return;
  const cl = CL[openId].cl;
  pointer = nextCheckableAfter(cl, pointer);
  afterAction();
}
function doReset(){
  state.checked[openId] = []; save();
  const cl = CL[openId].cl; const ci = checkableIdx(cl);
  pointer = ci.length ? ci[0] : -1;
  renderDetail(true);
}

/* ---------------- events ---------------- */
document.querySelectorAll('#tabs button').forEach(b => b.addEventListener('click', () => {
  state.tab = b.dataset.tab; save(); renderList(); listScroll.scrollTop = 0;
}));
searchInput.addEventListener('input', () => { renderList(); listScroll.scrollTop = 0; });

/* Search + keyboard (v18): the shell never resizes (the v8-v14 resize
   attempts fought iOS's own scroll-to-input and lost). While the
   keyboard is up, the search box docks directly above the results
   list — right over the "Search results" header — measured from the
   scroll area's offsetTop; the window scroll is pinned to 0 so iOS
   cannot shift the page. On blur the box returns to the bottom bar. */
searchInput.addEventListener('focus', () => {
  const st = listScroll.offsetTop, lv = $('listView');
  lv.style.setProperty('--bandTop', Math.max(0, st - 60) + 'px');
  lv.style.setProperty('--dockTop', Math.max(0, st - 53) + 'px');
  lv.classList.add('searching');
  setTimeout(() => window.scrollTo(0, 0), 60);
  setTimeout(() => window.scrollTo(0, 0), 350);
});
searchInput.addEventListener('blur', () => {
  const lv = $('listView');
  lv.classList.remove('searching');
  lv.style.removeProperty('--bandTop');
  lv.style.removeProperty('--dockTop');
});
/* Cursor always lands at the END of any existing search text when the
   box is tapped (Christoph, 2027-01-01): iOS otherwise drops the caret
   where the tap landed. 'focus' covers the first tap, 'click' covers
   re-taps while already focused, and the rAF pass runs after iOS's
   own caret placement so the end position wins. */
function searchCaretToEnd(){
  const n = searchInput.value.length;
  if(n){ try{ searchInput.setSelectionRange(n, n); }catch(e){} }
}
function caretEndSoon(){ searchCaretToEnd(); if(window.requestAnimationFrame) requestAnimationFrame(searchCaretToEnd); }
searchInput.addEventListener('focus', caretEndSoon);
searchInput.addEventListener('click', caretEndSoon);
window.addEventListener('scroll', () => {
  if(document.activeElement === searchInput && !splitEl.classList.contains('show-detail') && window.scrollY !== 0) window.scrollTo(0, 0);
}, {passive: true});
/* Self-heal: if a stuck search/keyboard state ever leaves the list
   unscrollable, returning to the app clears it. */
function healScrollState(){
  if(splitEl.classList.contains('show-detail')) healDetailScroll();
  else { clearSearchFocus(); window.scrollTo(0, 0); }
}
window.addEventListener('pageshow', healScrollState);
document.addEventListener('visibilitychange', () => {
  if(document.visibilityState === 'visible'){ healScrollState(); if(openId) requestWake(); }
});
$('searchForm').addEventListener('submit', e => { e.preventDefault(); searchInput.blur(); });
document.addEventListener('gesturestart', e => e.preventDefault());
document.addEventListener('gesturechange', e => e.preventDefault());
document.addEventListener('dblclick', e => e.preventDefault());
/* Clear acts on pointerdown, not click: with the keyboard up, the old
   pointerdown preventDefault (a focus guard) suppressed the click
   entirely, so the X did nothing until the keyboard was down. Now the
   pointerdown itself clears the query and blurs the input, which
   dismisses the keyboard and undocks the search box. */
clearBtn.addEventListener('pointerdown', e => {
  e.preventDefault();
  searchInput.value = '';
  renderList();
  searchInput.blur();
});
/* Dismiss a tap flash with its fade. The fade transition lives only on
   .fading, armed for the dismissal itself: rows carry no standing
   background transition, so an iOS resume repaint snaps straight to the
   row tint instead of fading in from the backdrop (Christoph, 2027-01-01:
   all rows gray, fading to white, when bringing the app from background). */
function dismissTap(row){
  if(!row || !row.classList.contains('tapped')) return;
  row.classList.add('fading');
  void row.offsetWidth;
  row.classList.remove('tapped');
  setTimeout(() => row.classList.remove('fading'), 450);
}
listContent.addEventListener('click', e => {
  const row = e.target.closest('[data-open]');
  if(row){
    /* Highlight only on a real tap that opens a checklist — a touch
       that turns into a scroll never fires click, so rows can no
       longer be left highlighted by scrolling (v43 pointerdown bug). */
    listContent.querySelectorAll('.row.tapped').forEach(r => r.classList.remove('tapped', 'fading'));
    row.classList.add('tapped');
    openChecklist(row.dataset.open, row.dataset.focus);
  }
});
listScroll.addEventListener('scroll', () => {
  if(!splitMQ.matches) listContent.querySelectorAll('.row.tapped').forEach(r => r.classList.remove('tapped', 'fading'));
}, {passive: true});
detailContent.addEventListener('click', e => {
  const lk = e.target.closest('[data-link]');
  if(lk){ goLink(lk.dataset.link.split(',')); return; }
  const item = e.target.closest('.item');
  if(item) tapItem(Number(item.dataset.idx));
});

/* Linked checklists: a step can carry a link to another checklist
   (data "l": one objectId, or an array for a chooser). Jumping pushes
   the current checklist + position on a stack; Back pops it, so Back
   from a jumped-to checklist returns to the referring step, and only
   a Back with an empty stack goes to the list. */
function jumpTo(id){
  if(!CL[id] || id === openId) return;
  navStack.push({id: openId, pointer});
  openChecklist(id, null, true);
}
function goLink(ids){
  if(ids.length === 1) jumpTo(ids[0]);
  else openChooser(ids);
}
function goBack(){
  if(navStack.length){
    const prev = navStack.pop();
    openId = prev.id; pointer = prev.pointer; lastTapId = prev.id;
    state.open = prev.id; save();
    detailView.classList.remove('empty');
    renderDetail(false);
    const t = detailContent.querySelector('.item.current');
    if(t) scrollDetailTo(t, false);
  } else closeChecklist();
}
$('backBtn').addEventListener('click', goBack);

/* Chooser sheet for steps that offer more than one checklist. */
const chooserEl = $('chooser'), chooserList = $('chooserList');
function openChooser(ids){
  chooserList.innerHTML = '';
  ids.forEach(id => {
    const meta = CL[id];
    if(!meta) return;
    const b = document.createElement('button');
    b.className = 'opt';
    b.innerHTML = esc(meta.cl.title) + '<span class="sub">' + esc(meta.label) + '</span>';
    b.addEventListener('click', () => { closeChooser(); jumpTo(id); });
    chooserList.appendChild(b);
  });
  chooserEl.classList.add('show');
}
function closeChooser(){ chooserEl.classList.remove('show'); }
$('chooserCancel').addEventListener('click', closeChooser);
chooserEl.addEventListener('click', e => { if(e.target === chooserEl) closeChooser(); });
$('dCheck').addEventListener('click', doCheck);
$('dSkip').addEventListener('click', doSkip);
$('dReset').addEventListener('click', doReset);
$('resetAll').addEventListener('click', () => {
  if(confirm('Reset all checklists? All check marks will be cleared.')){ state.checked = {}; save(); renderList(); }
});

/* Theme: 'auto' follows the system appearance (prefers-color-scheme,
   which iOS itself can schedule sunset to sunrise); the header button
   cycles Auto -> Night -> Day. Glyph shows the mode: ◐ auto, ☾ night,
   ☀ day. The night palette is the body.night CSS above. */
const schemeMQ = window.matchMedia('(prefers-color-scheme: dark)');
function effectiveNight(){ return state.mode === 'night' || (state.mode === 'auto' && schemeMQ.matches); }
function applyNight(){
  const night = effectiveNight();
  document.body.classList.toggle('night', night);
  const glyph = state.mode === 'auto' ? '◐' : (state.mode === 'night' ? '☾' : '☀');
  document.querySelectorAll('.nightbtn').forEach(b => { b.textContent = glyph; });
  const m = document.querySelector('meta[name="theme-color"]');
  if(m) m.content = night ? '#05080b' : '#17334d';
}
document.querySelectorAll('.nightbtn').forEach(b => b.addEventListener('click', () => {
  state.mode = state.mode === 'auto' ? 'night' : (state.mode === 'night' ? 'day' : 'auto');
  save(); applyNight();
}));
if(schemeMQ.addEventListener) schemeMQ.addEventListener('change', () => { if(state.mode === 'auto') applyNight(); });
applyNight();
renderList();

/* Resume: reopen the checklist that was open when the app was last
   closed or reloaded (e.g. by a self-update), at its first unchecked
   item. state.open was validated against known ids at load. */
if(state.open && CL[state.open]){
  openChecklist(state.open);
  if(splitMQ.matches) renderList();
}

/* Diagnostics only: a tap on the count line reports the raw viewport
   numbers (screen vs window vs shell vs scroll containers).
   Disabled 2027-01-01 at Christoph's request; flip DIAG_ENABLED to
   true to re-enable. */
const DIAG_ENABLED = false;
if(DIAG_ENABLED) $('countNote').addEventListener('click', () => {
  const sp = $('split'), r = sp ? sp.getBoundingClientRect() : null;
  const vv = window.visualViewport;
  const sc = (el) => el ? (el.scrollHeight + '/' + el.clientHeight) : 'n/a';
  alert('checklist app v' + BUILD_V +
    '\nscreen ' + screen.width + 'x' + screen.height +
    '\ninner ' + window.innerWidth + 'x' + window.innerHeight +
    '\ndocEl ' + document.documentElement.clientWidth + 'x' + document.documentElement.clientHeight +
    '\nvisualViewport ' + (vv ? Math.round(vv.width) + 'x' + Math.round(vv.height) : 'n/a') +
    '\nshell ' + (r ? Math.round(r.width) + 'x' + Math.round(r.height) + ' top=' + Math.round(r.top) + ' bottom=' + Math.round(r.bottom) : 'n/a') +
    '\nlist scroll/content ' + sc(listScroll) +
    '\ndetail scroll/content ' + sc(detailScroll) +
    '\ndpr ' + window.devicePixelRatio +
    '\nstandalone ' + (window.navigator.standalone === true) +
    '\n' + navigator.userAgent);
});
</script>
</body>
</html>
"""

html = HTML.replace('__NAME__', name).replace('__DATA__', data_json).replace('__VERSION__', "'" + BUILD_V + "'")
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding='utf-8')
print(f"Wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
print(f"checklists={n_cl} steps={n_steps} checkable={n_check} comments={n_comment}")
for g in groups:
    c = sum(len(s['checklists']) for s in g['sections'])
    print(g['type'], 'sections', len(g['sections']), 'checklists', c)

# ---------------- PWA site for GitHub Pages ----------------
PWA = pathlib.Path(__file__).parent / 'pwa'
PWA.mkdir(parents=True, exist_ok=True)

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="z" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FF9E45"/>
      <stop offset="1" stop-color="#EE6200"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" fill="url(#z)"/>
  <g fill="none" stroke-linecap="round" stroke-linejoin="round">
    <g stroke="#461600" opacity="0.45" transform="translate(0,7)">
      <path d="M110 268 L215 373 L410 138" stroke-width="46"/>
      <path d="M110 430 H402" stroke-width="30"/>
    </g>
    <g stroke="#FFE2B4" opacity="0.65" transform="translate(0,-5)">
      <path d="M110 268 L215 373 L410 138" stroke-width="46"/>
      <path d="M110 430 H402" stroke-width="30"/>
    </g>
    <g stroke="#ffffff">
      <path d="M110 268 L215 373 L410 138" stroke-width="46"/>
      <path d="M110 430 H402" stroke-width="30"/>
    </g>
  </g>
</svg>"""
TS = datetime.datetime.now().strftime('%Y%m%d%H%M')
ICON_FILE = 'icon.svg'
(PWA / ICON_FILE).write_text(ICON_SVG, encoding='utf-8')
# The repo API accepts text files only, so a real binary PNG cannot be
# committed — and iOS will NOT decode SVG bytes served as image/png
# (verified 2027-01-01: Safari fell back to the generated letter icon).
# The touch icon therefore points at images.weserv.nl, which renders
# icon.svg to a genuine PNG on the fly. (apple-touch-icon.png removed
# 2027-01-01 at Christoph's direction — it was SVG bytes under a .png
# name and nothing referenced it.)
print('build timestamp', TS, 'icon file', ICON_FILE)

WESERV = 'https://images.weserv.nl/?url=chrisze.github.io%2FSR22T-Checklist%2Ficon.svg'
# iOS caches touch icons by URL, hard — the icon URL must change when the
# artwork does, or a deleted-and-re-added shortcut keeps the first icon it
# ever fetched. Carry the build version in the URL (weserv ignores it).
ICON_PNG = WESERV + '&w=180&h=180&output=png&v=' + str(BUILD_V)
ICON_PNG_RAW = WESERV + '&w=512&h=512&output=png&v=' + str(BUILD_V)

pwa_html = html.replace('</head>', (
    '<link rel="manifest" href="manifest.webmanifest">\n'
    f'<link rel="apple-touch-icon" href="{ICON_PNG}">\n'
    f'<link rel="icon" type="image/svg+xml" href="{ICON_FILE}">\n'
    '<meta name="apple-mobile-web-app-title" content="Checklists">\n'
    '</head>'))
pwa_html = pwa_html.replace('</body>', (
    "<script>\n"
    "if('serviceWorker' in navigator && /^https?:$/.test(location.protocol)){\n"
    "  var __reloading = false;\n"
    "  function __goReload(url){ if(__reloading) return; __reloading = true; location.replace(url); }\n"
    "  navigator.serviceWorker.addEventListener('controllerchange', function(){ __goReload(location.pathname); });\n"
    "  window.addEventListener('load', function(){ navigator.serviceWorker.register('sw.js').catch(function(){}); });\n"
    "  function __probe(){\n"
    "    if(!navigator.onLine) return;\n"
    "    fetch('version.txt', {cache:'no-store'}).then(function(r){ return r.text(); }).then(function(t){\n"
    "      var v = t.trim();\n"
    "      if(v && v === BUILD_V){ try{ sessionStorage.removeItem('sr22t.reloading'); }catch(e){} }\n"
    "      else if(v && v !== BUILD_V && !sessionStorage.getItem('sr22t.reloading')){\n"
    "        try{ sessionStorage.setItem('sr22t.reloading', '1'); }catch(e){}\n"
    "        __goReload(location.pathname + '?v=' + v);\n"
    "      }\n"
    "    }).catch(function(){});\n"
    "    if(navigator.serviceWorker.getRegistration) navigator.serviceWorker.getRegistration().then(function(r){ if(r) r.update(); }).catch(function(){});\n"
    "  }\n"
    "  document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'visible') __probe(); });\n"
    "  window.addEventListener('pageshow', __probe);\n"
    "}\n"
    "</script>\n"
    '</body>'))
(PWA / 'index.html').write_text(pwa_html, encoding='utf-8')

SW = """const CACHE = 'sr22t-checklists-__TS__';
const ASSETS = ['./', './index.html', './manifest.webmanifest', './__ICON__'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const pth = new URL(e.request.url).pathname;
  if (pth.endsWith('/version.txt') || pth.endsWith('/sw.js')) return; // never cache the version probe or the worker itself
  if (e.request.mode === 'navigate') {
    // Network-first for page loads so updates arrive immediately when
    // online; the cached page is only the offline fallback.
    e.respondWith(
      fetch(e.request).then(res => {
        const copy = res.clone();
        caches.open(CACHE).then(c => c.put('./index.html', copy)).catch(() => {});
        return res;
      }).catch(() => caches.match('./index.html'))
    );
    return;
  }
  e.respondWith(
    caches.match(e.request, {ignoreSearch: true}).then(hit => hit || fetch(e.request).then(res => {
      const copy = res.clone();
      caches.open(CACHE).then(c => c.put(e.request, copy)).catch(() => {});
      return res;
    }).catch(() => Response.error()))
  );
});
"""
SW = SW.replace('__TS__', TS).replace('__ICON__', ICON_FILE)
(PWA / 'sw.js').write_text(SW, encoding='utf-8')

manifest = {
    'name': 'SR22T Checklists',
    'short_name': 'Checklists',
    'description': 'Cirrus SR22T G7 /w FIKI checklists - Normal, Abnormal, Emergency. Works offline.',
    'start_url': '.',
    'scope': '.',
    'display': 'standalone',
    'orientation': 'any',
    'background_color': '#17334d',
    'theme_color': '#17334d',
    'icons': [
        {'src': ICON_PNG_RAW, 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
        {'src': ICON_FILE, 'sizes': 'any', 'type': 'image/svg+xml', 'purpose': 'any'},
    ],
}
(PWA / 'manifest.webmanifest').write_text(json.dumps(manifest, indent=2), encoding='utf-8')

README = f"""# SR22T Checklists

[![Tests](https://github.com/chrisze/SR22T-Checklist/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/chrisze/SR22T-Checklist/actions/workflows/tests.yml)

Offline web app version of the Cirrus SR22T G7 /w FIKI checklists
(Normal / Abnormal / Emergency), built from the owner's ForeFlight
checklist export (.fmd) and audited line by line against the Cirrus
SR22T AFM (P/N 44767-001 Rev 1): {n_cl} checklists, {n_steps:,} steps.

<img width="220" alt="SR22T Checklists app icon" src="icon-1024.png">

**Try it on your iPhone:** https://chrisze.github.io/SR22T-Checklist/
(open the link in Safari, then Share -> Add to Home Screen)

## Features

- Works fully offline once added to the iPhone Home Screen
- One search across all three tabs (Normal / Abnormal / Emergency) — matches checklist titles and section names, falls back to searching checklist contents when nothing matches, and understands word forms, abbreviations and common misspellings ("batery" finds the battery checklists)
- AFM memory items in bold, worded verbatim from the AFM
- Linked checklists: tap the › button on a step to jump to the referenced checklist; Back returns to the step you came from
- "In Progress" section: checklists you have started float to the top of the list with their progress
- Check marks and the open checklist persist between launches; the screen stays awake while a checklist is open
- Automatic night mode (follows the iPhone, or force it with the ◐ / ☾ / ☀ button)
- Audited line by line against the Cirrus SR22T AFM (P/N 44767-001 Rev 1)

## Use

Open the site in Safari, then Share -> Add to Home Screen.
On the first visit the app caches itself on the device; after that it
opens and runs fully offline. Check marks are stored on the device
until Reset / Reset All.

Search matches checklist titles and section (group) names across
all three tabs at once.

## ForeFlight (.fmd)

The same checklists as a ForeFlight checklist file, generated from the
same source data as this app (round-trip verified on every build):

Download: https://github.com/chrisze/SR22T-Checklist/raw/main/SR22T-Checklists.fmd

To import into ForeFlight on the iPhone:

1. Tap the download link in Safari and download the file.
2. Open the Files app, find SR22T-Checklists.fmd in Downloads, tap it
   and open it with ForeFlight (or long-press -> Share -> ForeFlight).
3. In ForeFlight, go to More -> Checklists: the set "Cirrus SR22T G7
   /w FIKI" appears, ready to use.

Importing adds a new set; if you already have a set with that name,
delete or rename the old one in ForeFlight first to avoid duplicates.

## Icon

Single bold white check with underline (SVG line artwork, embossed
with a warm highlight and shade) over a simple tangerine gradient,
drawn for this app. Published as icon.svg; the large render above
is icon-1024.png. The repo is managed through an API that accepts text files
only, so a real binary PNG cannot be committed — and iOS rejects SVG
bytes served as a PNG. The page's apple-touch-icon therefore points to
images.weserv.nl, which renders icon.svg to a genuine 180x180 PNG.
"""
(PWA / 'README.md').write_text(README, encoding='utf-8')
(PWA / 'version.txt').write_text(str(BUILD_V), encoding='utf-8')
print('PWA files written to', PWA)
FILES = ['index.html', 'sw.js', 'manifest.webmanifest', 'README.md', ICON_FILE, 'version.txt']
(PWA.parent / 'pwa-paths.bin').write_bytes(b'\x00'.join(x.encode() for x in FILES) + b'\x00')
print('paths file written with', ICON_FILE)
