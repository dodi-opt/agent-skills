"""figkit: 그림 설명 보고서를 만드는 그리기 도구 (표준 라이브러리만 사용).

보고서마다 build_<이름>.py 를 하나 만들고 이 파일을 import 해서 쓴다. 그림을 손으로 고치지 말고 스크립트를 고쳐 다시 만든다.

    import sys; sys.path.insert(0, r'<스킬 폴더>/scripts')
    from figkit import *

들어 있는 것
  T, R, A, DOT, VLINE, svg   기본 도형 (글자, 상자, 화살표, 점, 세로선, 그림 틀)
  BoxFigure                  "큰 그림": 등장인물을 상자로, 오가는 길을 번호 붙은 화살표로. 구조를 한 장에 보여 줄 때
  LaneFigure                 "줄 그림": 등장인물마다 가로줄 하나, 왼쪽에서 오른쪽으로 시간. 하나를 따라가 보기, 전/지금 비교
  cards, card, big_card, table, easy, cap, tags   글 부품
  page                       완성된 HTML 한 파일 (밝은/어두운 화면, 외부 자원 없음)

색의 뜻은 모든 그림에서 같다 (바꾸지 않는다)
  주황 wait  = 줄이고 싶은 기다림 / 전의 문제
  초록 ok    = 얻은 것 / 좋아진 것
  파랑 점선 arn = 이번에 새로 생긴 길
  검정 ar    = 전과 지금이 같은 것
"""
from pathlib import Path

W = 900   # 모든 그림의 가로 폭(viewBox). 바꾸지 않는다.


# ------------------------------------------------------------------ 기본 도형
def T(x, y, s, cls='', anchor='middle'):
    """글자. cls: ''(보통) h(제목) b(굵게) lab(흐린 작은 글씨) waitt okt newt latet(색 글씨) onok(초록 막대 위 흰 글씨)"""
    return '<text x="%s" y="%s" text-anchor="%s"%s>%s</text>' % (x, y, anchor, (' class="%s"' % cls) if cls else '', s)


def R(x, y, w, h, cls, rx=4):
    """상자·막대. cls: box inner okbox(상자) wait ok late(막대) blk blkw blkok(순서 블록) cell hot hot2(칸)"""
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" class="%s"/>' % (x, y, w, h, rx, cls)


def A(x1, y1, x2, y2, cls='ar'):
    """화살표. cls: ar(검정) arn(파랑 점선 = 새 길)"""
    return '<line x1="%s" y1="%s" x2="%s" y2="%s" class="%s"/>' % (x1, y1, x2, y2, cls)


def DOT(x, y):
    return '<circle cx="%s" cy="%s" r="6" class="dot"/>' % (x, y)


def VLINE(x, y1, y2, cls='lane'):
    """세로선. cls: lane(흐린 구분선) mark(굵은 점선 = 기한·목표 시점)"""
    return '<line x1="%s" y1="%s" x2="%s" y2="%s" class="%s"/>' % (x, y1, x, y2, cls)


def svg(w, h, label, body):
    """label = 이 그림이 보여 주는 것을 한 문장으로 (화면 낭독기용, 그리고 '이 그림의 한 문장' 검사에 쓴다)."""
    return '<div class="fig"><svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg></div>' % (w, h, label, ''.join(body))


# ------------------------------------------------------------------ 줄 그림
class LaneFigure:
    """등장인물마다 가로줄 하나. panel()을 부를 때마다 아래로 한 장이 더 생긴다 (보통 '전' 한 장, '지금' 한 장).

        fig = LaneFigure(['Isaac', 'Distributor', 'PLC'])
        for title, now in (('전 (직송 없음)', False), ('지금 (직송 있음)', True)):
            p = fig.panel(title)
            p.event('Isaac', 175, 'CAM 신호 생김', label_x=150, anchor='start')
            p.wait('Isaac', 183, 285, '앞 답장 기다림', label_x=258, anchor='start')
            p.arrow(287, 'Isaac', 'Distributor', 'CAM 신호 보냄', to_x=300)
            ...같은 부분은 두 장에 똑같이, 다른 부분만 if now 로 나눈다...
        html = fig.render('CAM 신호를 쓴 뒤 PLC의 기동이 Isaac에 돌아오는 길, 전과 지금 비교')

    x 좌표는 150(줄 시작)~885(줄 끝) 사이. 이웃한 화살표는 글자 폭만큼 떨어뜨린다(한글 한 글자 약 13).
    """

    def __init__(self, names, gap=90, head=90, foot=50):
        self.names, self.gap, self.head, self.foot = list(names), gap, head, foot
        self.body, self.top = [], 0

    def panel(self, title=None):
        """title 을 주지 않으면 제목 없는 한 장(지금 구조에서 하나를 따라가 보는 그림)."""
        if self.top:
            self.body.append('<line x1="20" y1="%d" x2="885" y2="%d" class="lane"/>' % (self.top, self.top))
        p = Panel(self, title, self.top + (self.head if title else self.head-30))
        self.top = p.bottom + self.foot
        return p

    def render(self, label):
        return svg(W, self.top, label, self.body)


class Panel:
    def __init__(self, fig, title, y0):
        self.fig, self.b = fig, fig.body
        self.y = {n: y0 + fig.gap*i for i, n in enumerate(fig.names)}
        self.first, self.last = fig.names[0], fig.names[-1]
        self.bottom = self.y[self.last]
        if title:
            self.b.append(T(20, y0-55, title, 'h', 'start'))
        for n in fig.names:
            self.b += [T(20, self.y[n]+5, n, 'b', 'start'), '<line x1="150" y1="%d" x2="885" y2="%d" class="lane"/>' % (self.y[n], self.y[n])]

    def _side(self, lane, side):
        return side or ('below' if lane == self.last and len(self.y) > 1 else 'above')

    def event(self, lane, x, label, side=None, label_x=None, anchor='middle', cls=''):
        """점 하나 = 그 줄에서 일어난 일."""
        y = self.y[lane]
        self.b += [DOT(x, y), T(x if label_x is None else label_x, y-22 if self._side(lane, side) == 'above' else y+25, label, cls, anchor)]
        return self

    def _bar(self, kind, lane, x1, x2, label, side, label_x, anchor):
        y = self.y[lane]
        self.b.append(R(x1, y-8, x2-x1, 16, kind, 2))
        if label:
            self.b.append(T((x1+x2)/2 if label_x is None else label_x, y-16 if (side or 'above') == 'above' else y+28, label, kind+'t', anchor))
        return self

    def wait(self, lane, x1, x2, label=None, side=None, label_x=None, anchor='middle'):
        """주황 막대 = 기다림. label 은 '무엇을' 기다리는지까지 쓴다 ('기다림' 한 단어만 쓰지 않는다)."""
        return self._bar('wait', lane, x1, x2, label, side, label_x, anchor)

    def gain(self, lane, x1, x2, label=None, side=None, label_x=None, anchor='middle'):
        """초록 막대 = 얻은 것(일찍 도착, 늘어난 여유)."""
        return self._bar('ok', lane, x1, x2, label, side, label_x, anchor)

    def arrow(self, x, a, b, label, to_x=None, new=False, side=None, label_at=None, cls=''):
        """줄 a 에서 줄 b 로 가는 화살표. 화살표마다 label 이 꼭 하나 있어야 한다.
        side: 'below'(맨 아래 줄 밑, 세로 화살표 기본) 'right' 'left'(화살표 옆). label_at=(x, y, anchor)로 직접 놓을 수도 있다.
        new=True 면 파랑 점선(이번에 새로 생긴 길)."""
        ya, yb = self.y[a], self.y[b]
        to_x = x if to_x is None else to_x
        down = yb > ya
        y1 = ya + (4 if to_x != x else 0)*(1 if down else -1)
        y2 = yb - 6 if down else yb + 6
        self.b.append(A(x, y1, to_x, y2, 'arn' if new else 'ar'))
        cls = cls or ('newt' if new else '')
        if label_at:
            lx, ly, anchor = label_at
        else:
            lo = max(ya, yb)
            if side is None:
                side = 'below' if (to_x == x and lo == self.bottom) else 'right'
            if side == 'below':
                lx, ly, anchor = x, lo+25, 'middle'
            elif side == 'right':
                lx, ly, anchor = max(x, to_x)+10, (ya+yb)/2+5, 'start'
            else:
                lx, ly, anchor = min(x, to_x)-10, (ya+yb)/2+5, 'end'
        self.b.append(T(lx, ly, label, cls, anchor))
        return self

    def mark(self, lane, x, label):
        """굵은 세로 점선 = 기한(이때까지 와야 한다). 끝 점도 찍는다."""
        y = self.y[lane]
        self.b += [VLINE(x, y-30, y+24, 'mark'), T(x, y-38, label, 'lab'), DOT(x, y)]
        return self

    def divider(self, x, left=None, right=None, left_x=None, right_x=None):
        """세로 구분선 = 차례 1 | 차례 2 처럼 구간을 나눌 때."""
        top = self.y[self.first]
        self.b.append(VLINE(x, top-45, self.bottom+8))
        if left:
            self.b.append(T(left_x or x-160, top-34, left, 'lab'))
        if right:
            self.b.append(T(right_x or x+160, top-34, right, 'lab'))
        return self

    def note(self, lane, x, dy, text, cls='', anchor='start'):
        """줄 기준으로 글자만 놓기."""
        self.b.append(T(x, self.y[lane]+dy, text, cls, anchor))
        return self


# ------------------------------------------------------------------ 큰 그림
def text_width(s, size=14):
    """글자 폭 어림(check_report.py 와 같은 계산). 한글 한 글자 = 글자 크기의 0.95배."""
    w = 0.0
    for ch in s:
        if ch == ' ':
            w += 0.30
        elif ord(ch) >= 0x1100:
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
    return w*size


class BoxFigure:
    """큰 그림: 등장인물 2~3개를 상자로, 그 사이를 오가는 길을 번호 붙은 화살표로 그린다. 보고서의 첫 그림.

        fig = BoxFigure(['손님 앱', '가게 서버', '주방 화면'], subs={'손님 앱': ['메뉴 고르기', '알림 받기']})
        fig.part('가게 서버', '주문 장부', '주문을 차례로 적어 둠')          # 상자 안의 부품 (new=True 면 초록 = 이번에 새로 만든 것)
        fig.link('손님 앱', '가게 서버', '주문 보냄', what='고른 메뉴와 수량')  # 번호는 부른 순서대로 ①②③…
        fig.link('가게 서버', '손님 앱', '알림 보냄', what='"다 됐어요"', new=True)   # new=True 면 파랑 점선 = 새 길
        html = fig.render('이 그림의 한 문장') + cap('…') + fig.table()

    길은 이웃한 상자 사이에만 그린다. 길 이름이 상자 사이 폭보다 길면 오류를 낸다(이름을 줄인다).
    table() 은 그림과 같은 번호로 '길 | 누가 → 누구에게 | 무엇을' 표를 만든다. 큰 그림 바로 아래에 둔다.
    """
    NUM = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫'

    def __init__(self, names, subs=None, top=20):
        if not 2 <= len(names) <= 3:
            raise ValueError('등장인물은 2~3개. 더 많으면 묶거나 그림을 나눈다: %r' % (names,))
        self.names, self.top, self.subs = list(names), top, dict(subs or {})
        self.bw = 190 if len(names) == 3 else 260
        self.gap = (W - 40 - len(names)*self.bw)/(len(names)-1)
        self.x = {n: 20 + i*(self.bw+self.gap) for i, n in enumerate(self.names)}
        self.parts = {n: [] for n in self.names}
        self.links, self.rows = [], {}

    def part(self, actor, title, sub='', new=False):
        for text, size in ((title, 14.6), (sub, 13)):
            if text_width(text, size) > self.bw-36:
                raise ValueError('상자 안 글자가 길다(%.0f > %.0f): %s' % (text_width(text, size), self.bw-36, text))
        self.parts[actor].append((title, sub, new))
        return self

    def link(self, a, b, label, what='', new=False):
        ia, ib = self.names.index(a), self.names.index(b)
        if abs(ia-ib) != 1:
            raise ValueError('길은 이웃한 상자 사이에만 그린다: %s → %s' % (a, b))
        num = self.NUM[len(self.links)]
        text = num + ' ' + label
        if text_width(text, 14.6) > self.gap-14:
            raise ValueError('길 이름이 길다(%.0f > %.0f). 줄인다: %s' % (text_width(text, 14.6), self.gap-14, label))
        pair = min(ia, ib)
        row = self.rows.get(pair, 0)
        self.rows[pair] = row+1
        self.links.append(dict(a=a, b=b, text=text, what=what, new=new, pair=pair, row=row, right=ib > ia))
        return num

    def render(self, label):
        nrow = max(list(self.rows.values()) or [1])
        npart = max(len(v) for v in self.parts.values())
        nsub = max([len(v) for v in self.subs.values()] or [0])
        body = max(nrow*48 + 24, npart*74 + 4, nsub*22 + 40, 110)
        h = 52 + body
        b = []
        for n in self.names:
            x, cx = self.x[n], self.x[n] + self.bw/2
            b += [R(x, self.top, self.bw, h, 'box', 10), T(cx, self.top+32, n, 'h')]
            for k, (title, sub, new) in enumerate(self.parts[n]):
                y = self.top + 52 + k*74
                b += [R(x+12, y, self.bw-24, 62, 'okbox' if new else 'inner', 8), T(cx, y+(26 if sub else 36), title, 'b')]
                if sub:
                    b.append(T(cx, y+46, sub, 'lab'))
            if not self.parts[n]:
                for k, line in enumerate(self.subs.get(n, [])):
                    b.append(T(cx, self.top+78+k*22, line, 'lab'))
        for ln in self.links:
            left = self.x[self.names[ln['pair']]] + self.bw
            x1, x2, y = left+3, left+self.gap-3, self.top + 76 + ln['row']*48
            b.append(A(x1, y, x2-2, y, 'arn' if ln['new'] else 'ar') if ln['right'] else A(x2, y, x1+2, y, 'arn' if ln['new'] else 'ar'))
            b.append(T((x1+x2)/2, y-9, ln['text'], 'newt' if ln['new'] else ''))
        return svg(W, self.top + h + 24, label, b)

    def table(self):
        return table(['길', '누가 → 누구에게', '무엇을'], [[ln['text'], '%s → %s' % (ln['a'], ln['b']), ln['what']] for ln in self.links])


# ------------------------------------------------------------------ 글 부품
def tags(*names):
    return '<p>' + ''.join('<span class="tag">%s</span>' % n for n in names) + '</p>'


def cap(text):
    """그림 바로 아래 한두 문장: 무엇을 그렸는지, 실제와 다르게 그린 점(비례 아님 등), 숫자의 조건."""
    return '<p class="cap">%s</p>' % text


def card(title, text, kind=''):
    """kind: ''(보통) w(주황 = 전) g(초록 = 지금) n(파랑)"""
    return '<div class="card%s"><b>%s</b><p>%s</p></div>' % ((' '+kind) if kind else '', title, text)


def big_card(title, value, note='', kind=''):
    """숫자 카드. note 에는 그 숫자를 잰 조건을 쓴다(속도, 횟수, 중앙값 등)."""
    return '<div class="card%s"><b>%s</b><p class="big">%s%s</p></div>' % ((' '+kind) if kind else '', title, value, (' <i>%s</i>' % note) if note else '')


def cards(*items):
    return '<div class="cards">' + ''.join(items) + '</div>'


def table(headers, rows):
    h = ''.join('<th>%s</th>' % c for c in headers)
    r = ''.join('<tr>' + ''.join('<td>%s</td>' % c for c in row) + '</tr>' for row in rows)
    return '<div class="wrap"><table><tr>%s</tr>%s</table></div>' % (h, r)


def easy(text):
    """'쉽게 말하면' 상자: 일상 비유 하나. 절마다 많아야 하나."""
    return '<div class="easy"><b>쉽게 말하면</b> %s</div>' % text


# ------------------------------------------------------------------ 페이지
_LIGHT = ('--bg:#f4f5f7;--card:#fff;--fg:#1c2530;--sub:#5b6673;--line:#c9ced6;--inner:#f3f5f8;--wait:#b86e00;--waitfg:#a35f00;--waitbg:#fbf0dc;'
          '--ok:#1f8a5b;--okfg:#17734b;--okbg:#e3f4ec;--new:#0b6fa4;--late:#f3d6d6;--latefg:#a23a3a;--cell:#eef0f4;--hot2:#e9c98f')
_DARK = ('--bg:#14181d;--card:#1d232a;--fg:#e7eaee;--sub:#a2acb8;--line:#3a434e;--inner:#252d36;--wait:#e0962a;--waitfg:#f0ab45;--waitbg:#3a2d14;'
         '--ok:#3bb07c;--okfg:#5fd19c;--okbg:#17352a;--new:#57b4e6;--late:#4a2526;--latefg:#f08a8a;--cell:#262e37;--hot2:#6b5326;color-scheme:dark')

CSS = (':root{' + _LIGHT + '}\n@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){' + _DARK + '}}\n:root[data-theme="dark"]{' + _DARK + '}\n' + """
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.7 "Malgun Gothic","맑은 고딕",system-ui,sans-serif}
main{max-width:980px;margin:0 auto;padding:32px 16px 72px}
h1{font-size:1.9rem;line-height:1.3;margin:6px 0 10px}
h2{font-size:1.4rem;margin:56px 0 4px;padding-top:22px;border-top:2px solid var(--line)}
h2 small{display:block;font-size:.85rem;font-weight:600;color:var(--new);letter-spacing:.04em}
h3{font-size:1.05rem;margin:22px 0 4px}
p{margin:8px 0;max-width:46em}
.sub{color:var(--sub)} .tag{display:inline-block;font-size:.82rem;color:var(--sub);border:1px solid var(--line);border-radius:99px;padding:1px 10px;margin-right:6px}
.fig{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 10px;margin:14px 0 6px;overflow-x:auto}
.fig svg{display:block;width:100%;min-width:680px;height:auto}
.cap{color:var(--sub);font-size:.9rem;margin:0 0 14px}
svg text{font-family:inherit;font-size:14px;fill:var(--fg)}
svg .h{font-size:16px;font-weight:700} svg .b{font-weight:700} svg .lab{fill:var(--sub);font-size:13px}
svg .box{fill:var(--card);stroke:var(--line);stroke-width:1.5} svg .inner{fill:var(--inner);stroke:var(--line)} svg .okbox{fill:var(--okbg);stroke:var(--ok);stroke-width:1.5}
svg .lane{stroke:var(--line);stroke-width:1.5} svg .dot{fill:var(--fg)}
svg .ar{stroke:var(--fg);stroke-width:1.7;fill:none;marker-end:url(#ah)}
svg .arn{stroke:var(--new);stroke-width:2.2;stroke-dasharray:6 4;fill:none;marker-end:url(#ahn)}
svg .fat{stroke:var(--ok);stroke-width:7;fill:none;marker-end:url(#aho)}
svg .wait{fill:var(--wait)} svg .waitt{fill:var(--waitfg);font-weight:700}
svg .ok{fill:var(--ok)} svg .okt{fill:var(--okfg);font-weight:700} svg .onok{fill:#fff;font-weight:700;font-size:13px}
svg .newt{fill:var(--new);font-weight:700}
svg .late{fill:var(--late)} svg .latet{fill:var(--latefg);font-weight:700}
svg .mark{stroke:var(--fg);stroke-width:2;stroke-dasharray:3 3}
svg .cell{fill:var(--cell);stroke:var(--line);stroke-width:.8} svg .hot{fill:var(--wait);stroke:var(--line);stroke-width:.8} svg .hot2{fill:var(--hot2);stroke:var(--line);stroke-width:.8}
svg .thin{stroke:var(--wait);stroke-width:1;opacity:.75} svg .thinok{stroke:var(--ok);stroke-width:1.2;opacity:.8}
svg .blk{fill:var(--inner);stroke:var(--line);stroke-width:1.3} svg .blkw{fill:var(--waitbg);stroke:var(--wait);stroke-width:1.5} svg .blkok{fill:var(--okbg);stroke:var(--ok);stroke-width:1.5}
svg .brace{stroke:var(--sub);stroke-width:1.5;fill:none}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:12px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;min-width:0}
.card>b{display:block;margin-bottom:2px} .card p{margin:2px 0;font-size:.95rem}
.card.w{border-left:5px solid var(--wait)} .card.g{border-left:5px solid var(--ok)} .card.n{border-left:5px solid var(--new)}
.card p.big{font-size:1.5rem;font-weight:700;line-height:1.3} .card p.big i{font-style:normal;color:var(--sub);font-weight:400;font-size:1rem}
.easy{background:var(--card);border-left:5px solid var(--new);border-radius:0 10px 10px 0;padding:10px 16px;margin:14px 0;max-width:46em}
.easy b{color:var(--new)}
.wrap{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:10px;margin:12px 0}
table{border-collapse:collapse;width:100%;min-width:640px;font-size:.95rem}
th,td{text-align:left;vertical-align:top;padding:9px 12px;border-bottom:1px solid var(--line)}
th{color:var(--sub);font-size:.85rem;white-space:nowrap} tr:last-child td{border-bottom:0}
ol.toc{columns:2;column-gap:32px;padding-left:22px;margin:10px 0} ol.toc li{break-inside:avoid}
a{color:var(--new)} ul,ol{padding-left:22px;margin:8px 0;max-width:46em}
@media (max-width:640px){ol.toc{columns:1}}
""")

DEFS = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>'
        '<marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" style="fill:var(--fg)"/></marker>'
        '<marker id="ahn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" style="fill:var(--new)"/></marker>'
        '<marker id="aho" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3" markerHeight="3" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" style="fill:var(--ok)"/></marker>'
        '</defs></svg>')


def page(title, body, out=None):
    """title = 브라우저 탭 이름(짧게). body = <h1>부터의 HTML. out 을 주면 파일로 쓴다."""
    html = ('<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>%s</title>\n<style>%s</style>\n</head>\n<body>\n%s\n<main>\n%s\n</main>\n</body>\n</html>\n' % (title, CSS, DEFS, body))
    if out is not None:
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding='utf-8', newline='\n')
        print(out.name, len(html))
    return html
