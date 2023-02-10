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
Act 4 of 2023 (--act-4-2023). Applies the Constitution (Amendment) Act, 2023 (Act No. 4 of 2023; assented
8 February 2023, published in the Malawi Gazette Supplement (Acts, No. 2C) of 10 February 2023, no commencement
clause, so in force on publication) to sections 63, 75, 76 and 80, adds one note per amended section to
constitution/notes.json and commits the version as in force on 2023-02-10 (author: the Act, noon local time).
The Act is read from the Gazette supplement published by the Malawi Electoral Commission (ACT4_URL; Internet
Archive capture ACT4_CAPTURE), saved as DIR/act4.pdf and checked against ACT4_SHA256; the substituted words below
are the Act's own.

    python tools/constitution/append.py --src DIR --act-4-2023 [--commit]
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


ACT4_URL = 'https://mec.org.mw/wp-content/uploads/2023/03/Constitutional-Amendment-Act-No.-36-2022.pdf'
ACT4_CAPTURE = 'https://web.archive.org/web/20260114210603id_/' + ACT4_URL
ACT4_SHA256 = '7bcaddcf72972a2a7f31e23aa57ba33e1922f21ce30278e3072a8f3d4b7025e5'
ACT4_S63 = ('(b) any by-election to fill the vacancy shall be held in the next quarter of the calendar year after the '
            'seat of the member becomes vacant, or if the circumstances do not so permit, then as expeditiously as '
            'possible, but a by-election shall not be held where a vacancy occurs within twelve months before the '
            'holding of a general election.')
ACT4_S75 = ('(1) There shall be a commission known as Malawi Electoral Commission which shall consist of a Chairperson '
            'who shall be a Judge, nominated in that behalf by the Judicial Service Commission and appointed by the '
            'President, and such other members, not being less than four and not more than six, as may be appointed '
            'in accordance with an Act of Parliament.')
ACT4_S80 = ('(2) The President shall be elected by a majority of more than fifty percent of the valid votes cast '
            'through direct, universal and equal suffrage and where a majority of more than fifty percent is not '
            'obtained by any candidate in the first poll, a second poll shall be held within sixty days after '
            'declaration of the results in the first poll, in accordance with an Act of Parliament.')
ACT4_NOTES = [('Section 63(2)', 'proviso, paragraph (b) substituted by section 2 of Act 4 of 2023'),
              ('Section 75', 'subsection (1) substituted and "Electoral Commission" replaced by "Malawi Electoral '
                             'Commission" by section 3 of Act 4 of 2023'),
              ('Section 76', '"Electoral Commission" replaced by "Malawi Electoral Commission", and "five" by "ten" '
                             'in subsection (2)(b), by section 4 of Act 4 of 2023'),
              ('Section 80(2)', 'substituted by section 5 of Act 4 of 2023')]


def _rename(line):
    return line.replace('Malawi Electoral Commission', 'Electoral Commission').replace(
        'Electoral Commission', 'Malawi Electoral Commission')


def act_4_2023(src):
    raw = (Path(src) / 'act4.pdf').read_bytes()
    if hashlib.sha256(raw).hexdigest() != ACT4_SHA256:
        sys.exit('unexpected act4.pdf: sha256 ' + hashlib.sha256(raw).hexdigest())
    c = Path('constitution')
    edits = {}
    lines = (c / 'sec-063.md').read_bytes().decode('utf-8').split('\n')
    i = [n for n, l in enumerate(lines) if l.startswith('(b) any by-election to fill a vacancy')]
    assert len(i) == 1
    lines[i[0]] = ACT4_S63
    edits['sec-063.md'] = lines
    lines = (c / 'sec-075.md').read_bytes().decode('utf-8').split('\n')
    i = [n for n, l in enumerate(lines) if l.startswith('(1) There shall be an Electoral Commission')]
    assert len(i) == 1
    lines = [lines[0]] + [ACT4_S75 if n == i[0] else _rename(l) for n, l in enumerate(lines) if n]
    edits['sec-075.md'] = lines
    lines = (c / 'sec-076.md').read_bytes().decode('utf-8').split('\n')
    lines = [lines[0]] + [_rename(l) for l in lines[1:]]
    i = [n for n, l in enumerate(lines) if l.startswith('(b) to review existing constituency boundaries')]
    assert len(i) == 1 and 'not more than five years' in lines[i[0]]
    lines[i[0]] = lines[i[0]].replace('not more than five years', 'not more than ten years')
    edits['sec-076.md'] = lines
    lines = (c / 'sec-080.md').read_bytes().decode('utf-8').split('\n')
    i = [n for n, l in enumerate(lines) if l.startswith('(2) The President shall be elected by a majority')]
    assert len(i) == 1
    lines[i[0]] = ACT4_S80
    edits['sec-080.md'] = lines
    for name, lines in edits.items():
        (c / name).write_bytes('\n'.join(lines).encode('utf-8'))
    notes = json.loads(OUT.read_bytes().decode('utf-8'))
    for prov, note in ACT4_NOTES:
        entry = {'provision': prov, 'note': '[%s]' % note, 'source': ACT4_URL}
        if entry not in notes['notes']:
            notes['notes'].append(entry)
    OUT.write_bytes((json.dumps(notes, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    readme = README.read_bytes().decode('utf-8')
    readme = readme.replace('2 versions, from 2017-12-31 (latest in force: 2020-11-03)',
                            '3 versions, from 2017-12-31 (latest in force: 2023-02-10)')
    for sec, old, new in (('63', '0 |  |', '1 | 2023-02-10 |'), ('75', '1 | 2020-11-03 |', '2 | 2023-02-10 |'),
                          ('76', '0 |  |', '1 | 2023-02-10 |'), ('80', '1 | 2020-11-03 |', '2 | 2023-02-10 |')):
        row = '| Section %s | [sec-0%s.md](sec-0%s.md) | ' % (sec, sec, sec)
        readme = readme.replace(row + old, row + new)
    line = ('Constitution (Amendment) Act, 2023 (Act No. 4 of 2023), in force 2023-02-10 (published in the Malawi '
            'Gazette Supplement of 10 February 2023): sections 63, 75, 76 and 80, from the Gazette supplement '
            '<%s> (sha256 `%s`).' % (ACT4_URL, ACT4_SHA256))
    if line not in readme:
        readme = readme.rstrip('\n') + '\n\n' + line + '\n'
    README.write_bytes(readme.encode('utf-8'))
    return sorted(edits)


def commit_act_4_2023():
    head = int(subprocess.run(['git', 'log', '-1', '--format=%ct'], capture_output=True, text=True).stdout)
    env = dict(os.environ, GIT_AUTHOR_NAME='Act 4 of 2023', GIT_AUTHOR_EMAIL='act-2023-4@malawilii.invalid',
               GIT_AUTHOR_DATE='2023-02-10T12:00:00+02:00', GIT_COMMITTER_DATE='@%d +0000' % max(int(time.time()),
                                                                                                head + 1))
    subprocess.run(['git', 'add', '--sparse', '--', 'constitution/sec-063.md', 'constitution/sec-075.md',
                    'constitution/sec-076.md', 'constitution/sec-080.md', OUT.as_posix(), README.as_posix(),
                    'tools/constitution/append.py'], check=True)
    msg = ('Constitution: 4 provisions (Act 4 of 2023)\n\n'
           'Constitution (Amendment) Act, 2023 (Act No. 4 of 2023), assented 8 February 2023 and published in the\n'
           'Malawi Gazette Supplement of 10 February 2023 (no commencement clause: in force on publication).\n'
           'Section 63(2) proviso (b): by-elections in the next quarter after the vacancy, none within twelve\n'
           'months before a general election; section 75: the Malawi Electoral Commission, a Chairperson and four\n'
           'to six members; section 76: the new name, boundary reviews at intervals of not more than ten years;\n'
           'section 80(2): second poll within sixty days after declaration of the first-poll results.\n\n'
           'Law: Act 4 of 2023\nKind: constitution\nIn-force: 2023-02-10\n'
           'In-force-basis: published in the Gazette 10 February 2023; the Act has no commencement clause\n'
           'Source: %s\nSource-capture: %s\n'
           'Affecting: Constitution Section 63, Section 75, Section 76, Section 80\n') % (ACT4_URL, ACT4_CAPTURE)
    subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=malawi-law@lexifina.com',
                    'commit', '-q', '-m', msg], check=True, env=env)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--commit', action='store_true')
    ap.add_argument('--act-4-2023', action='store_true')
    args = ap.parse_args()
    if args.act_4_2023:
        print('changed:', ', '.join(act_4_2023(args.src)))
        if args.commit:
            commit_act_4_2023()
        return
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
