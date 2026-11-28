"""check_report: 그림 설명 보고서(HTML 한 파일)를 기계로 검사하고, 그림마다 화면 캡처를 만든다. 표준 라이브러리만 사용.

    python check_report.py <보고서.html> [--terms terms.txt] [--out <폴더>] [--no-shots]

하는 일
  1. 그림(SVG)마다: 글자끼리 겹침, 글자가 화살표·선·막대에 걸림, 그림 밖으로 나감, 이름 없는 화살표   -> 체크리스트 P3 P4
  2. 글: 금지어(terms.txt), 긴 문단·긴 표 칸, 그림 아래 설명 빠짐, script·외부 자원               -> 체크리스트 W1 W5 S3 S4
  3. 그림마다 밝은 화면·어두운 화면 캡처(PNG)를 --out 폴더에 만든다                                  -> 체크리스트 P7 (눈으로 본다)

글자 폭은 어림값이다(한글 한 글자 = 글자 크기의 0.95배). 그래서
  - FAIL 이 0이어도 캡처를 눈으로 보는 검사(P7)는 건너뛸 수 없다.
  - FAIL 이 나왔는데 캡처에서 멀쩡하면, 좌표를 2~3 정도 벌려서 FAIL 을 없앤다(화면마다 글꼴 폭이 조금 다르다).

terms.txt 형식: 한 줄에 '쓰면 안 되는 말<TAB>대신 쓸 말'. '#' 로 시작하는 줄은 설명.
끝날 때 FAIL 이 하나라도 있으면 종료 코드 1.
"""
import html as htmllib
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SIZE = {'h': 16, 'lab': 13, 'onok': 13}
BOLD = {'h', 'b', 'waitt', 'okt', 'newt', 'latet', 'onok'}
SOLID = {'ar', 'arn', 'mark', 'lane', 'fat'}          # 글자가 걸리면 안 되는 선
BARS = {'wait': ('waitt',), 'ok': ('okt', 'onok'), 'late': ('latet',)}   # 막대 위에 올려도 되는 글자 색
LONG_P, LONG_TD = 230, 150


def width(s, fs, bold):
    w = 0.0
    for ch in s:
        o = ord(ch)
        if ch == ' ':
            w += 0.30
        elif o >= 0x1100:
            w += 0.95
        elif ch.isdigit():
            w += 0.56
        elif ch.isupper():
            w += 0.68
        elif ch.isalpha():
            w += 0.53
        elif ch in '°·\'".,:;!|()[]':
            w += 0.34
        else:
            w += 0.58
    return w*fs*(1.04 if bold else 1.0)


def text_box(el):
    cls = (el.get('class') or '').split()
    fs = next((SIZE[c] for c in cls if c in SIZE), 14)
    s = ''.join(el.itertext())
    w = width(s, fs, bool(BOLD & set(cls)))
    x, y = float(el.get('x')), float(el.get('y'))
    a = el.get('text-anchor') or 'start'
    x0 = x - w/2 if a == 'middle' else (x - w if a == 'end' else x)
    return dict(s=s, cls=cls, x0=x0, x1=x0+w, y0=y-fs*0.80, y1=y+fs*0.22)


def seg_hits_box(x1, y1, x2, y2, b, pad=-2.0):
    """line segment against a text box shrunk by 2 (Liang-Barsky)."""
    xa, xb, ya, yb = b['x0']-pad, b['x1']+pad, b['y0']-pad, b['y1']+pad
    if xa >= xb or ya >= yb:
        return False
    dx, dy = x2-x1, y2-y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1-xa), (dx, xb-x1), (-dy, y1-ya), (dy, yb-y1)):
        if p == 0:
            if q < 0:
                return False
        else:
            t = q/p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def check_svg(n, src, out):
    root = ET.fromstring(re.sub(r'&(?!amp;|lt;|gt;|quot;|apos;|#)', '&amp;', src))
    vb = [float(v) for v in (root.get('viewBox') or '0 0 900 300').split()]
    name = 'fig%d' % n
    label = root.get('aria-label') or ''
    if len(label) < 8:
        out.append(('FAIL', 'P1', name, 'aria-label(이 그림의 한 문장)이 없다'))
    texts = [text_box(e) for e in root.iter('text') if ''.join(e.itertext()).strip()]
    lines, arrows = [], []
    for e in root.iter('line'):
        c = (e.get('class') or '').split()
        seg = tuple(float(e.get(k)) for k in ('x1', 'y1', 'x2', 'y2'))
        if SOLID & set(c):
            lines.append((seg, c))
        if {'ar', 'arn'} & set(c):
            arrows.append(seg)
    rects = [(float(e.get('x')), float(e.get('y')), float(e.get('width')), float(e.get('height')), (e.get('class') or '').split())
             for e in root.iter('rect')]
    for i, a in enumerate(texts):
        if a['x0'] < vb[0]-1 or a['x1'] > vb[0]+vb[2]+1 or a['y0'] < vb[1]-1 or a['y1'] > vb[1]+vb[3]+1:
            out.append(('FAIL', 'P4', name, '글자가 그림 밖으로 나감: "%s"' % a['s']))
        for b in texts[i+1:]:
            ox = min(a['x1'], b['x1']) - max(a['x0'], b['x0'])
            oy = min(a['y1'], b['y1']) - max(a['y0'], b['y0'])
            if ox > 2 and oy > 2:
                out.append(('FAIL', 'P4', name, '글자끼리 겹침: "%s" / "%s" (가로 %.0f)' % (a['s'], b['s'], ox)))
            elif oy > 2 and -6 < ox <= 2:
                out.append(('WARN', 'P4', name, '글자가 거의 붙음: "%s" / "%s" (사이 %.0f)' % (a['s'], b['s'], -ox)))
        for (x1, y1, x2, y2), c in lines:
            if seg_hits_box(x1, y1, x2, y2, a):
                out.append(('FAIL', 'P4', name, '글자가 선에 걸림: "%s" x (%s 선 %.0f,%.0f → %.0f,%.0f)' % (a['s'], c[0], x1, y1, x2, y2)))
        for x, y, w, h, c in rects:
            kind = next((k for k in BARS if k in c), None)
            if kind and not (set(BARS[kind]) & set(a['cls']) and y <= (a['y0']+a['y1'])/2 <= y+h):
                if min(a['x1'], x+w) - max(a['x0'], x) > 2 and min(a['y1'], y+h) - max(a['y0'], y) > 2:
                    out.append(('FAIL', 'P4', name, '글자가 막대에 걸림: "%s"' % a['s']))
    # an arrow needs a label of its own: some text whose box is within 34 of the arrow's end or midpoint
    for x1, y1, x2, y2 in arrows:
        pts = ((x1, y1), (x2, y2), ((x1+x2)/2, (y1+y2)/2))
        near = any(max(t['x0']-px, px-t['x1'], 0) <= 34 and max(t['y0']-py, py-t['y1'], 0) <= 34 for t in texts for px, py in pts)
        if not near:
            out.append(('FAIL', 'P3', name, '이름 없는 화살표 (%.0f,%.0f → %.0f,%.0f)' % (x1, y1, x2, y2)))
    return name, label, vb


def strip(s):
    return htmllib.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def browser():
    for p in (r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
              r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
              '/usr/bin/google-chrome', '/usr/bin/chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'):
        if Path(p).is_file():
            return p
    return None


def main(argv):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if len(argv) < 2 or argv[1].startswith('-'):
        print(__doc__)
        return 2
    page = Path(argv[1]).resolve()
    opt = {argv[i]: argv[i+1] for i in range(2, len(argv)-1) if argv[i] in ('--terms', '--out')}
    outdir = Path(opt.get('--out') or page.with_name(page.stem + '_check')).resolve()
    h = page.read_text(encoding='utf-8')
    out = []

    figs = re.findall(r'<div class="fig">(<svg\b.*?</svg>)</div>(\s*<p class="cap">.*?</p>)?', h, flags=re.S)
    if not figs:
        out.append(('FAIL', 'S1', 'page', '그림(<div class="fig">)이 하나도 없다'))
    meta = []
    for n, (src, capt) in enumerate(figs, 1):
        meta.append(check_svg(n, src, out) + (src, capt))
        if not capt.strip():
            out.append(('FAIL', 'W5', 'fig%d' % n, '그림 바로 아래 설명(<p class="cap">)이 없다'))

    body = re.sub(r'<style.*?</style>|<svg.*?</svg>', '', h, flags=re.S)
    if re.search(r'<script\b', h):
        out.append(('FAIL', 'S4', 'page', '<script> 가 있다'))
    ext = re.findall(r'(?:src|href)="(https?://[^"]+)"', h)
    if ext:
        out.append(('FAIL', 'S4', 'page', '외부 자원: %s' % ', '.join(ext[:3])))
    if not re.search(r'<h1\b', h):
        out.append(('FAIL', 'S1', 'page', '<h1> 제목이 없다'))
    m1 = re.search(r'<div class="fig">', h); m2 = re.search(r'<h2\b', h)
    if m1 and m2 and len(re.findall(r'<h2\b', h[:m1.start()])) > 1:
        out.append(('WARN', 'S1', 'page', '첫 그림(큰 그림)이 두 번째 절보다 뒤에 있다'))
    for tag, limit in (('p', LONG_P), ('li', LONG_P), ('td', LONG_TD)):
        for s in re.findall(r'<%s\b[^>]*>(.*?)</%s>' % (tag, tag), body, flags=re.S):
            t = strip(s)
            if len(t) > limit:
                out.append(('WARN', 'W1', tag, '글이 길다(%d자, 기준 %d): %s…' % (len(t), limit, t[:40])))
    if '--terms' in opt:
        plain = strip(body) + ' ' + ' '.join(strip(src) for src, _ in figs)
        for row in Path(opt['--terms']).read_text(encoding='utf-8-sig').splitlines():
            if not row.strip() or row.startswith('#'):
                continue
            bad, _, good = row.partition('\t')
            k = plain.count(bad.strip())
            if bad.strip() and k:
                out.append(('FAIL', 'W2', 'terms', '금지어 "%s" %d번 → "%s"' % (bad.strip(), k, good.strip() or '풀어 쓰기')))
    else:
        out.append(('WARN', 'W2', 'terms', '--terms 없이 돌림: 용어 검사를 하지 않았다'))

    shots = []
    if '--no-shots' not in argv and figs:
        exe = browser()
        if exe is None:
            out.append(('WARN', 'P7', 'shots', 'Chrome/Edge 를 찾지 못해 캡처를 만들지 못했다. 직접 띄워서 본다'))
        else:
            outdir.mkdir(parents=True, exist_ok=True)
            style = ''.join(re.findall(r'<style.*?</style>', h, flags=re.S))
            defs = ''.join(re.findall(r'<svg[^>]*>\s*<defs>.*?</svg>', h, flags=re.S)[:1])
            jobs = [(m, theme) for m in meta for theme in ('light', 'dark')]

            def shoot(job):
                (name, label, vb, src, capt), theme = job
                f = outdir/('%s_%s.html' % (name, theme)); png = outdir/('%s_%s.png' % (name, theme))
                prof = outdir/('_profile_%s_%s' % (name, theme))      # own profile: parallel browsers must not share one
                f.write_text('<!doctype html><html data-theme="%s"><head><meta charset="utf-8">%s</head><body>%s<main style="padding:16px">'
                             '<div class="fig">%s</div>%s</main></body></html>' % (theme, style, defs, src, capt), encoding='utf-8')
                if png.is_file():
                    png.unlink()
                hh = int(vb[3]/vb[2]*950 + 150)
                try:   # no pipes: the browser's helper processes would hold them open and block us
                    subprocess.run([exe, '--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--user-data-dir=%s' % prof,
                                    '--window-size=1000,%d' % hh, '--screenshot=%s' % png, f.as_uri()],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
                except subprocess.TimeoutExpired:
                    pass
                f.unlink()
                shutil.rmtree(prof, ignore_errors=True)
                return name, theme, png

            with ThreadPoolExecutor(4) as pool:
                for name, theme, png in pool.map(shoot, jobs):
                    if png.is_file():
                        shots.append(png)
                    else:
                        out.append(('WARN', 'P7', name, '캡처 실패(%s)' % theme))

    print('== %s' % page.name)
    for (name, label, vb, src, capt) in meta:
        print('   %s  "%s"' % (name, label))
    order = {'FAIL': 0, 'WARN': 1}
    for lv, cid, where, msg in sorted(set(out), key=lambda r: (order[r[0]], r[1], r[2])):
        print('%s [%s] %s: %s' % (lv, cid, where, msg))
    nf = sum(r[0] == 'FAIL' for r in set(out)); nw = sum(r[0] == 'WARN' for r in set(out))
    print('== FAIL %d, WARN %d, 그림 %d개' % (nf, nw, len(figs)))
    if shots:
        print('== 캡처 %d장: %s' % (len(shots), outdir))
        print('   하나씩 열어 눈으로 본다(P7). 기계 검사는 글자 폭을 어림한 것이다.')
    return 1 if nf else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
