"""그림 종류 모음: 그림 종류마다 하나씩, 전부 지어낸 예(온라인 주문, 도서관).

    python build_gallery.py                                  -> 같은 폴더에 example_gallery.html
    python ../scripts/check_report.py example_gallery.html   -> FAIL 0 이어야 한다

두 가지로 쓴다.
  1. 어떤 그림이 어떻게 생겼는지 보고 고를 때 (references/figure-patterns.md 와 같이 본다)
  2. figkit.py 나 check_report.py 를 고친 뒤, 전부 다시 그려서 깨진 곳이 없는지 볼 때
"""
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL/'scripts'))
from figkit import *   # noqa: E402,F403

OUT = Path(__file__).with_name('example_gallery.html')
ACTORS = ['손님 앱', '가게 서버', '주방 화면']


def fig_box():
    """큰 그림(BoxFigure): 상자 2~3개가 옆으로 나란하고, 이웃끼리만 주고받을 때."""
    fig = BoxFigure(ACTORS, subs={'손님 앱': ['메뉴 고르기', '알림 받기'], '주방 화면': ['주문 보기', '조리 끝 누르기']})
    fig.part('가게 서버', '주문 장부', '주문을 차례로 적어 둠')
    fig.link('손님 앱', '가게 서버', '주문 보냄', what='고른 메뉴와 수량')
    fig.link('가게 서버', '주방 화면', '주문 표시', what='새 주문 한 건')
    fig.link('주방 화면', '가게 서버', '조리 끝 알림', what='어느 주문이 다 됐는지')
    fig.link('가게 서버', '손님 앱', '알림 보냄', what='"음식이 나왔습니다"')
    return fig


def fig_diagram():
    """이어 그리기(Diagram): 상자 안의 부품끼리 잇거나, 위아래로 놓거나, 꺾어 가야 할 때. 좌표는 상자에만 적는다."""
    g = Diagram()
    g.row(ACTORS, y=30, h=250)
    g.col(['주문 받기', '주문 장부', '알림 보내기'], x=372, w=156, y=84, h=46, gap=18, parent='가게 서버')
    g.box('결제 회사', 355, 330, 190, 60, sub='카드 승인')
    g.link('손님 앱', '주문 받기', '주문 보냄', what='고른 메뉴와 수량')
    g.link('주문 받기', '주문 장부', '적어 둠', what='주문 한 건을 차례대로')
    g.link('주문 받기', '주방 화면', '주문 표시', what='새 주문 한 건')
    g.link('주방 화면', '알림 보내기', '조리 끝', what='어느 주문이 다 됐는지')
    g.link('알림 보내기', '손님 앱', '알림', what='"음식이 나왔습니다"')
    g.link('가게 서버', '결제 회사', '승인 요청', what='결제 금액')
    return g


def fig_lane():
    """줄 그림(LaneFigure): 하나가 어떤 순서로 오가는지, 어디서 기다리는지."""
    fig = LaneFigure(ACTORS)
    p = fig.panel()
    p.event('손님 앱', 175, '주문 누름')
    p.arrow(190, '손님 앱', '가게 서버', '① 주문 보냄', to_x=205)
    p.arrow(330, '가게 서버', '주방 화면', '③ 주문 표시')
    p.wait('주방 화면', 334, 566, '조리하는 동안 기다림')
    p.arrow(570, '주방 화면', '가게 서버', '④ 조리 끝')
    p.arrow(585, '가게 서버', '손님 앱', '⑤ 알림', to_x=600)
    p.event('손님 앱', 760, '손님이 알림을 봄')
    return fig.render('주문 하나가 손님 앱에서 주방까지 갔다가 알림으로 돌아오는 길')


def fig_cell():
    """칸 그림(CellFigure): 흩어져 있던 것을 한곳에 모았다 / 하나씩 하던 것을 한 번에 한다."""
    fig = CellFigure('사서', '책장')
    fig.scattered('전', ['흩어진 책 16권을 하나씩 찾아옴', '한 번에 약 12분'])
    fig.gathered('지금', '모음 선반 (입구 옆 한 줄)', ['한 줄을 통째로 가져옴', '한 번에 약 2분'], by='직원이 아침마다 옮겨 둠')
    return fig.render('책장에 흩어진 책을 하나씩 찾던 방식과 모음 선반에서 한 번에 가져오는 방식 비교')


def body():
    box, dia = fig_box(), fig_diagram()
    return tags('그림 종류 모음', '지어낸 예') + """
<h1>그림 종류 모음</h1>
<p class="sub">이 스킬로 그릴 수 있는 그림 네 가지입니다. 내용은 모두 지어낸 예입니다.</p>

<h2 id="s1"><small>1 · 큰 그림</small>누가 누구와 무엇을 주고받나</h2>
<p>상자 두세 개가 옆으로 나란히 있고, 이웃한 상자끼리만 주고받을 때 씁니다.</p>
""" + box.render('손님 앱, 가게 서버, 주방 화면이 주문과 알림을 네 가지 길로 주고받는다') + cap(
        '번호는 일이 일어나는 순서입니다.') + box.table() + """

<h2 id="s2"><small>2 · 이어 그리기</small>상자 안의 부품까지 잇기</h2>
<p>상자 안의 부품끼리 이어야 하거나, 상자를 위아래로도 놓아야 할 때 씁니다. 화살표는 어느 상자에서 어느 상자로 가는지만 적고, 붙는 자리와 꺾이는 길은 도구가 정합니다.</p>
""" + dia.render('주문은 가게 서버의 주문 받기를 거쳐 장부와 주방으로 가고, 알림은 알림 보내기에서 손님 앱으로 돌아온다') + cap(
        '번호는 일이 일어나는 순서입니다. 아래 표의 번호와 같습니다.') + dia.table() + """

<h2 id="s3"><small>3 · 줄 그림</small>하나를 처음부터 끝까지 따라가기</h2>
<p>왼쪽에서 오른쪽으로 시간이 흐릅니다. 어디서 기다리는지를 보여 줄 때 씁니다.</p>
""" + fig_lane() + cap('주황 막대는 기다리는 시간입니다. 막대 길이는 실제 시간과 비례하지 않습니다. 번호는 2번 그림의 번호와 같습니다(② 적어 둠, ⑥ 승인 요청은 줄였습니다).') + """

<h2 id="s4"><small>4 · 칸 그림</small>흩어진 것을 한곳에 모으기</h2>
<p>상자와 화살표로 바꾸지 않고, 물건이 놓인 모습을 그대로 그립니다.</p>
""" + fig_cell() + cap('칸 수는 실제와 다르게 줄여 그렸습니다. 시간은 지어낸 숫자입니다.') + """

<h2 id="s5"><small>5</small>한 장으로 정리</h2>
""" + table(['그림', '이럴 때', '도구'], [
        ['큰 그림', '상자 2~3개가 옆으로 나란하고 이웃끼리만 주고받는다', 'BoxFigure'],
        ['이어 그리기', '상자 안의 부품끼리 잇는다. 위아래로 놓는다. 꺾어 가야 한다', 'Diagram'],
        ['줄 그림', '하나가 어떤 순서로 오가는지, 어디서 기다리는지', 'LaneFigure'],
        ['칸 그림', '흩어진 것을 모았다. 하나씩 하던 것을 한 번에 한다', 'CellFigure']])


if __name__ == '__main__':
    page('그림 종류 모음', body(), OUT)
