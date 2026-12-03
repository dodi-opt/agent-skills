# Personal Learning Partner

자료나 주제를 한국어로 함께 공부하는 개인 학습 스킬입니다. 대화에서는 한 번에 한 가지 판단을 연습합니다. 교재를 요청하면 출처, 조작 가능한 그림, 단계별 힌트, 퀴즈를 하나의 오프라인 HTML에 담습니다.

## 설치

Claude Code에서는 마켓플레이스에서 설치합니다.

```text
/plugin marketplace add dodi-opt/agent-skills
/plugin install personal-learning-partner@agent-skills
```

Codex에서는 [스킬 폴더](skills/personal-learning-partner) 전체를 사용자 홈의 `.agents/skills/personal-learning-partner`에 복사한 뒤 새 대화에서 호출합니다.

```text
$personal-learning-partner 이 두 자료가 같은 문제에 서로 다른 방법을 제안하는 이유를 공부하고 싶어. 차이를 직접 탐구할 HTML 교재와 새 사례 문제를 만들어 줘.
```

교재의 ‘기록 JSON’을 다음 대화에 첨부하면 이전 풀이와 힌트 사용 이력을 바탕으로 복습할 수 있습니다.

## 예제 교재 만들기

아래 명령은 이 플러그인 폴더에서 실행합니다. 생성기는 Python 표준 라이브러리를 사용하며, 결과 파일은 브라우저에서 바로 열 수 있습니다.

```sh
python skills/personal-learning-partner/scripts/build_lesson.py skills/personal-learning-partner/assets/paper-reading.json paper-reading.html
```
