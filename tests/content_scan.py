#!/usr/bin/env python3
"""Area G — content scan (REPORT ONLY; never modifies source.json)."""
import json, re, collections, pathlib

src = json.load(open(pathlib.Path(__file__).parent.parent / 'source.json'))

def fields(it):
    for k in ('title', 'detail', 'note'):
        v = (it.get(k) or '').strip()
        if v:
            yield k, v

def lev(a, b):
    if abs(len(a) - len(b)) > 1:
        return 2
    dp = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, dp[0] = dp[0], i
        for j, cb in enumerate(b, 1):
            prev, dp[j] = dp[j], min(dp[j] + 1, dp[j - 1] + 1, prev + (ca != cb))
    return dp[-1]

doubled = []
unbalanced = []
long_titles, long_details = [], []
contradictions = []
empty_detail = collections.defaultdict(list)
token_freq = collections.Counter()
token_example = {}
nonascii = collections.defaultdict(list)

for g in src['payload']['groups']:
    for sg in g['items']:
        for cl in sg['items']:
            for it in cl['items']:
                is_comment = it.get('type') == 'comment'
                for k, v in fields(it):
                    if re.search(r'\b(\w+)\s+\1\b', v, re.I):
                        m = re.search(r'\b(\w+)\s+\1\b', v, re.I)
                        doubled.append((cl['title'], k, v, m.group(0)))
                    if v.count('(') != v.count(')'):
                        unbalanced.append((cl['title'], k, v))
                    for ch in v:
                        if ord(ch) > 127:
                            nonascii[ch].append((cl['title'], k, v))
                    for tok in re.findall(r"[A-Za-z][A-Za-z'\-]+", v):
                        token_freq[tok.upper()] += 1
                        token_example.setdefault(tok.upper(), (cl['title'], v))
                t = (it.get('title') or '').strip()
                d = (it.get('detail') or '').strip()
                if len(t) > 60:
                    long_titles.append((cl['title'], t))
                if len(d) > 100:
                    long_details.append((cl['title'], d))
                if not is_comment:
                    if not d:
                        empty_detail[cl['title']].append(t)
                    # mechanical response/challenge contradictions
                    tu, du = t.upper(), d.upper()
                    if re.search(r'\bOFF\b', tu) and du == 'ON':
                        contradictions.append((cl['title'], t, d))
                    if re.search(r'\bON\b', tu) and du == 'OFF':
                        contradictions.append((cl['title'], t, d))
                    if re.search(r'\bCLOSED\b', tu) and du == 'OPEN':
                        contradictions.append((cl['title'], t, d))
                    if re.search(r'\bOPEN\b', tu) and du == 'CLOSED':
                        contradictions.append((cl['title'], t, d))

# likely typos: token seen exactly once, edit distance 1 from a token seen >= 5 times
common = {t for t, c in token_freq.items() if c >= 5 and len(t) >= 4}
typos = []
for tok, c in token_freq.items():
    if c == 1 and len(tok) >= 4:
        near = [w for w in common if lev(tok, w) == 1]
        if near:
            typos.append((tok, near, token_example[tok]))

print('=== G1 doubled words ===', len(doubled))
for x in doubled: print(' ', x)
print('=== G2 likely-typo tokens (seen once, 1 edit from a common token) ===', len(typos))
for tok, near, ex in sorted(typos): print(f'  {tok!r} ~ {near} in "{ex[0]}": {ex[1]!r}')
print('=== G3 unbalanced parentheses ===', len(unbalanced))
for x in unbalanced: print(' ', x)
print('=== G4 non-ASCII characters in step text ===')
for ch, exs in nonascii.items():
    print(f'  U+{ord(ch):04X} {ch!r} x{len(exs)} e.g. {exs[0]}')
print('=== G5 mechanical ON/OFF, OPEN/CLOSED contradictions ===', len(contradictions))
for x in contradictions: print(' ', x)
print('=== G6 checkable steps with empty detail ===')
tot = sum(len(v) for v in empty_detail.values())
print(f'  {tot} steps in {len(empty_detail)} checklists')
for clt, items in sorted(empty_detail.items(), key=lambda kv: -len(kv[1])):
    print(f'  {clt}: {len(items)} e.g. {items[:2]}')
print('=== G7 long titles (>60 chars) ===', len(long_titles))
for x in long_titles: print(' ', x)
print('=== G8 long details (>100 chars) ===', len(long_details))
for x in long_details: print(' ', x)
