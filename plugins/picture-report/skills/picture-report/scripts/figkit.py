"""figkit: 그림 설명 보고서를 만드는 그리기 도구 (표준 라이브러리만 사용).

보고서마다 build_<이름>.py 를 하나 만들고 이 파일을 import 해서 쓴다. 그림을 손으로 고치지 말고 스크립트를 고쳐 다시 만든다.

    import sys; sys.path.insert(0, r'<스킬 폴더>/scripts')
    from figkit import *

들어 있는 것
  T, R, A, DOT, VLINE, svg   기본 도형 (글자, 상자, 화살표, 점, 세로선, 그림 틀)
  BoxFigure                  "큰 그림": 등장인물을 상자로, 오가는 길을 번호 붙은 화살표로. 상자 2~3개가 옆으로 나란하고 이웃끼리만 주고받을 때
  Diagram                    "이어 그리기": 상자를 놓고 화살표는 이름으로 잇는다. 상자 안의 부품끼리 잇기, 위아래로 놓기, 꺾어 가기
  LaneFigure                 "줄 그림": 등장인물마다 가로줄 하나, 왼쪽에서 오른쪽으로 시간. 하나를 따라가 보기, 전/지금 비교
  CellFigure                 "칸 그림": 흩어진 것을 한곳에 모았다, 하나씩 하던 것을 한 번에 한다
  cards, card, big_card, table, easy, cap, tags   글 부품
  page                       완성된 HTML 한 파일 (밝은/어두운 화면, 외부 자원 없음)

화살표는 좌표로 그리지 않는다. 어디에서 어디로 가는지를 이름으로 말하면(link, arrow) 끝점은 도구가 계산한다.
도구는 화살표마다 "어디에서 어디로"를 그림 안에 적어 두고(data-from, data-to), check_report.py 가 그것으로 화살표가 붙어 있는지 본다.
page() 는 파일을 쓴 뒤 그림 검사를 한 번 돌려 틀린 곳(FAIL)을 바로 보여 준다. 끝낼 때는 check_report.py 를 따로 돌린다(캡처, 글 검사).

색의 뜻은 모든 그림에서 같다 (바꾸지 않는다)
  주황 wait  = 줄이고 싶은 기다림 / 전의 문제
  초록 ok    = 얻은 것 / 좋아진 것
  파랑 점선 arn = 이번에 새로 생긴 길
  검정 ar    = 전과 지금이 같은 것
"""
import html as _html
import re as _re
from pathlib import Path

W = 900   # 모든 그림의 가로 폭(viewBox). 바꾸지 않는다.


# ------------------------------------------------------------------ 기본 도형
def _at(**kw):
    """data-* 속성. 검사 도구가 '이 화살표는 어느 상자에서 어느 상자로 가나'를 이것으로 안다."""
    return ''.join(' data-%s="%s"' % (k.replace('_', '-'), _html.escape(str(v), quote=True)) for k, v in kw.items() if v is not None)


def T(x, y, s, cls='', anchor='middle', attrs=''):
    """글자. cls: ''(보통) h(제목) b(굵게) lab(흐린 작은 글씨) waitt okt newt latet(색 글씨) onok(초록 막대 위 흰 글씨)"""
    return '<text x="%s" y="%s" text-anchor="%s"%s%s>%s</text>' % (x, y, anchor, (' class="%s"' % cls) if cls else '', attrs, s)


def R(x, y, w, h, cls, rx=4, attrs=''):
    """상자·막대. cls: box inner okbox(상자) wait ok late(막대) blk blkw blkok(순서 블록) cell hot hot2(칸)"""
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" class="%s"%s/>' % (x, y, w, h, rx, cls, attrs)


def A(x1, y1, x2, y2, cls='ar', attrs=''):
    """화살표. cls: ar(검정) arn(파랑 점선 = 새 길).
    상자와 상자를 잇는 화살표를 이것으로 좌표를 적어 그리지 않는다. Diagram.link / BoxFigure.link / Panel.arrow 를 쓴다(끝점을 도구가 계산한다)."""
    return '<line x1="%s" y1="%s" x2="%s" y2="%s" class="%s"%s/>' % (x1, y1, x2, y2, cls, attrs)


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

    x 좌표는 150(줄 시작)~885(줄 끝) 사이. 이웃한 화살표는 글자 폭만큼 떨어뜨린다(한글 한 글자 약 14).
    """

    def __init__(self, names, gap=90, head=90, foot=50):
        self.names, self.gap, self.head, self.foot = list(names), gap, head, foot
        self.body, self.top, self.npanel = [], 0, 0

    def panel(self, title=None):
        """title 을 주지 않으면 제목 없는 한 장(지금 구조에서 하나를 따라가 보는 그림)."""
        if self.top:
            self.body.append('<line x1="20" y1="%d" x2="885" y2="%d" class="lane"/>' % (self.top, self.top))
        self.npanel += 1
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
        self.k, self.narrow = fig.npanel, 0
        if title:
            self.b.append(T(20, y0-55, title, 'h', 'start'))
        for n in fig.names:
            self.b += [T(20, self.y[n]+5, n, 'b', 'start'),
                       '<line x1="150" y1="%d" x2="885" y2="%d" class="lane"%s/>' % (self.y[n], self.y[n], _at(lane='%d:%s' % (self.k, n)))]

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
        self.narrow += 1
        aid = 'p%da%d' % (self.k, self.narrow)
        self.b.append(A(x, y1, to_x, y2, 'arn' if new else 'ar', _at(id=aid, **{'from': 'lane:%d:%s' % (self.k, a), 'to': 'lane:%d:%s' % (self.k, b)})))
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
        self.b.append(T(lx, ly, label, cls, anchor, _at(**{'for': aid})))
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
    """글자 폭 어림(check_report.py 와 같은 계산). 한글 한 글자 = 글자 크기의 1.0배, 맑은 고딕 기준."""
    w = 0.0
    for ch in s:
        if ch == ' ':
            w += 0.35
        elif ord(ch) >= 0x1100:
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
    return w*size


_TIP = 3     # 화살표 선을 상자 변에서 이만큼 짧게 끝내면, 화살표 머리 끝이 변에 닿는다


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
            b += [R(x, self.top, self.bw, h, 'box', 10, _at(node=n)), T(cx, self.top+32, n, 'h')]
            for k, (title, sub, new) in enumerate(self.parts[n]):
                y = self.top + 52 + k*74
                b += [R(x+12, y, self.bw-24, 62, 'okbox' if new else 'inner', 8, _at(node='%s/%s' % (n, title))), T(cx, y+(26 if sub else 36), title, 'b')]
                if sub:
                    b.append(T(cx, y+46, sub, 'lab'))
            if not self.parts[n]:
                for k, line in enumerate(self.subs.get(n, [])):
                    b.append(T(cx, self.top+78+k*22, line, 'lab'))
        for k, ln in enumerate(self.links):
            left = self.x[self.names[ln['pair']]] + self.bw
            x1, x2, y = left, left+self.gap, self.top + 76 + ln['row']*48     # 상자 변에서 시작해, 머리 끝이 맞은편 변에 닿는다
            at = _at(id='L%d' % (k+1), **{'from': ln['a'], 'to': ln['b']})
            b.append(A(x1, y, x2-_TIP, y, 'arn' if ln['new'] else 'ar', at) if ln['right'] else A(x2, y, x1+_TIP, y, 'arn' if ln['new'] else 'ar', at))
            b.append(T((x1+x2)/2, y-9, ln['text'], 'newt' if ln['new'] else '', attrs=_at(**{'for': 'L%d' % (k+1)})))
        return svg(W, self.top + h + 24, label, b)

    def table(self):
        return table(['길', '누가 → 누구에게', '무엇을'], [[ln['text'], '%s → %s' % (ln['a'], ln['b']), ln['what']] for ln in self.links])


# ------------------------------------------------------------------ 이어 그리기
_OUT = {'right': (1, 0), 'left': (-1, 0), 'top': (0, -1), 'bottom': (0, 1)}
_FACE = {('right', 'left'), ('left', 'right'), ('bottom', 'top'), ('top', 'bottom')}


def _hit(p, q, r, pad=0.0):
    """선분 p-q 가 사각형 r=(x0, y0, x1, y1)을 pad 만큼 키운 것에 닿나."""
    xa, ya, xb, yb = r[0]-pad, r[1]-pad, r[2]+pad, r[3]+pad
    if xa >= xb or ya >= yb:
        return False
    dx, dy = q[0]-p[0], q[1]-p[1]
    t0, t1 = 0.0, 1.0
    for a, c in ((-dx, p[0]-xa), (dx, xb-p[0]), (-dy, p[1]-ya), (dy, yb-p[1])):
        if a == 0:
            if c < 0:
                return False
        else:
            t = c/a
            if a < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def _tbox(x, y, s, size=14, bold=False, anchor='middle'):
    """글자가 차지하는 사각형(check_report.py 와 같은 어림)."""
    w = text_width(s, size)*(1.04 if bold else 1.0)
    x0 = x - w/2 if anchor == 'middle' else (x - w if anchor == 'end' else x)
    return (x0, y-size*0.80, x0+w, y+size*0.22)


def _conflict(p, q, u, v):
    """가로·세로 선분 둘이 서로 방해하나: 'overlap'(나란히 붙어 겹침) 'cross'(가로지름) None."""
    hp, hu = p[1] == q[1], u[1] == v[1]
    if hp == hu:
        k, m = (1, 0) if hp else (0, 1)
        if abs(p[k]-u[k]) < 12 and min(max(p[m], q[m]), max(u[m], v[m])) - max(min(p[m], q[m]), min(u[m], v[m])) >= 8:
            return 'overlap'
        return None
    h, w = ((p, q), (u, v)) if hp else ((u, v), (p, q))
    if min(h[0][0], h[1][0])-6 < w[0][0] < max(h[0][0], h[1][0])+6 and min(w[0][1], w[1][1])-6 < h[0][1] < max(w[0][1], w[1][1])+6:
        return 'cross'
    return None


class Diagram:
    """이어 그리기: 상자를 놓고, 화살표는 "어느 상자에서 어느 상자로"만 말한다.
    화살표가 붙는 자리, 꺾이는 길, 이름을 놓을 자리는 도구가 계산한다. 그래서 상자를 옮겨도 화살표가 끊어지지 않는다.
    BoxFigure 로 안 되는 구조 그림에 쓴다: 상자 안의 부품끼리 잇기, 위아래로 놓기, 한 칸 건너 잇기.

        g = Diagram()
        g.row(['손님 앱', '가게 서버', '주방 화면'], y=30, h=230)                       # 맨 바깥 상자 셋을 한 줄에
        g.col(['주문 받기', '주문 장부', '알림 보내기'], x=372, w=156, y=84, h=46, parent='가게 서버')   # 상자 안의 부품을 위아래로
        g.box('결제 회사', 355, 320, 190, 60, sub='카드 승인')                          # 자리를 직접 정할 수도 있다 (x, y, 폭, 높이)
        g.link('손님 앱', '주문 받기', '주문 보냄', what='고른 메뉴와 수량')              # 번호는 부른 순서대로 ①②③…
        g.link('주문 받기', '주문 장부', '적어 둠')
        g.link('알림 보내기', '손님 앱', '알림', new=True)                               # new=True 면 파랑 점선 = 새 길
        html = g.render('이 그림의 한 문장') + cap('…') + g.table()

    도구가 하는 일
      - 화살표는 상자의 변에서 시작하고, 화살표 머리 끝이 맞은편 상자의 변에 닿는다. 좌표를 적지 않는다.
      - 한 변에 화살표가 여럿이면 간격을 두고 나눠 붙인다. 마주 보는 상자 사이는 되도록 곧게 긋는다.
      - 곧게 갈 수 없으면 직각으로 꺾는다. 다른 상자를 지나가거나 다른 화살표와 겹치거나 가로지르는 길은 쓰지 않는다.
      - 이름은 자기 화살표 옆 빈자리에 놓는다(선·상자·다른 이름과 겹치지 않는 자리).
      - 길이나 이름 자리를 못 찾으면 그리지 않고 오류를 낸다. 그때는 상자를 옮기거나, 이름을 줄이거나, 그림을 나눈다.
        어느 변에 붙일지만 side_a= side_b= ('left' 'right' 'top' 'bottom')로 정해 줄 수 있다. 꺾이는 좌표를 직접 적는 방법은 없다.

    잘 놓는 법 (화살표가 곧아진다)
      - 주된 흐름은 읽는 방향(왼쪽에서 오른쪽, 위에서 아래)으로 놓는다.
      - 곁가지(저장소, 바깥 회사)는 그것을 쓰는 상자 바로 위나 아래에 놓는다. 화살표가 한 줄로 끝난다.
      - 되돌아가는 화살표가 지나갈 쪽은 비워 둔다.
    """
    NUM = '①②③④⑤⑥⑦⑧⑨⑩'

    def __init__(self, numbered=True):
        self.b, self.links, self.numbered = {}, [], numbered

    # ---- 상자
    def _known(self, name):
        if name not in self.b:
            import difflib
            close = difflib.get_close_matches(name, list(self.b), 3, 0.4)
            raise ValueError('없는 상자: %s%s' % (name, (' (혹시 %s?)' % ', '.join(close)) if close else ''))

    def box(self, name, x, y, w, h, sub=(), parent=None, new=False):
        """상자 하나. name 이 상자에 적히는 이름이자 link 에서 부르는 이름이다. sub = 이름 아래 작은 글(한두 줄). parent = 이 상자가 들어갈 바깥 상자."""
        if name in self.b:
            raise ValueError('상자 이름이 겹친다: %s' % name)
        if parent is not None:
            self._known(parent)
        self.b[name] = dict(x=float(x), y=float(y), w=float(w), h=float(h), sub=[sub] if isinstance(sub, str) else list(sub), parent=parent, new=new)
        return self

    def row(self, names, y, h, w=None, parent=None, subs=None):
        """상자 여러 개를 한 줄에 고르게 놓는다. parent 를 주면 그 상자 안쪽 폭에 맞춘다. subs = {이름: 작은 글}."""
        n = len(names)
        if parent is None:
            x0, x1, w = 20.0, W-20.0, w or {1: 260, 2: 260, 3: 190}.get(n, 150)
        else:
            self._known(parent)
            P = self.b[parent]
            x0, x1 = P['x']+14, P['x']+P['w']-14
            w = w or (x1-x0-(n-1)*16)/n
        step = (x1-x0-w)/(n-1) if n > 1 else 0
        first = x0 if n > 1 else (x0+x1-w)/2
        for i, nm in enumerate(names):
            self.box(nm, first+i*step, y, w, h, (subs or {}).get(nm, ()), parent)
        return self

    def col(self, names, x, w, y, h, gap=14, parent=None, subs=None):
        """상자 여러 개를 위아래로 쌓는다(상자 안의 부품에 쓴다)."""
        for i, nm in enumerate(names):
            self.box(nm, x, y+i*(h+gap), w, h, (subs or {}).get(nm, ()), parent)
        return self

    def link(self, a, b, label, what='', new=False, side_a=None, side_b=None):
        """a 에서 b 로 가는 화살표. label 은 오가는 것의 이름(꼭 있어야 한다). what 은 table() 에 들어갈 설명."""
        self._known(a)
        self._known(b)
        if a == b:
            raise ValueError('자기 자신에게 가는 화살표는 그리지 않는다: %s' % a)
        for s in (side_a, side_b):
            if s is not None and s not in _OUT:
                raise ValueError("변은 'left' 'right' 'top' 'bottom' 중 하나: %r" % (s,))
        if not label.strip():
            raise ValueError('화살표마다 이름이 있어야 한다: %s → %s' % (a, b))
        if len(self.links) >= len(self.NUM):
            raise ValueError('길이 %d개를 넘는다. 그림을 나눈다' % len(self.NUM))
        num = self.NUM[len(self.links)]
        self.links.append(dict(a=a, b=b, text=(num + ' ' + label) if self.numbered else label, what=what, new=new, pa=side_a, pb=side_b))
        return num

    # ---- 계산
    def _rect(self, n, pad=0.0):
        B = self.b[n]
        return (B['x']-pad, B['y']-pad, B['x']+B['w']+pad, B['y']+B['h']+pad)

    def _anc(self, n):
        out = []
        while self.b[n]['parent'] is not None:
            n = self.b[n]['parent']
            out.append(n)
        return out

    def _port(self, n, side, off=0.0):
        x0, y0, x1, y1 = self._rect(n)
        if side in ('left', 'right'):
            return (x1 if side == 'right' else x0, (y0+y1)/2 + off)
        return ((x0+x1)/2 + off, y1 if side == 'bottom' else y0)

    def _default(self, a, b):
        ra, rb = self._rect(a), self._rect(b)
        dx, dy = (rb[0]+rb[2]-ra[0]-ra[2])/2, (rb[1]+rb[3]-ra[1]-ra[3])/2
        sepx, sepy = rb[0] >= ra[2] or ra[0] >= rb[2], rb[1] >= ra[3] or ra[1] >= rb[3]
        horiz = True if (sepx and not sepy) else (False if (sepy and not sepx) else abs(dx) >= abs(dy))
        if horiz:
            return ('right', 'left') if dx > 0 else ('left', 'right')
        return ('bottom', 'top') if dy > 0 else ('top', 'bottom')

    def _check(self):
        names = list(self.b)
        kids = {n: [m for m in names if self.b[m]['parent'] == n] for n in names}
        ntop = sum(self.b[n]['parent'] is None for n in names)
        if ntop > 4 or len(names) > 10:
            raise ValueError('상자가 많다(맨 바깥 %d개, 모두 %d개). 맨 바깥 4개, 모두 10개까지. 묶거나 그림을 나눈다' % (ntop, len(names)))
        for n in names:
            B, r = self.b[n], self._rect(n)
            if r[0] < 4 or r[2] > W-4 or r[1] < 4:
                raise ValueError('상자가 그림 밖으로 나간다(가로 4~%d): %s' % (W-4, n))
            if text_width(n, 16)*1.04 > B['w']-16 or any(text_width(s, 13) > B['w']-16 for s in B['sub']):
                raise ValueError('상자 안 글자가 상자보다 길다. 글을 줄이거나 상자를 넓힌다: %s' % n)
            if kids[n] and B['sub']:
                raise ValueError('부품이 든 상자에는 작은 글(sub)을 쓰지 않는다: %s' % n)
            if not kids[n] and 24 + 20*len(B['sub']) > B['h']-8:
                raise ValueError('상자가 낮아 글이 들어가지 않는다: %s' % n)
            if B['parent'] is not None:
                P = self._rect(B['parent'])
                if r[0] < P[0]+10 or r[2] > P[2]-10 or r[1] < P[1]+44 or r[3] > P[3]-10:
                    raise ValueError('부품 "%s"이 상자 "%s" 안쪽에 있지 않다(위 44, 나머지 10 여백)' % (n, B['parent']))
        for i, n in enumerate(names):
            for m in names[i+1:]:
                if n in self._anc(m) or m in self._anc(n):
                    continue
                a, c = self._rect(n, 12), self._rect(m)
                if a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]:
                    raise ValueError('두 상자가 겹치거나 너무 붙었다(사이 12 이상): %s / %s' % (n, m))
        return kids

    @staticmethod
    def _cands(s, sa, e, sb):
        ha, hb = sa in ('left', 'right'), sb in ('left', 'right')
        ks = [0] + [d*k for k in range(1, 13) for d in (1, -1)]
        if ha == hb:
            m = 0 if ha else 1                          # 길이 뻗는 축 (0 = 가로)
            pt = (lambda v, w: (v, w)) if ha else (lambda v, w: (w, v))
            if sa != sb:
                if abs(s[1-m]-e[1-m]) < 0.5:
                    yield [s, e]
                    return
                mid = (s[m]+e[m])/2
                for k in ks:
                    yield [s, pt(mid+16*k, s[1-m]), pt(mid+16*k, e[1-m]), e]
            else:
                o = _OUT[sa][m]
                edge = max(s[m], e[m]) if o > 0 else min(s[m], e[m])
                for k in range(8):
                    yield [s, pt(edge+o*(24+16*k), s[1-m]), pt(edge+o*(24+16*k), e[1-m]), e]
        elif ha:
            yield [s, (e[0], s[1]), e]
        else:
            yield [s, (s[0], e[1]), e]

    def _ok(self, pts, L, sa, sb, obst, titles, routes):
        """길이 쓸 만하면 다른 화살표와 가로지르는 횟수를, 아니면 None 을 돌려준다."""
        segs = list(zip(pts, pts[1:]))
        sign = lambda v: (v > 0) - (v < 0)
        for i, (p, q) in enumerate(segs):
            need = 24 if len(segs) == 1 else (16 if i in (0, len(segs)-1) else 10)
            if abs(q[0]-p[0]) + abs(q[1]-p[1]) < need:
                return None
        d0 = (sign(segs[0][1][0]-segs[0][0][0]), sign(segs[0][1][1]-segs[0][0][1]))
        d1 = (sign(segs[-1][1][0]-segs[-1][0][0]), sign(segs[-1][1][1]-segs[-1][0][1]))
        if d0 != _OUT[sa] or d1 != (-_OUT[sb][0], -_OUT[sb][1]):
            return None
        own = (self._rect(L['a'], -1), self._rect(L['b'], -1))
        for p, q in segs:
            if any(_hit(p, q, r, 6) for r in obst) or any(_hit(p, q, r, 3) for r in titles) or any(_hit(p, q, r) for r in own):
                return None
        cross = 0
        for r in routes:
            for u, v in zip(r, r[1:]):
                for p, q in segs:
                    c = _conflict(p, q, u, v)
                    if c == 'overlap':
                        return None
                    cross += c == 'cross'
        return cross

    def _route(self, L, sa, sb, oa, ob, obst, titles, routes):
        s, e = self._port(L['a'], sa, oa), self._port(L['b'], sb, ob)
        crossing = False
        for pts in self._cands(s, sa, e, sb):
            c = self._ok(pts, L, sa, sb, obst, titles, routes)
            if c == 0:
                return pts
            crossing = crossing or bool(c)
        return 'cross' if crossing else None

    # ---- 그리기
    def render(self, label):
        kids = self._check()
        names, body, texts, titles = list(self.b), [], [], []
        for n in names:
            B = self.b[n]
            x, y, w, h, nested = B['x'], B['y'], B['w'], B['h'], B['parent'] is not None
            cx = x + w/2
            body.append(R(x, y, w, h, 'okbox' if B['new'] else ('inner' if nested else 'box'), 8 if nested else 10, _at(node=n)))
            if kids[n]:
                body.append(T(cx, y+30, n, 'h'))
                titles.append(_tbox(cx, y+30, n, 16, True))
            else:
                ty = y + h/2 + 5 - len(B['sub'])*10
                body.append(T(cx, ty, n, 'b' if nested else 'h'))
                texts.append(_tbox(cx, ty, n, 14 if nested else 16, True))
                for i, s in enumerate(B['sub']):
                    body.append(T(cx, ty+20*(i+1), s, 'lab'))
                    texts.append(_tbox(cx, ty+20*(i+1), s, 13))
        texts += titles

        def obstacles(L):
            skip = {L['a'], L['b']} | set(self._anc(L['a'])) | set(self._anc(L['b']))
            skip |= {m for m in names if L['a'] in self._anc(m) or L['b'] in self._anc(m)}
            return [self._rect(m) for m in names if m not in skip]

        # 1. 어느 변에 붙일지: 마주 보는 변부터, 막히면 다른 변
        for L in self.links:
            if L['a'] in self._anc(L['b']) or L['b'] in self._anc(L['a']):
                raise ValueError('상자와 그 안의 부품은 잇지 않는다: %s → %s' % (L['a'], L['b']))
            da, db = self._default(L['a'], L['b'])
            pairs = [(sa, sb) for sa in _OUT for sb in _OUT if L['pa'] in (None, sa) and L['pb'] in (None, sb)]

            def cost(pr):
                s, e = self._port(L['a'], pr[0]), self._port(L['b'], pr[1])
                return ((pr[0] != da) + (pr[1] != db), abs(s[0]-e[0]) + abs(s[1]-e[1]))
            for sa, sb in sorted(pairs, key=cost):
                if isinstance(self._route(L, sa, sb, 0, 0, obstacles(L), titles, []), list):
                    L['sa'], L['sb'] = sa, sb
                    break
            else:
                raise ValueError('%s → %s: 다른 상자에 막혀 갈 길이 없다. 상자 자리를 옮기거나 그림을 나눈다' % (L['a'], L['b']))

        # 2. 한 변에 여럿이면 나눠 붙인다 (맞은편 상자의 자리 순서대로 놓아 서로 엇갈리지 않게)
        groups, off = {}, {}
        for i, L in enumerate(self.links):
            groups.setdefault((L['a'], L['sa']), []).append((i, 'a'))
            groups.setdefault((L['b'], L['sb']), []).append((i, 'b'))
        axis = lambda side: 1 if side in ('left', 'right') else 0          # 그 변이 뻗은 축 (1 = 세로)
        mid = lambda n, m: (self._rect(n)[m] + self._rect(n)[m+2])/2
        for (n, side), items in groups.items():
            m = axis(side)
            length = self._rect(n)[m+2] - self._rect(n)[m]
            items.sort(key=lambda it: (round(mid(self.links[it[0]]['b' if it[1] == 'a' else 'a'], m)), it[0]))
            k = len(items)
            step = min(44.0, (length-32)/(k-1)) if k > 1 else 0.0
            if k > 1 and step < 14:
                raise ValueError('"%s"의 한 변에 화살표 %d개는 많다(필요한 길이 %d). 상자를 키우거나 다른 변에 붙인다(side_a, side_b)' % (n, k, 32+14*(k-1)))
            for j, it in enumerate(items):
                off[it] = (j-(k-1)/2)*step
        for i, L in enumerate(self.links):                                    # 마주 보는 변끼리는 높이를 맞춰 곧게
            if (L['sa'], L['sb']) not in _FACE:
                continue
            m = axis(L['sa'])
            la, lb = (self._rect(L[e])[m+2] - self._rect(L[e])[m] for e in 'ab')
            lead = 'a' if (la, L['a']) <= (lb, L['b']) else 'b'
            follow = 'b' if lead == 'a' else 'a'
            c = mid(L[lead], m) + off[(i, lead)]
            r = self._rect(L[follow])
            if not r[m]+16 <= c <= r[m+2]-16:
                continue
            same = lambda j: {self.links[j]['a'], self.links[j]['b']} == {L['a'], L['b']} and (self.links[j]['sa'], self.links[j]['sb']) in _FACE
            others = [it for it in groups[(L[follow], L['s'+follow])] if it != (i, follow) and not same(it[0])]
            if all(abs(mid(L[follow], m) + off[it] - c) >= 14 for it in others):
                off[(i, follow)] = c - mid(L[follow], m)

        # 3. 길: 짧은 것부터. 다른 상자·다른 화살표를 피한다
        def span(i):
            L = self.links[i]
            s, e = self._port(L['a'], L['sa'], off[(i, 'a')]), self._port(L['b'], L['sb'], off[(i, 'b')])
            return abs(s[0]-e[0]) + abs(s[1]-e[1])
        routes = {}
        for i in sorted(range(len(self.links)), key=span):
            L = self.links[i]
            pts = self._route(L, L['sa'], L['sb'], off[(i, 'a')], off[(i, 'b')], obstacles(L), titles, list(routes.values()))
            if not isinstance(pts, list):
                why = '다른 화살표와 가로지른다' if pts == 'cross' else '다른 상자나 화살표에 막힌다'
                raise ValueError('%s → %s (%s): %s. 상자 자리를 옮기거나, 붙는 변을 정하거나(side_a, side_b), 그림을 나눈다' % (L['a'], L['b'], L['text'], why))
            routes[i] = pts

        # 4. 이름: 자기 화살표 옆 빈자리
        def clear(r, own):
            if r[0] < 6 or r[2] > W-6 or r[1] < 4:
                return False
            if any(r[0] < t[2]+4 and t[0]-4 < r[2] and r[1] < t[3]+4 and t[1]-4 < r[3] for t in texts):
                return False
            for n in names:
                R_ = self._rect(n)
                outside = r[2] <= R_[0]-5 or r[0] >= R_[2]+5 or r[3] <= R_[1]-5 or r[1] >= R_[3]+5
                inside = kids[n] and r[0] >= R_[0]+5 and r[2] <= R_[2]-5 and r[1] >= R_[1]+5 and r[3] <= R_[3]-5
                if not (outside or inside):
                    return False
            return not any(_hit(p, q, r, 3 if j == own else 8) for j, pts in routes.items() for p, q in zip(pts, pts[1:]))

        def spots(pts, w):
            segs = list(zip(pts, pts[1:]))
            length = lambda s: abs(s[1][0]-s[0][0]) + abs(s[1][1]-s[0][1])
            hs = sorted((s for s in segs if s[0][1] == s[1][1]), key=lambda s: -length(s))
            vs = sorted((s for s in segs if s[0][1] != s[1][1]), key=lambda s: -length(s))
            for p, q in [s for s in hs if length(s) >= w+10] + vs + [s for s in hs if length(s) < w+10]:
                if p[1] == q[1]:
                    lo, hi = sorted((p[0], q[0]))
                    c = (lo+hi)/2
                    for cx in [c] + [c+d*k*10 for k in range(1, 40) for d in (1, -1) if lo+w/2+4 <= c+d*k*10 <= hi-w/2-4]:
                        yield (cx, p[1]-8, 'middle')
                        yield (cx, p[1]+19, 'middle')
                else:
                    lo, hi = sorted((p[1], q[1]))
                    c = (lo+hi)/2
                    for cy in [c] + [c+d*k*10 for k in range(1, 40) for d in (1, -1) if lo+12 <= c+d*k*10 <= hi-12]:
                        yield (p[0]+8, cy+5, 'start')
                        yield (p[0]-8, cy+5, 'end')

        bottom = max(self._rect(n)[3] for n in names)
        for i, L in enumerate(self.links):
            pts, bold = routes[i], L['new']
            w = text_width(L['text'], 14)*(1.04 if bold else 1.0)
            for x, y, anchor in spots(pts, w):
                r = _tbox(x, y, L['text'], 14, bold, anchor)
                r = (r[0]-0.05*w, r[1], r[2]+0.05*w, r[3])        # 글자 폭은 어림이라 양옆에 5%씩 여유를 둔다
                if clear(r, i):
                    break
            else:
                raise ValueError('"%s" 이름을 놓을 빈자리가 없다. 이름을 줄이거나(자세한 말은 what= 으로 표에), 상자 사이를 넓힌다' % L['text'])
            texts.append(r)
            end, before = pts[-1], pts[-2]
            d = ((end[0] > before[0]) - (end[0] < before[0]), (end[1] > before[1]) - (end[1] < before[1]))
            draw = pts[:-1] + [(end[0]-d[0]*_TIP, end[1]-d[1]*_TIP)]
            body.append('<polyline points="%s" class="%s"%s/>' % (' '.join('%g,%g' % p for p in draw), 'arn' if L['new'] else 'ar',
                                                                  _at(id='L%d' % (i+1), **{'from': L['a'], 'to': L['b']})))
            body.append(T('%g' % x, '%g' % y, L['text'], 'newt' if L['new'] else '', anchor, _at(**{'for': 'L%d' % (i+1)})))
            bottom = max([bottom, r[3]] + [p[1] for p in pts])
        top = min([p[1] for pts in routes.values() for p in pts] + [t[1] for t in texts])
        if top < 15.5:                       # 위로 돌아가는 길이 그림 위쪽 끝에 붙으면, 상자를 모두 내리고 다시 그린다
            for B in self.b.values():
                B['y'] += 16 - top
            return self.render(label)
        return svg(W, bottom + 22, label, body)

    def table(self):
        return table(['길', '누가 → 누구에게', '무엇을'], [[ln['text'], '%s → %s' % (ln['a'], ln['b']), ln['what']] for ln in self.links])


# ------------------------------------------------------------------ 칸 그림
class CellFigure:
    """칸 그림: 흩어져 있던 것을 한곳에 모았다 / 하나씩 하던 것을 한 번에 한다.
    줄이나 상자로 바꾸지 않고, 물건의 생김새(칸이 늘어선 모습)를 그대로 그린다. 사용자가 "표현이 정말 좋다"고 한 모양이다.

        fig = CellFigure('사서', '책장')                       # 왼쪽 상자(일하는 쪽), 칸 묶음의 이름. 쓰는 칸은 hot=[(열, 행), ...] 로 바꿀 수 있다
        fig.scattered('전', ['흩어진 책 16권을 하나씩 찾아옴', '한 번에 약 12분'])
        fig.gathered('지금', '모음 선반 (입구 옆 한 줄)', ['한 줄을 통째로 가져옴', '한 번에 약 2분'], by='직원이 아침마다 옮겨 둠')
        html = fig.render('책장에 흩어진 책을 하나씩 찾던 방식과 모음 선반에서 한 번에 가져오는 방식 비교')

    scattered = 왼쪽 상자에서 쓰는 칸마다 가는 주황 선(하나씩 짚는다). gathered = 쓰는 칸이 초록 모음 줄로 내려오고, 굵은 초록 화살표 하나로 가져간다.
    칸 수는 실제와 다르게 줄여 그린 것이므로 그림 아래 설명(cap)에 그렇게 쓴다. 숫자(시간, 개수)는 잰 조건과 함께 쓴다.
    """
    COLS, ROWS, CW, CH, GX = 20, 4, 22, 20, 400
    HOT = [(1, 0), (5, 0), (12, 0), (17, 0), (3, 1), (9, 1), (15, 1), (19, 1), (0, 2), (7, 2), (11, 2), (16, 2), (4, 3), (10, 3), (14, 3), (18, 3)]

    def __init__(self, actor, store, hot=None):
        if text_width(actor, 14.6) > 130:
            raise ValueError('왼쪽 상자 이름이 길다: %s' % actor)
        self.actor, self.store, self.hot = actor, store, list(hot or self.HOT)
        for c, r in self.hot:
            if not (0 <= c < self.COLS and 0 <= r < self.ROWS):
                raise ValueError('칸 (열 %d, 행 %d)이 %d x %d 밖이다' % (c, r, self.COLS, self.ROWS))
        self.body, self.top = [], 0

    def _panel(self, title, notes, now):
        if len(notes) > 2 or any(text_width(s, 14.6) > self.GX-50 for s in notes):
            raise ValueError('아래 글은 두 줄까지, 한 줄은 한글 약 24글자까지: %r' % (notes,))
        if self.top:
            self.body.append('<line x1="20" y1="%d" x2="885" y2="%d" class="lane"/>' % (self.top, self.top))
        y0 = self.top + (58 if self.top else 50)
        gy, b = y0 + 10, self.body
        if title:
            b.append(T(20, y0-18, title, 'h', 'start'))
        self.k = getattr(self, 'k', 0) + 1
        b += [R(30, y0+25, 150, 70, 'box', 8, _at(node='%d:actor' % self.k)), T(105, y0+66, self.actor, 'b'), T(self.GX, gy-10, self.store, 'lab', 'start')]
        for r in range(self.ROWS):
            for c in range(self.COLS):
                kind = ('hot2' if now else 'hot') if (c, r) in self.hot else 'cell'
                b.append(R(self.GX+c*self.CW, gy+r*self.CH, self.CW, self.CH, kind, 0))
        for k, s in enumerate(notes):
            b.append(T(30, y0+125+k*22, s, 'okt' if now else 'waitt', 'start'))
        return y0, gy

    def scattered(self, title, notes):
        """하나씩 짚는 모습(보통 '전'). notes = 왼쪽 아래 주황 글 한두 줄: 무엇을 어떻게, 그리고 걸린 시간."""
        y0, gy = self._panel(title, notes, False)
        for c, r in self.hot:
            self.body.append('<line x1="182" y1="%d" x2="%d" y2="%d" class="thin"/>' % (y0+60, self.GX+c*self.CW+self.CW/2, gy+r*self.CH+self.CH/2))
        self.top = y0 + 182
        return self

    def gathered(self, title, bar, notes, by=''):
        """한곳에 모아 한 번에 가져가는 모습(보통 '지금'). bar = 모음 줄의 이름, by = 누가 언제 모아 두는지(모음 줄 아래 오른쪽)."""
        if text_width(bar, 13)*1.04 > self.COLS*self.CW-20:
            raise ValueError('모음 줄 이름이 길다: %s' % bar)
        y0, gy = self._panel(title, notes, True)
        sy, b = gy + self.ROWS*self.CH + 34, self.body
        for c, r in self.hot:
            x = self.GX + c*self.CW + self.CW/2
            b.append('<line x1="%d" y1="%d" x2="%d" y2="%d" class="thinok"/>' % (x, gy+r*self.CH+self.CH, x, sy))
        b += [R(self.GX, sy, self.COLS*self.CW, 24, 'ok', 3, _at(node='%d:bar' % self.k)), T(self.GX+self.COLS*self.CW/2, sy+17, bar, 'onok')]
        if by:
            b.append(T(self.GX+self.COLS*self.CW, sy+44, by, 'okt', 'end'))
        b.append('<path d="M %d %d C 300 %d, 280 %d, 186 %d" class="fat"%s/>' % (
            self.GX-2, sy+12, sy+12, y0+60, y0+60, _at(**{'from': '%d:bar' % self.k, 'to': '%d:actor' % self.k})))
        self.top = y0 + 200
        return self

    def render(self, label):
        return svg(W, self.top, label, self.body)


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
svg .ar{stroke:var(--fg);stroke-width:1.7;fill:none;stroke-linejoin:round;marker-end:url(#ah)}
svg .arn{stroke:var(--new);stroke-width:2.2;stroke-dasharray:6 4;fill:none;stroke-linejoin:round;marker-end:url(#ahn)}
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
        _quick_check(html)
    return html


def _quick_check(html):
    """그림을 만들자마자 화살표·글자 검사를 돌려 틀린 곳을 보여 준다(check_report.py 의 그림 검사와 같은 것)."""
    try:
        import check_report as cr
    except Exception:
        return
    found = []
    for n, src in enumerate(_re.findall(r'<div class="fig">(<svg\b.*?</svg>)</div>', html, flags=_re.S), 1):
        cr.check_svg(n, src, found)
    bad = sorted(set(r for r in found if r[0] == 'FAIL'))
    for lv, cid, where, msg in bad:
        try:
            print('  FAIL [%s] %s: %s' % (cid, where, msg))
        except UnicodeEncodeError:
            print(('  FAIL [%s] %s: %s' % (cid, where, msg)).encode('ascii', 'backslashreplace').decode())
    print('  그림 검사: FAIL %d' % len(bad))
