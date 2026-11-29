"""check_report: 그림 설명 보고서(HTML 한 파일)를 기계로 검사하고, 그림마다 화면 캡처를 만든다. 표준 라이브러리만 사용.

    python check_report.py <보고서.html> [--terms terms.txt] [--out <폴더>] [--no-shots]

하는 일
  1. 그림(SVG)마다
       글자끼리 겹침, 글자가 화살표·선·막대·상자 테두리에 걸림, 그림 밖으로 나감      -> 체크리스트 P4
       이름 없는 화살표, 이름이 자기 화살표에서 멀다                                  -> P3
       화살표가 상자(줄)에서 떨어짐, 화살표가 다른 상자를 지나감                      -> P12
       두 화살표가 같은 선에 겹침, 서로 가로지름, 머리가 한 점에 겹침                 -> P13
  2. 글: 금지어(terms.txt), 긴 문단·긴 표 칸, 그림 아래 설명 빠짐, script·외부 자원               -> 체크리스트 W1 W5 S3 S4
  3. 그림마다 밝은 화면·어두운 화면 캡처(PNG)를 --out 폴더에 만든다                                  -> 체크리스트 P7 (눈으로 본다)

글자 폭은 어림값이다(한글 한 글자 = 글자 크기의 1.0배, 맑은 고딕 기준). 그래서
  - FAIL 이 0이어도 캡처를 눈으로 보는 검사(P7)는 건너뛸 수 없다.
  - FAIL 이 나왔는데 캡처에서 멀쩡하면, 좌표를 2~3 정도 벌려서 FAIL 을 없앤다(화면마다 글꼴 폭이 조금 다르다).

terms.txt 형식: 한 줄에 '쓰면 안 되는 말<TAB>대신 쓸 말'. '#' 로 시작하는 줄은 설명.
끝날 때 FAIL 이 하나라도 있으면 종료 코드 1.
"""
import html as htmllib
import math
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
            w += 0.35
        elif o >= 0x1100:
            w += 1.00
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


TIP = {'ar': 2.7, 'arn': 2.6, 'fat': 8.4}     # 선 끝에서 화살표 머리 끝까지의 길이 (figkit 의 marker 크기 x 선 굵기)
NODE = {'box', 'inner', 'okbox'}               # 상자로 치는 사각형


def path_points(d):
    """<path d="M.. L.. C.."> 를 점 목록으로 (굽은 선은 12토막으로 나눈다). 모르는 명령이 나오면 거기까지만."""
    tok = re.findall(r'[A-Za-z]|-?\d+\.?\d*', d)
    pts, i, cmd = [], 0, None
    while i < len(tok):
        if tok[i].isalpha():
            cmd, i = tok[i], i+1
            continue
        if cmd in ('M', 'L') and i+2 <= len(tok):
            pts.append((float(tok[i]), float(tok[i+1])))
            i += 2
        elif cmd == 'C' and pts and i+6 <= len(tok):
            v, p0 = [float(t) for t in tok[i:i+6]], pts[-1]
            i += 6
            for k in range(1, 13):
                t = k/12.0
                u = 1-t
                pts.append((u**3*p0[0] + 3*u*u*t*v[0] + 3*u*t*t*v[2] + t**3*v[4], u**3*p0[1] + 3*u*u*t*v[1] + 3*u*t*t*v[3] + t**3*v[5]))
        else:
            break
    return pts


def shape_points(e):
    if e.tag == 'line':
        return [(float(e.get('x1')), float(e.get('y1'))), (float(e.get('x2')), float(e.get('y2')))]
    if e.tag == 'polyline':
        v = [float(t) for t in re.findall(r'-?\d+\.?\d*', e.get('points') or '')]
        return list(zip(v[0::2], v[1::2]))
    return path_points(e.get('d') or '')


def rect_gap(p, r):
    """점에서 사각형 r=(x0, y0, x1, y1)의 테두리까지."""
    x, y = p
    if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
        return min(x-r[0], r[2]-x, y-r[1], r[3]-y)
    return math.hypot(max(r[0]-x, 0, x-r[2]), max(r[1]-y, 0, y-r[3]))


def seg_hits_rect(p, q, r, pad=0.0):
    return seg_hits_box(p[0], p[1], q[0], q[1], dict(x0=r[0], x1=r[2], y0=r[1], y1=r[3]), pad)


def crosses(p, q, a, b):
    """두 선분이 서로를 가로지르나 (끝이 닿기만 한 것은 아님)."""
    o = lambda u, v, w: (v[0]-u[0])*(w[1]-u[1]) - (v[1]-u[1])*(w[0]-u[0])
    return o(a, b, p)*o(a, b, q) < 0 and o(p, q, a)*o(p, q, b) < 0


def same_line(p, q, a, b):
    """두 선분이 같은 선 위에서 8 이상 겹치나."""
    l1, l2 = math.hypot(q[0]-p[0], q[1]-p[1]), math.hypot(b[0]-a[0], b[1]-a[1])
    if min(l1, l2) < 8:
        return False
    ux, uy = (q[0]-p[0])/l1, (q[1]-p[1])/l1
    if abs(ux*(b[1]-a[1]) - uy*(b[0]-a[0]))/l2 > 0.05 or abs(ux*(a[1]-p[1]) - uy*(a[0]-p[0])) > 3:
        return False
    t = sorted(((a[0]-p[0])*ux + (a[1]-p[1])*uy, (b[0]-p[0])*ux + (b[1]-p[1])*uy))
    return min(l1, t[1]) - max(0.0, t[0]) >= 8


def text_to_route(t, pts):
    """글자 상자에서 꺾은선까지의 가장 가까운 거리 (4 간격으로 짚어 본다)."""
    best = 1e9
    for p, q in zip(pts, pts[1:]):
        k = max(1, int(math.hypot(q[0]-p[0], q[1]-p[1])/4))
        for j in range(k+1):
            x, y = p[0] + (q[0]-p[0])*j/k, p[1] + (q[1]-p[1])*j/k
            best = min(best, math.hypot(max(t['x0']-x, 0, x-t['x1']), max(t['y0']-y, 0, y-t['y1'])))
    return best


def check_svg(n, src, out):
    root = ET.fromstring(re.sub(r'&(?!amp;|lt;|gt;|quot;|apos;|#)', '&amp;', src))
    vb = [float(v) for v in (root.get('viewBox') or '0 0 900 300').split()]
    name = 'fig%d' % n
    fail = lambda cid, msg: out.append(('FAIL', cid, name, msg))
    warn = lambda cid, msg: out.append(('WARN', cid, name, msg))
    label = root.get('aria-label') or ''
    if len(label) < 8:
        fail('P1', 'aria-label(이 그림의 한 문장)이 없다')

    texts = []
    for e in root.iter('text'):
        if ''.join(e.itertext()).strip():
            t = text_box(e)
            t['for'] = e.get('data-for')
            texts.append(t)
    rects = []
    for e in root.iter('rect'):
        x, y, w, h = (float(e.get(k)) for k in ('x', 'y', 'width', 'height'))
        rects.append(dict(r=(x, y, x+w, y+h), cls=(e.get('class') or '').split(), node=e.get('data-node')))
    nodes = [r for r in rects if r['node'] or NODE & set(r['cls'])]
    byname = {}
    for r in nodes:
        if r['node']:
            if r['node'] in byname:
                fail('P12', '상자 이름이 겹침: "%s"' % r['node'])
            byname[r['node']] = r['r']
    dots = [(float(e.get('cx')), float(e.get('cy'))) for e in root.iter('circle')]
    lines, arrows, lanes, lane_lines = [], [], {}, []
    for e in root.iter():
        if e.tag not in ('line', 'polyline', 'path'):
            continue
        c, pts = (e.get('class') or '').split(), shape_points(e)
        if len(pts) < 2:
            continue
        if 'lane' in c:
            lane_lines.append(pts)
            if e.get('data-lane'):
                lanes[e.get('data-lane')] = pts
        if SOLID & set(c):
            lines += [(seg, c) for seg in zip(pts, pts[1:])]
        kind = next((k for k in ('ar', 'arn', 'fat') if k in c), None)
        if kind:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            ln = math.hypot(x2-x1, y2-y1) or 1.0
            arrows.append(dict(pts=pts, kind=kind, id=e.get('data-id'), frm=e.get('data-from'), to=e.get('data-to'),
                               tip=(x2 + (x2-x1)/ln*TIP[kind], y2 + (y2-y1)/ln*TIP[kind])))
    bylabel = {t['for']: t for t in texts if t['for']}

    def called(a):
        t = bylabel.get(a['id']) if a['id'] else None
        if t:
            return '"%s"' % t['s']
        if a['frm'] and a['to']:
            return '%s → %s' % (a['frm'].split(':')[-1], a['to'].split(':')[-1])
        return '(%.0f,%.0f → %.0f,%.0f)' % (a['pts'][0] + a['pts'][-1])

    # ---- 글자: 서로, 선, 막대, 상자 테두리, 그림 밖  (P4)
    for i, a in enumerate(texts):
        if a['x0'] < vb[0]-1 or a['x1'] > vb[0]+vb[2]+1 or a['y0'] < vb[1]-1 or a['y1'] > vb[1]+vb[3]+1:
            fail('P4', '글자가 그림 밖으로 나감: "%s"' % a['s'])
        for b in texts[i+1:]:
            ox = min(a['x1'], b['x1']) - max(a['x0'], b['x0'])
            oy = min(a['y1'], b['y1']) - max(a['y0'], b['y0'])
            if ox > 2 and oy > 2:
                fail('P4', '글자끼리 겹침: "%s" / "%s" (가로 %.0f)' % (a['s'], b['s'], ox))
            elif oy > 2 and -6 < ox <= 2:
                warn('P4', '글자가 거의 붙음: "%s" / "%s" (사이 %.0f)' % (a['s'], b['s'], -ox))
        for (p, q), c in lines:
            if seg_hits_box(p[0], p[1], q[0], q[1], a):
                fail('P4', '글자가 선에 걸림: "%s" x (%s 선 %.0f,%.0f → %.0f,%.0f)' % (a['s'], c[0], p[0], p[1], q[0], q[1]))
                break
        for r in rects:
            (x0, y0, x1, y1), c = r['r'], r['cls']
            ix, iy = min(a['x1'], x1) - max(a['x0'], x0), min(a['y1'], y1) - max(a['y0'], y0)
            kind = next((k for k in BARS if k in c), None)
            if kind and not (set(BARS[kind]) & set(a['cls']) and y0 <= (a['y0']+a['y1'])/2 <= y1) and ix > 2 and iy > 2:
                fail('P4', '글자가 막대에 걸림: "%s"' % a['s'])
            if r in nodes and ix > 2 and iy > 2 and not (a['x0'] >= x0-1 and a['x1'] <= x1+1 and a['y0'] >= y0-1 and a['y1'] <= y1+1):
                fail('P4', '글자가 상자 테두리에 걸림: "%s"' % a['s'])

    # ---- 화살표가 붙어 있나, 상자를 지나가나  (P12)
    def gap_to(pt, ref):
        if ref.startswith('lane:'):
            ln = lanes.get(ref[5:])
            if ln is None:
                return None
            xa, xb = sorted((ln[0][0], ln[-1][0]))
            return math.hypot(max(xa-pt[0], 0, pt[0]-xb), pt[1]-ln[0][1])
        return rect_gap(pt, byname[ref]) if ref in byname else None

    raw = 0
    for a in arrows:
        ends = ((a['pts'][0], '시작점', a['frm']), (a['tip'], '머리 끝', a['to']))
        if a['frm'] and a['to']:
            for pt, what, ref in ends:
                g = gap_to(pt, ref)
                if g is None:
                    fail('P12', '화살표 %s 이 가리키는 "%s" 가 그림에 없다' % (called(a), ref))
                elif g > (7 if ref.startswith('lane:') else 5):
                    fail('P12', '화살표 %s 의 %s이 "%s"에서 떨어져 있다(%.0f)' % (called(a), what, ref.split(':')[-1], g))
        else:
            raw += 1
            for pt, what, _ in ends:
                g = min([rect_gap(pt, r['r']) for r in rects] + [math.hypot(pt[0]-x, pt[1]-y) for x, y in dots] + [999.0]
                        + [math.hypot(max(min(l[0][0], l[-1][0])-pt[0], 0, pt[0]-max(l[0][0], l[-1][0])), pt[1]-l[0][1]) for l in lane_lines])
                inside = any(r['r'][0] < pt[0] < r['r'][2] and r['r'][1] < pt[1] < r['r'][3] for r in nodes)
                if g > 7 and inside:
                    fail('P12', '화살표 %s 의 %s이 상자 안까지 들어가 있다(테두리에서 %.0f 안쪽)' % (called(a), what, g))
                elif g > 7 and (nodes or g <= 30):
                    fail('P12', '화살표 %s 의 %s이 어디에도 닿지 않는다(가장 가까운 것과 %.0f 떨어짐)' % (called(a), what, g))
                elif g > 30:
                    warn('P12', '화살표 %s 의 %s이 허공에 있다. 일부러 그런 것이 아니면 고친다' % (called(a), what))
        for r in nodes:
            if min(rect_gap(a['pts'][0], r['r']), rect_gap(a['tip'], r['r'])) <= 6 or any(
                    r['r'][0] <= pt[0] <= r['r'][2] and r['r'][1] <= pt[1] <= r['r'][3] for pt in (a['pts'][0], a['tip'])):
                continue                      # 이 화살표가 붙은 상자, 또는 그것을 담은 바깥 상자
            if any(seg_hits_rect(p, q, r['r'], -2) for p, q in zip(a['pts'], a['pts'][1:])):
                fail('P12', '화살표 %s 이 상자%s를 지나간다' % (called(a), (' "%s"' % r['node']) if r['node'] else ''))
    if raw and nodes:
        warn('P12', '좌표를 적어 그린 화살표 %d개. Diagram.link / BoxFigure.link 로 그리면 끝점을 도구가 맞춘다' % raw)

    # ---- 화살표끼리: 같은 선에 겹침, 가로지름, 머리 겹침  (P13)
    boxy = lambda a: not (a['frm'] or '').startswith('lane:') and bool(a['frm'] or nodes)
    for i, a in enumerate(arrows):
        for b in arrows[i+1:]:
            pairs = [(p, q, u, v) for p, q in zip(a['pts'], a['pts'][1:]) for u, v in zip(b['pts'], b['pts'][1:])]
            if any(same_line(*s) for s in pairs):
                fail('P13', '두 화살표가 같은 선 위에 겹친다: %s / %s' % (called(a), called(b)))
            elif any(crosses(*s) for s in pairs):
                (fail if boxy(a) and boxy(b) else warn)('P13', '두 화살표가 서로 가로지른다: %s / %s' % (called(a), called(b)))
            if math.hypot(a['tip'][0]-b['tip'][0], a['tip'][1]-b['tip'][1]) < 9:
                fail('P13', '화살표 머리 둘이 한 점에 겹친다: %s / %s' % (called(a), called(b)))

    # ---- 화살표마다 자기 이름  (P3)
    free = [t for t in texts if not t['for'] and 'h' not in t['cls']]
    wants = []
    for a in arrows:
        if a['kind'] == 'fat':
            continue
        if a['id']:
            t = bylabel.get(a['id'])
            if t is None:
                fail('P3', '이름 없는 화살표 %s' % called(a))
                continue
            own = text_to_route(t, a['pts'])
            if own > 40:
                fail('P3', '이름 "%s" 이 자기 화살표에서 멀다(%.0f)' % (t['s'], own))
            elif any(text_to_route(t, b['pts']) < own-0.5 for b in arrows if b is not a):
                warn('P3', '이름 "%s" 이 다른 화살표에 더 가깝다' % t['s'])
        else:
            (x1, y1), (x2, y2) = a['pts'][0], a['pts'][-1]
            pts = ((x1, y1), (x2, y2), ((x1+x2)/2, (y1+y2)/2))
            cand = [k for k, t in enumerate(free) if any(max(t['x0']-px, px-t['x1'], 0) <= 34 and max(t['y0']-py, py-t['y1'], 0) <= 34 for px, py in pts)]
            if cand:
                wants.append(cand)
            else:
                fail('P3', '이름 없는 화살표 %s' % called(a))
    owner = {}

    def take(i, seen):
        for k in wants[i]:
            if k not in seen:
                seen.add(k)
                if k not in owner or take(owner[k], seen):
                    owner[k] = i
                    return True
        return False
    shared = sum(not take(i, set()) for i in range(len(wants)))
    if shared:
        warn('P3', '화살표 %d개가 이름 하나를 다른 화살표와 같이 쓴다. 화살표마다 이름을 하나씩 둔다' % shared)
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
