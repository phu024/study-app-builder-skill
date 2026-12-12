#!/usr/bin/env python3
"""Build a single-file offline study app from a course.json file.

Usage:
  python3 build_app.py course.json -o out/index.html
  python3 build_app.py course.json --check-only      # validate, print a coverage report, build nothing

Figure files are resolved relative to the folder that holds course.json.
See references/course-schema.md for the full format.
"""
import argparse, base64, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
LETTERS = 'ABCDEFGH'


class Bad(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Bad(msg)


def load(path):
    with open(path, encoding='utf-8') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            raise Bad(f'{path} is not valid JSON: {e}')


def fig_uri(spec, base):
    """Return a data: URI for a figure file (converted to WebP when Pillow is available)."""
    if spec.startswith('data:'):
        return spec
    path = spec if os.path.isabs(spec) else os.path.join(base, spec)
    need(os.path.exists(path), f'figure file not found: {spec}')
    raw = open(path, 'rb').read()
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(raw))
        if im.mode not in ('RGB', 'RGBA'):
            im = im.convert('RGBA')
        if im.width > 1400:
            im = im.resize((1400, round(im.height * 1400 / im.width)))
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=82, method=4)
        return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        ext = os.path.splitext(path)[1].lower().lstrip('.')
        mime = {'jpg': 'jpeg', 'svg': 'svg+xml'}.get(ext, ext)
        return f'data:image/{mime};base64,' + base64.b64encode(raw).decode()


def convert(c, base):
    co = c.get('course') or {}
    for k in ('title', 'exam_name', 'storage_key'):
        need(co.get(k), f'course.{k} is required')
    need(re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', co['storage_key']), 'course.storage_key must be lowercase letters, digits and dashes (it keeps each course\'s progress separate)')
    ex = co.get('exam') or {}
    for k in ('questions', 'minutes', 'pass_pct'):
        need(isinstance(ex.get(k), (int, float)) and ex[k] > 0, f'course.exam.{k} must be a positive number')
    tr = co.get('translation') or {}
    trc = dict(name=tr.get('name', 'Translation'), badge=tr.get('badge', 'TR'), show=tr.get('show', 'Translate'),
               hide=tr.get('hide', 'Hide translation'), show_chapter=tr.get('show_chapter', 'Translate chapter'))
    cfg = dict(title=co['title'], subtitle=co.get('subtitle', 'Study app'), exam_name=co['exam_name'],
               storage_key=co['storage_key'], exam=dict(questions=ex['questions'], minutes=ex['minutes'], pass_pct=ex['pass_pct'], extra_note=ex.get('extra_time_note', '')),
               blueprint_note=co.get('blueprint_note', ''), exam_language=co.get('exam_language', 'English'), tr=trc,
               figure_source=co.get('figure_source', ''), footer=co.get('footer', ''), first_step=co.get('first_step', ''),
               cards_intro=co.get('cards_intro', ''), cards_hint=co.get('cards_hint', ''))

    # ---- chapters ----
    chs = c.get('chapters') or []
    need(chs, 'at least one chapter is required')
    CH, TOPTH, CHEN, CHTH = [], {}, {}, {}
    for i, ch in enumerate(chs):
        cid = str(ch.get('id', i + 1))
        need(cid == str(i + 1), f'chapters must be numbered 1, 2, 3… in order (chapter #{i+1} has id {cid})')
        need(ch.get('title'), f'chapter {cid} needs a title')
        w = ch.get('weight', 0)
        topics = []
        for tp in ch.get('topics', []):
            code = str(tp['code'])
            topics.append([code, tp['title'], list(tp.get('points', []))])
            if tp.get('points_tr'):
                TOPTH[code] = list(tp['points_tr'])
        CH.append(dict(id=cid, title=ch['title'], short=ch.get('short', ''), weight=f'{w:g}%' if isinstance(w, (int, float)) else str(w),
                       figs=list(ch.get('figures', [])), intro=ch.get('intro', ''), topics=topics, th=''))
        if ch.get('recap'):
            CHEN[cid] = [[g['head'], list(g['points'])] for g in ch['recap']]
        if ch.get('recap_tr'):
            CHTH[cid] = [[g['head'], list(g['points'])] for g in ch['recap_tr']]

    # ---- sections ----
    S, SECTH = {}, {}
    for k, s in (c.get('sections') or {}).items():
        head = k.split('.')[0]
        need(not head.isdigit() or 1 <= int(head) <= len(CH), f'section key {k} starts with chapter {head}, but there are only {len(CH)} chapters')
        S[k] = dict(t=s.get('title', k), d=[list(x) for x in s.get('definitions', [])], n=list(s.get('notes', [])), f=s.get('figure'), th='')
        if s.get('tr'):
            SECTH[k] = list(s['tr'])

    # ---- figures ----
    F = {}
    for k, f in (c.get('figures') or {}).items():
        F[k] = dict(src=fig_uri(f['file'], base), cap=f.get('caption', ''), en=f.get('explain', ''), th=f.get('explain_tr', ''))
    for ch in CH:
        for k in ch['figs']:
            need(k in F, f'chapter {ch["id"]} lists figure "{k}" but figures has no such key')
    for k, s in S.items():
        need(not s['f'] or s['f'] in F, f'section {k} uses figure "{s["f"]}" which is not in figures')

    # ---- sets, decks, groups ----
    sets = c.get('sets') or []
    need(sets, 'at least one question set is required')
    SETS = [dict(id=s['id'], label=s['label'], desc=s.get('desc', ''), official=bool(s.get('official')), ordered=bool(s.get('ordered'))) for s in sets]
    sid = {s['id'] for s in SETS}
    need(len(sid) == len(SETS), 'set ids must be unique')
    for d in c.get('decks', []) + c.get('exam_groups', []):
        for s in d['sets']:
            need(s in sid, f'deck/group "{d["id"]}" refers to unknown set "{s}"')

    # ---- questions ----
    Q, seen, n_by_set = [], set(), {}
    for raw in c.get('questions') or []:
        qid = str(raw.get('id', ''))
        need(re.fullmatch(r'[A-Za-z0-9_-]+', qid), f'question id "{qid}" may only use letters, digits, _ and -')
        need(qid not in seen, f'duplicate question id {qid}')
        seen.add(qid)
        need(raw.get('set') in sid, f'{qid}: set "{raw.get("set")}" is not defined in sets')
        for s in raw.get('also', []):
            need(s in sid, f'{qid}: also lists unknown set "{s}"')
        o = raw.get('options') or []
        need(2 <= len(o) <= 4, f'{qid}: needs 2–4 options (keyboard shortcuts cover A–D)')
        a = raw.get('answer')
        if isinstance(a, str):
            need(a.upper() in LETTERS[:len(o)], f'{qid}: answer "{a}" is not one of the option letters')
            a = LETTERS.index(a.upper())
        need(isinstance(a, int) and 0 <= a < len(o), f'{qid}: answer must be an option index or letter')
        ch = raw.get('chapter')
        need(isinstance(ch, int) and 1 <= ch <= len(CH), f'{qid}: chapter must be 1–{len(CH)}')
        refs = [r for r in (raw.get('refs') or ([raw['section']] if raw.get('section') else [])) if r in S]
        n_by_set[raw['set']] = n_by_set.get(raw['set'], 0) + 1
        no = raw.get('no', n_by_set[raw['set']])
        st = next(s for s in SETS if s['id'] == raw['set'])
        t = raw.get('tr') or {}
        why = raw.get('why') or {}
        for k in why:
            need(k in LETTERS[:len(o)], f'{qid}: why keys must be option letters, got "{k}"')
        q = dict(id=qid, q=raw['question'], o=o, a=a, exp=raw.get('explanation', ''), refs=refs, why=why, tip=raw.get('tip', ''),
                 src=raw.get('source') or f'{st["label"]} Q{no}', set=raw['set'], sref=raw.get('section') or (refs[0] if refs else str(ch)),
                 ch=ch, no=no, also=list(raw.get('also', [])), official=st['official'])
        if t.get('question'): q['qt'] = t['question']
        if t.get('options'):
            need(len(t['options']) == len(o), f'{qid}: tr.options must have as many items as options')
            q['ot'] = t['options']
        if t.get('explanation'): q['xt'] = t['explanation']
        if t.get('why'): q['wt'] = t['why']
        if t.get('tip'): q['tt'] = t['tip']
        if raw.get('hook'): q['hk'] = raw['hook']
        if t.get('hook'): q['hkt'] = t['hook']
        if 'ot' not in q: q['ot'] = [''] * len(o)
        if 'qt' not in q: q['qt'] = ''
        Q.append(q)
    need(Q, 'at least one question is required')

    # ---- cards, glossary, confusables ----
    CARDS = []
    for i, k in enumerate(c.get('cards') or []):
        need(k.get('term') and k.get('definition'), f'card #{i+1} needs term and definition')
        CARDS.append(dict(id=f'c{i}', ch=int(k.get('chapter', 1)), sec=k.get('section', ''), t=k['term'], d=k['definition'], th=k.get('tr', '')))
    data = dict(CFG=cfg, SETS=SETS, DECKS=c.get('decks', []), GROUPS=c.get('exam_groups', []), Q=Q, S=S, F=F,
                T=c.get('glossary_tr', {}), CH=CH, CHEAT=c.get('confusables', []), CHTH=CHTH, SECTH=SECTH, TOPTH=TOPTH, CHEN=CHEN, CARDS=CARDS)
    return data


def report(d):
    Q, CH = d['Q'], d['CH']
    w = [float(c['weight'].rstrip('%') or 0) for c in CH]
    lines = [f"{d['CFG']['title']}: {len(Q)} questions, {len(d['CARDS'])} flashcards, {len(d['S'])} sections, {len(d['F'])} figures"]
    lines.append('chapter  weight  questions  translated  hooks')
    for i, c in enumerate(CH):
        qs = [q for q in Q if q['ch'] == i + 1]
        lines.append(f"{c['id']:>7}  {c['weight']:>6}  {len(qs):>9}  {sum(1 for q in qs if q.get('qt')):>10}  {sum(1 for q in qs if q.get('hk')):>5}" + ('   <- no questions' if not qs and w[i] else ''))
    tot = sum(w)
    if abs(tot - 100) > 0.5:
        lines.append(f'note: chapter weights add up to {tot:g}, not 100 (they are used as proportions, so this still works)')
    no_tr = sum(1 for q in Q if not q.get('qt'))
    if no_tr:
        lines.append(f'note: {no_tr} questions have no translation; their translate button will show nothing')
    return '\n'.join(lines)


def fonts():
    d = os.path.join(ASSETS, 'fonts')
    out = ''
    ranges = {'latin': 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2074,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD',
              'thai': 'U+0E01-0E5B,U+200C-200D,U+25CC'}
    for sub, rng in ranges.items():
        for w in (400, 600):
            p = os.path.join(d, f'ibm-plex-sans-thai-{sub}-{w}-normal.woff2')
            if os.path.exists(p):
                b = base64.b64encode(open(p, 'rb').read()).decode()
                out += f"@font-face{{font-family:'Plex';font-style:normal;font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b}) format('woff2');unicode-range:{rng}}}\n"
    return out


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('course')
    ap.add_argument('-o', '--out', default='index.html')
    ap.add_argument('--check-only', action='store_true')
    ap.add_argument('--no-fonts', action='store_true', help='skip the embedded IBM Plex Sans Thai font (smaller file, system fonts)')
    a = ap.parse_args()
    try:
        c = load(a.course)
        data = convert(c, os.path.dirname(os.path.abspath(a.course)))
    except Bad as e:
        print('course.json problem:', e, file=sys.stderr)
        sys.exit(2)
    print(report(data))
    if a.check_only:
        return
    tpl = open(os.path.join(ASSETS, 'template.html'), encoding='utf-8').read()
    cfg = data['CFG']
    html = (tpl.replace('__TITLE__', esc(cfg['title'])).replace('__SUBTITLE__', esc(cfg['subtitle']))
               .replace('__EXAMNAME__', esc(cfg['exam_name'])).replace('__BADGE__', cfg['tr']['badge'].replace("'", ''))
               .replace('/*__FONTS__*/', '' if a.no_fonts else fonts())
               .replace('/*__DATA__*/null', json.dumps(data, ensure_ascii=False).replace('</', '<\\/')))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'w', encoding='utf-8').write(html)
    print(f'wrote {a.out} ({len(html)//1024} KB)')


if __name__ == '__main__':
    main()
