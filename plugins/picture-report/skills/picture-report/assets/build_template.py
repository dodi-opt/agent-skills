"""시작 틀: 이 파일을 작업 폴더에 build_<보고서이름>.py 로 복사해서 고친다.

    python build_<이름>.py            -> 같은 폴더에 <이름>.html 을 만든다
    python <스킬>/scripts/check_report.py <이름>.html --terms terms.txt

아래 내용은 예시다(실제로 승인받은 보고서의 두 절). 구조와 그리는 법만 따라 하고 내용은 전부 바꾼다.
규칙: 그림 함수 하나 = 그림 하나 = 한 문장. 같은 부분은 전·지금에 똑같이 그리고, 달라진 곳만 if 로 나눈다.
"""
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent          # 복사한 뒤에는 스킬 폴더 경로로 바꾼다
sys.path.insert(0, str(SKILL/'scripts'))
from figkit import *   # noqa: E402,F403

OUT = Path(__file__).with_name('example_report.html')


# ---------------------------------------------------------------- 그림: 전·지금 줄 그림 (돌아오는 길을 줄인 경우)
def fig_direct():
    """한 문장: 전에는 PLC의 "움직여라"가 다음 정기 읽기 때에야 Isaac에 갔고, 지금은 내자마자 바로 간다."""
    fig = LaneFigure(['Isaac', 'Distributor', 'PLC'])
    for title, now in (('전 (직송 없음)', False), ('지금 (직송 있음)', True)):
        p = fig.panel(title)
        # 전과 지금이 같은 부분: 똑같은 좌표로 그린다
        p.event('Isaac', 175, 'CAM 신호 생김', label_x=150, anchor='start')
        p.wait('Isaac', 183, 285, '앞 답장 기다림', label_x=258, anchor='start')
        p.arrow(287, 'Isaac', 'Distributor', 'CAM 신호 보냄', to_x=300)
        p.arrow(385, 'Distributor', 'PLC', 'CAM 신호 쓰기')
        p.event('PLC', 505, '"움직여라" 냄')
        p.mark('Isaac', 820, '움직여야 하는 각도')
        # 달라진 부분만
        if not now:
            p.wait('Distributor', 509, 698, '다음 정기 읽기까지 기다림')
            p.arrow(700, 'PLC', 'Distributor', '정기 읽기(701개)')
            p.arrow(706, 'Distributor', 'Isaac', '정기 답장', to_x=771, label_at=(728, p.y['Isaac']+48, 'end'))
            p.wait('Isaac', 776, 812)
            p.note('Isaac', 790, 42, '빠듯하게 도착', 'waitt')
        else:
            p.arrow(600, 'PLC', 'Distributor', '바로 읽음')
            p.arrow(604, 'Distributor', 'Isaac', '직송: 읽자마자 Isaac에', to_x=642, new=True, label_at=(632, p.y['Isaac']+55, 'start'))
            p.wait('Isaac', 645, 685)
            p.gain('Isaac', 687, 820, '늘어난 여유', side='below')
    return fig.render('CAM 신호를 쓴 뒤 PLC의 기동이 Isaac에 돌아오는 길, 전과 지금 비교')


# ---------------------------------------------------------------- 그림: 전·지금 줄 그림 (한 차례 일찍 하게 한 경우)
def fig_round():
    """한 문장: 전에는 "A 받았다"를 보고도 B를 다음 차례에 썼고, 지금은 같은 차례에 쓴다."""
    fig = LaneFigure(['Distributor', 'PLC'], head=95)
    for title, now in (('전', False), ('지금', True)):
        p = fig.panel(title)
        p.divider(490, '차례 1', '차례 2')
        p.arrow(250, 'PLC', 'Distributor', 'PLC 읽기')
        p.note('Distributor', 258, 48, '"A 받았다" 보임')
        if not now:
            p.wait('Distributor', 254, 618, 'B를 다음 차례까지 못 씀', label_x=372)
            p.arrow(550, 'PLC', 'Distributor', 'PLC 읽기')
            p.arrow(622, 'Distributor', 'PLC', 'B 쓰기', cls='b')
        else:
            p.arrow(372, 'Distributor', 'PLC', 'B 쓰기', cls='b')
            p.gain('Distributor', 376, 618, '한 차례 일찍', label_x=432)
    return fig.render('앞 신호를 PLC가 받은 뒤 다음 신호를 쓰는 때, 전과 지금 비교')


# ---------------------------------------------------------------- 글
BODY = tags('예시', '2026-11-28 기준') + """
<h1>급한 소식을 더 빨리 전하게 고친 두 가지</h1>
<p class="sub">PLC가 낸 "움직여라"가 Isaac에 늦지 않게 도착하도록, 값이 오가는 길 두 곳을 줄였습니다.</p>

<h2 id="s1"><small>1 · 고친 것 1</small>확인되면 같은 차례에 바로 쓰기</h2>
<p>CAM 신호는 정해진 순서대로만 PLC에 쓸 수 있습니다. PLC 프로그램이 그렇게 만들어져 있기 때문입니다. 그래서 앞 신호(A)를 PLC가 "받았다"고 표시한 것을 확인한 뒤에 다음 신호(B)를 씁니다.</p>
{ROUND}
""" + cap('Distributor는 "PLC 읽기 → 쓸 신호 정하기 → 쓰기"를 한 차례로 되풀이합니다. A는 앞 신호, B는 그다음 신호입니다. 막대 길이는 실제 시간과 비례하지 않습니다.') + cards(
    card('전', '차례 1: PLC 읽기 → "A 받았다"가 보임 → 그런데 B는 아직 못 씀<br>차례 2: PLC 읽기 → 이제야 <b>B 씀</b>', 'w'),
    card('지금', '차례 1: PLC 읽기 → "A 받았다"가 보임 → 바로 <b>B 씀</b>', 'g')) + cards(
    big_card('가이드3 내림의 여유', '9.0° → 14.8°', '속도 5.5, 중앙값'),
    big_card('늦은 기동', '4번 → 1번', '약 390번 중')) + """

<h2 id="s2"><small>2 · 고친 것 2</small>급한 소식은 직송</h2>
<p>Isaac이 CAM 신호를 보내면 Distributor가 PLC에 씁니다. PLC는 그 신호를 받고 푸셔·가이드에게 "움직여라"(기동)를 냅니다. 이 기동이 Isaac에 돌아와야 Isaac의 푸셔·가이드가 움직입니다.</p>
{DIRECT}
""" + cap('CAM 신호 하나만 그렸습니다. PLC에 쓰는 데까지는 전과 지금이 같습니다. 막대 길이는 실제 시간과 비례하지 않습니다.') + easy(
    '전에는 급한 소식도 하루 한 번 오는 정기 우편에 넣어 보냈습니다. 지금은 급한 소식만 퀵으로 먼저 보냅니다.') + cards(
    big_card('소식이 먼저 도착한 시간', '약 0.3초', '중앙값'),
    big_card('가이드3 내림의 여유', '15.2° → 20.0°', '속도 5.5, 중앙값')) + """

<h2 id="s3"><small>3</small>한 장으로 정리</h2>
""" + table(['고친 것', '무엇을 줄였나', '잰 효과'], [
    ['1. 확인되면 같은 차례에 쓰기', '확인된 뒤에도 다음 신호를 한 차례 늦게 쓰던 것', '가이드3 내림 여유 9.0 → 14.8°(속도 5.5)'],
    ['2. 급한 소식은 직송', '다음 정기 읽기를 기다리던 시간', '약 0.3초 먼저 도착']]) + """
<ul class="sub">
 <li><b>여유</b>: PLC의 "움직여라"가, 축이 움직여야 할 때보다 로터리 각도로 몇 도 먼저 도착했는지. 클수록 안전합니다.</li>
 <li><b>속도</b>: Isaac이 실제 1초 동안 계산하는 걸음(스텝) 수.</li>
</ul>
"""


if __name__ == '__main__':
    page('고친 두 가지', BODY.replace('{ROUND}', fig_round()).replace('{DIRECT}', fig_direct()), OUT)
