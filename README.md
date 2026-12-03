# agent-skills

dodi-opt의 Claude Code 플러그인 마켓플레이스. 개발 워크플로우, 문서 작성, 개인 학습용 스킬/플러그인을 모아두는 저장소입니다.

## 설치

어떤 컴퓨터에서든 Claude Code에서 마켓플레이스를 추가한 뒤 원하는 플러그인을 설치합니다.

```
/plugin marketplace add dodi-opt/agent-skills
/plugin install dev-workflow@agent-skills
/plugin install picture-report@agent-skills
/plugin install personal-learning-partner@agent-skills
```

업데이트 받기 (저장소에 새 커밋이 올라온 뒤):

```
/plugin marketplace update agent-skills
```

관리: `/plugin` (대화형 관리자 — 활성화/비활성화/업데이트/제거), `/reload-plugins` (재시작 없이 반영)

## 플러그인 목록

| 플러그인 | 설명 | 문서 |
|---|---|---|
| `dev-workflow` | `/dev` 하나로 조사 → 계획 → 구현 파이프라인 실행. 언어/스택 독립, `tasks/*.md`로 세션·머신 간 이어하기 | [README](plugins/dev-workflow/README.md) |
| `picture-report` | 누가 누구와 무엇을 주고받는지(구조, 흐름, 전/후 비교)를 그림으로 설명하는 보고서(HTML 한 파일). 화살표는 이름으로 잇고, 체크리스트와 자동 검사로 품질을 맞춤 | [README](plugins/picture-report/README.md) |
| `personal-learning-partner` | 한국어 맞춤 튜터링, 인터랙티브 HTML 교재, 인출 연습과 학습 기록 | [README](plugins/personal-learning-partner/README.md) |

## 저장소 구조

```
agent-skills/
├── .claude-plugin/
│   └── marketplace.json          ← 카탈로그: 플러그인 목록과 위치
└── plugins/
    ├── dev-workflow/             ← 플러그인 하나 = 폴더 하나
    │   ├── .claude-plugin/plugin.json
    │   └── skills/<스킬이름>/SKILL.md
    ├── picture-report/
    └── personal-learning-partner/
```

공개 저장소입니다. 업무 자료(회사 화면, 설비 주소, 운전 기록)는 올리지 않습니다. 그런 예시는 `.gitignore`로 빼고 각 PC에만 둡니다.

## 새 플러그인 추가하는 법

1. `plugins/<새이름>/` 폴더 생성, 안에 `.claude-plugin/plugin.json` + `skills/<스킬>/SKILL.md`
2. 루트 `.claude-plugin/marketplace.json`의 `plugins` 배열에 항목 추가:
   ```json
   { "name": "<새이름>", "source": "./plugins/<새이름>", "description": "...", "version": "1.0.0" }
   ```
3. commit & push → 각 컴퓨터에서 `/plugin marketplace update agent-skills` 후 `/plugin install <새이름>@agent-skills`

## 기존 플러그인 수정하는 법

1. SKILL.md 수정
2. 해당 플러그인의 `plugin.json`과 marketplace.json 항목의 `version` 올리기 (예: 1.0.0 → 1.0.1)
3. commit & push → 각 컴퓨터에서 `/plugin marketplace update agent-skills`
