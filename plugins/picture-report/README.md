# Picture Report Plugin (그림 설명 보고서)

**누가 누구와 무엇을 어떤 순서로 주고받는지**를 그림과 짧은 글로 설명하는 보고서(HTML 한 파일)를 만듭니다. "지금 구조가 이렇다"와 "전에는 이랬고 지금은 이렇다"를 그립니다. 이 일을 처음 듣는 사람이 그림 한 장을 보고 무슨 말인지 알 수 있게 하는 것이 목표입니다.

포함 스킬 1개: `picture-report`

## 언제 쓰나

| 종류 | 이렇게 요청 | 나오는 것 |
|---|---|---|
| **구조 설명** | "지금 구조를 그려줘", "어떻게 돌아가는지 설명해줘" | 큰 그림(누가 누구와 무엇을) → 하나를 처음부터 끝까지 따라가 보기 → 한 장으로 정리 |
| **전·후 비교** | "뭘 고쳤는지 전·후로 그려줘", 개선 보고 | 큰 그림 → 고친 것마다 전·지금 그림 → 한 장으로 정리 |
| **둘 다** | "구조부터 설명하고 고친 것도" | 위 둘을 이어서 |

전·후를 말하지 않으면 구조 설명으로 만듭니다.

맞지 않는 것: 발표 슬라이드(PPT), 숫자만 모아 보는 대시보드, 데이터 그래프, 그리고 "안에서 계산이 어떻게 일어나는지"처럼 주고받는 이야기가 아닌 내용. 그런 내용을 주면 스킬이 맞는 부분만 그리고 나머지는 맞지 않는다고 알려 줍니다.

## 그릴 수 있는 그림

| 그림 | 이럴 때 |
|---|---|
| 큰 그림 | 상자 2~3개가 옆으로 나란하고 이웃끼리만 주고받는다 |
| 이어 그리기 | 상자 안의 부품끼리 잇는다. 위아래로 놓는다. 꺾어 가야 한다 |
| 줄 그림 | 하나가 어떤 순서로 오가는지, 어디서 기다리는지. 전·지금 비교 |
| 칸 그림 | 흩어진 것을 한곳에 모았다. 하나씩 하던 것을 한 번에 한다 |

네 가지를 한 장에서 보려면 아래 "직접 돌려 보기"의 모음 예시를 만듭니다.

## 어떻게 요청하나

```
/picture-report ○○ 설명 자료 만들어줘
```

또는 그냥 "picture-report로 ○○ 설명 자료 만들어줘", "그림으로 설명해줘", "전·후로 직관적으로 그려줘".

같이 알려 주면 결과가 좋아지는 것:

| 알려 줄 것 | 예 |
|---|---|
| 무엇을 설명하나 | "주문이 접수돼서 배송되기까지의 과정" |
| 누가 읽나 | "이 일을 처음 듣는 팀장님" |
| 꼭 넣을 것 / 뺄 것 | "설정 값 이야기는 빼고", "전·지금 비교는 꼭" |

예시:

```
picture-report로 Cell 투입부터 배출까지 흐름 설명 자료 만들어줘.
PLC를 모르는 사람이 읽을 거야. 설정 값 이야기는 빼.
```

## 고칠 때

평소처럼 말하면 됩니다. "이게 무슨 말이야?", "여기 겹쳐", "글이 많아" 같은 말이 그대로 수정 요청입니다.

그때 나온 피드백은 `skills/picture-report/references/feedback-rules.md` 맨 아래 표에 한 줄씩 쌓입니다. 이 표가 다음 보고서의 품질을 만듭니다. **피드백이 쌓이면 커밋하고 버전을 올립니다**(아래 "수정한 뒤").

## 어떻게 동작하나

1. **계획**: 그림마다 "전에는 ○○, 지금은 △△" 한 문장을 먼저 쓰고, 쓰면 안 되는 내부 말 목록(`terms.txt`)을 만듭니다.
2. **만들기**: `scripts/figkit.py`로 그림을 그립니다. 줄, 화살표, 색이 정해져 있어서 매번 같은 모양이 나옵니다. **화살표는 좌표가 아니라 상자 이름으로 잇습니다.** 붙는 자리, 꺾이는 길, 이름 자리는 도구가 계산하고, 못 그리면 틀린 그림을 내지 않고 오류를 냅니다.
3. **검사**: `scripts/check_report.py`가 글자 겹침, 이름 없는 화살표, **상자에서 떨어진 화살표, 상자를 지나가는 화살표, 서로 겹치거나 가로지르는 화살표**, 금지어를 찾고 그림마다 화면 캡처를 만듭니다. 그 캡처를 한 장씩 열어 봅니다.
4. **넘기기**: 채운 체크리스트(`references/checklist.md`)의 결과와 확인하지 못한 것을 함께 알립니다.

규칙은 지시문이 아니라 체크리스트 항목으로 되어 있습니다. 항목마다 근거(캡처 파일, 검사 출력)를 적어야 통과입니다.

## 폴더

```
plugins/picture-report/
  .claude-plugin/plugin.json
  install.ps1, install.sh          폴더 복사로 설치할 때
  skills/picture-report/
    SKILL.md                       만드는 순서
    references/
      checklist.md                 검수 체크리스트 (작업마다 복사해서 채움)
      feedback-rules.md            받은 피드백 → 규칙 (계속 더함)
      figure-patterns.md           어떤 이야기에 어떤 그림을 쓰나
      example/   (저장소에 없음)   승인받은 완성본과 그 스크립트
      shots/     (저장소에 없음)   고치기 전·후 캡처
    scripts/
      figkit.py                    그리기 도구 (큰 그림, 이어 그리기, 줄 그림, 칸 그림)
      check_report.py              기계 검사 + 캡처
    assets/
      build_gallery.py             그림 네 가지 모음 (지어낸 예). 도구를 고친 뒤 다시 돌려 보는 시험도 겸함
      build_template_structure.py  시작 틀: 구조 설명 (지어낸 예: 온라인 주문)
      build_template.py            시작 틀: 전·후 비교
```

`example/`과 `shots/`는 업무 자료라서 이 공개 저장소에 올리지 않습니다(`.gitignore`). 처음 만든 PC에만 있습니다. 없어도 스킬은 동작하고, 그리는 법은 `assets/build_template.py`와 `references/figure-patterns.md`에 있습니다.

## 설치

Claude Code 안에서:

```
/plugin marketplace add dodi-opt/agent-skills
/plugin install picture-report@agent-skills
```

또는 폴더 복사(시스템 설정을 건드리지 않음, 다시 실행하면 덮어써서 업데이트):

```powershell
.\install.ps1                          # %USERPROFILE%\.claude\skills 에 설치
.\install.ps1 C:\path\to\project       # 그 프로젝트의 .claude\skills 에 설치
```

```bash
./install.sh                           # ~/.claude/skills 에 설치
```

## 직접 돌려 보기

필요한 것: Python 3(추가 설치 없음), Chrome 또는 Edge(캡처용).

```
python skills/picture-report/assets/build_template_structure.py
python skills/picture-report/scripts/check_report.py skills/picture-report/assets/example_structure.html
```

두 번째 명령이 `FAIL 0`으로 끝나고 `example_structure_check/` 폴더에 캡처가 생기면 정상입니다. 전·후 비교 예는 `build_template.py`와 `example_report.html`로, 그림 네 가지 모음은 `build_gallery.py`와 `example_gallery.html`로 같은 방법으로 봅니다.

`figkit.py`나 `check_report.py`를 고쳤으면 세 예시를 모두 다시 만들어 `FAIL 0`인지 봅니다.

## 수정한 뒤

1. `.claude-plugin/plugin.json`과 저장소 맨 위 `.claude-plugin/marketplace.json`의 `version`을 함께 올립니다(1.0.0 → 1.0.1).
2. commit & push → 각 컴퓨터에서 `/plugin marketplace update agent-skills`.

## 바뀐 것

- **1.2.0** 화살표를 상자 이름으로 잇는 "이어 그리기"(`Diagram`)와 "칸 그림"(`CellFigure`)을 더했습니다. 검사 도구가 끊어진 화살표, 상자를 지나가는 화살표, 겹치거나 가로지르는 화살표를 잡습니다. 글자 폭 어림값을 실제 글꼴(맑은 고딕)에 맞췄습니다. 화살표를 이름으로 잇고 그린 뒤에 다시 검사하는 방식은 공개 도구 [archify](https://github.com/tt-a1i/archify)를 참고했습니다(코드를 가져오지는 않았습니다).
- **1.1.0** 전·후 비교 없이 지금 구조만 설명하는 보고서를 더했습니다.
- **1.0.0** 처음 만듦.
