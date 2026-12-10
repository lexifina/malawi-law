"""Writes constitution/notes.json: the amendment notes of the consolidated Constitution of the Republic of Malawi
(Republic of Malawi (Constitution) Act, Act 20 of 1994), as in force from 2020-11-03, and commits it
(Kind: documentation).

Run from the repository root with standard-library Python 3.9 or later:

    python tools/constitution/append.py --src DIR            # write constitution/notes.json
    python tools/constitution/append.py --src DIR --check    # compare the file in HEAD with the rebuilt one
    python tools/constitution/append.py --src DIR --commit   # write, add a line to constitution/README.md, commit

Source. MalawiLII's version of 3 November 2020 (PAGE_URL), the version constitution/ holds. The site answers
scripts with a challenge page, so the page is read from the Internet Archive's capture CAPTURE_URL, saved as
DIR/v2020.html and checked against PAGE_SHA256.

What it writes. Every editorial remark of the text (<span class="akn-remark">, e.g. "[11 of 2010]" or
"[subsection (5) amended by section 8(a) and 8(b) of Act 13 of 2020]"; the amending Acts as the Fourth Revised
Edition of the Laws of Malawi and MalawiLII print them), with the provision it stands under, read from the
element's id (chp_XIV__sec_147__subsec_5__p_3 -> "Section 147(5)"). The remarks are kept in document order.
"""
import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PAGE_URL = 'https://malawilii.org/akn/mw/act/1994/20/eng@2020-11-03'
CAPTURE_URL = 'https://web.archive.org/web/20220819041148id_/' + PAGE_URL
PAGE_SHA256 = '51f24c4737f90746adb954885f635a4dae35b0f11bcb751fd146f07e6b2eb53d'
OUT = Path('constitution/notes.json')
README = Path('constitution/README.md')
README_LINE = 'Amendment notes of the consolidated text (MalawiLII editorial remarks): [notes.json](notes.json).'


def provision(eid):
    label, parts = '', eid.split('__')
    for part in parts:
        kind, _, num = part.partition('_')
        if kind == 'sec':
            label = 'Section %s' % num
        elif kind in ('subsec', 'para', 'subpara') and label:
            label += '(%s)' % num
        elif kind == 'sch' or kind == 'att':
            label = label or 'Schedule'
    if not label:
        label = {'preamble': 'Preamble', 'longTitle': 'Long title'}.get(parts[0].split('_')[0], parts[0])
    return label


def build(src):
    raw = (Path(src) / 'v2020.html').read_bytes()
    if hashlib.sha256(raw).hexdigest() != PAGE_SHA256:
        sys.exit('unexpected source file: sha256 ' + hashlib.sha256(raw).hexdigest())
    text = raw.decode('utf-8')
    if 'This is the version of this document from 3 November 2020' not in text:
        sys.exit('not the 2020-11-03 version')
    notes = []
    for m in re.finditer(r'<span class="akn-remark"[^>]*>(.*?)</span>', text, re.S):
        owner = re.findall(r'\bid="([^"]+)"', text[:m.start()])[-1]
        note = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', m.group(1)))).strip()
        notes.append({'provision': provision(owner), 'note': note, 'source': PAGE_URL})
    if len(notes) != text.count('class="akn-remark"') or len(notes) < 200:
        sys.exit('remarks missed: %d' % len(notes))
    return json.dumps({'status': [], 'notes': notes}, ensure_ascii=False, indent=1) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--commit', action='store_true')
    args = ap.parse_args()
    text = build(args.src)
    if args.check:
        held = subprocess.run(['git', 'show', 'HEAD:' + OUT.as_posix()], capture_output=True).stdout.decode('utf-8')
        print('notes.json matches HEAD' if held == text else 'notes.json differs from HEAD')
        return
    OUT.write_bytes(text.encode('utf-8'))
    print(len(json.loads(text)['notes']), 'notes written')
    if args.commit:
        readme = README.read_bytes().decode('utf-8')
        if README_LINE not in readme:
            README.write_bytes((readme.rstrip('\n') + '\n\n' + README_LINE + '\n').encode('utf-8'))
        head = int(subprocess.run(['git', 'log', '-1', '--format=%ct'], capture_output=True, text=True).stdout)
        now = '@%d +0000' % max(int(time.time()), head + 1)
        env = dict(os.environ, GIT_AUTHOR_NAME='Lexifina', GIT_AUTHOR_EMAIL='malawi-law@lexifina.com',
                   GIT_AUTHOR_DATE=now, GIT_COMMITTER_DATE=now)
        subprocess.run(['git', 'add', '--sparse', '--', OUT.as_posix(), README.as_posix(),
                        'tools/constitution/append.py'], check=True)
        msg = ('constitution/notes.json: amendment notes of the consolidated Constitution (version of 2020-11-03)\n\n'
               'In-force: %s\nSource: %s\nKind: documentation\n') % (time.strftime('%Y-%m-%d', time.gmtime()),
                                                                       PAGE_URL)
        subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=malawi-law@lexifina.com',
                        'commit', '-q', '-m', msg], check=True, env=env)


if __name__ == '__main__':
    main()
