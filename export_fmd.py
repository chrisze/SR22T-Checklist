#!/usr/bin/env python3
"""Export source.json to a ForeFlight .fmd checklist file.

Format (per unicornlines/checklists docs/format-fmd.md): the plaintext is
the compact JSON envelope with '/' escaped as '\\/', UTF-8 encoded,
PKCS#7-padded, AES-128-CBC encrypted with key = ASCII '81e06e41a93f3848'
and a random IV prepended to the file.

App-only keys in source.json (mi = memory item, bar = forced bar render,
link = linked checklist) are stripped: ForeFlight's format has no
equivalent for them.

Every export is verified by decrypting it back and deep-comparing with
the stripped source before the file is written.

Usage:
  python3 export_fmd.py           write ../your_files/SR22T Checklists.fmd
  python3 export_fmd.py --check   verify only (round-trip), write nothing
"""
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
KEY_HEX = b'81e06e41a93f3848'.hex()
APP_ONLY_KEYS = ('mi', 'bar', 'link')


def strip_app_only(obj):
    if isinstance(obj, dict):
        return {k: strip_app_only(v) for k, v in obj.items()
                if k not in APP_ONLY_KEYS}
    if isinstance(obj, list):
        return [strip_app_only(v) for v in obj]
    return obj


def serialize(obj):
    # Byte-exact with ForeFlight's own serializer (verified 2027-01-01
    # against the original export: identical 162,243-byte plaintext).
    text = json.dumps(obj, separators=(',', ':'), ensure_ascii=False)
    return text.replace('/', '\\/').encode('utf-8')


def _openssl(args, data):
    r = subprocess.run(['openssl', 'enc', '-aes-128-cbc', '-K', KEY_HEX] + args,
                       input=data, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError('openssl failed: ' + r.stderr.decode('utf-8', 'replace'))
    return r.stdout


def encrypt(plain):
    pad = 16 - (len(plain) % 16)
    padded = plain + bytes([pad]) * pad
    iv = os.urandom(16)
    return iv + _openssl(['-iv', iv.hex(), '-nopad'], padded)


def decrypt(blob):
    iv, body = blob[:16], blob[16:]
    padded = _openssl(['-d', '-iv', iv.hex(), '-nopad'], body)
    pad = padded[-1]
    if not (1 <= pad <= 16) or padded[-pad:] != bytes([pad]) * pad:
        raise RuntimeError('bad PKCS#7 padding after decrypt')
    return padded[:-pad]


def counts(envelope):
    n_cl = n_steps = 0
    for group in envelope['payload']['groups']:
        for section in group['items']:
            for checklist in section['items']:
                n_cl += 1
                n_steps += len(checklist['items'])
    return n_cl, n_steps


def main():
    check_only = '--check' in sys.argv
    source = json.load(open(HERE / 'source.json'))
    clean = strip_app_only(source)
    blob = encrypt(serialize(clean))

    # Round-trip verification before anything is written.
    restored = json.loads(decrypt(blob).decode('utf-8'))
    if restored != clean:
        raise RuntimeError('round-trip mismatch: decrypted export != source')
    n_cl, n_steps = counts(restored)
    raw = json.dumps(restored)
    for key in APP_ONLY_KEYS:
        if '"%s"' % key in raw:
            raise RuntimeError('app-only key leaked into export: ' + key)

    if check_only:
        print('OK: export round-trips (%d checklists, %d steps)' % (n_cl, n_steps))
        return
    out = HERE.parent / 'your_files' / 'SR22T Checklists.fmd'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    print('Wrote %s (%d bytes), round-trip verified: %d checklists, %d steps'
          % (out, len(blob), n_cl, n_steps))


if __name__ == '__main__':
    main()
