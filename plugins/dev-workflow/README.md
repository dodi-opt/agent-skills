# Dev Workflow Plugin (조사 → 계획 → 구현)

`/dev` 한 번으로 시작하는 언어/스택 독립 개발 파이프라인입니다.

```
/dev "결제 모듈에 부분환불 추가하고 싶어"
 │
 ├─ tasks/에 진행 중 작업 있으면 → "이어서 할까요?"
 │
 ├─ [질문 1] 조사가 필요한가요?
 │    ├─ 예  → feature-research 실행 → tasks/research.md → "이 추천안으로 계획할까요?"
 │    └─ 아니오 → [질문 2] 무엇을 / 어디를 보고 / 어떤 제약으로? (한 번에 질문)
 │
 ├─ codebase-planning 실행 → tasks/plan.md + tasks/todo.md → ★ 승인 요청
 │
 └─ 승인 시 → plan-driven-implementation 실행
      (태스크당 구현→검증→커밋, 체크포인트마다 보고)
```

포함 스킬 4개: `dev`(오케스트레이터) · `feature-research` · `codebase-planning` · `plan-driven-implementation`

## 다른 컴퓨터에 세팅하는 3가지 방법

### 방법 A — 가장 간단: 폴더 복사

설치 스크립트가 하는 일은 **`skills/` 안의 폴더 4개를 스킬 디렉토리로 복사**하는 것뿐입니다.
(시스템 설정을 건드리지 않으며, 다시 실행하면 덮어써서 업데이트됩니다.)

**Windows (PowerShell)**

```powershell
.\install.ps1                          # %USERPROFILE%\.claude\skills 에 설치
.\install.ps1 C:\path\to\project       # 특정 프로젝트의 .claude\skills 에 설치
```

실행이 차단되면(실행 정책 오류): `powershell -ExecutionPolicy Bypass -File .\install.ps1`

**macOS / Linux (또는 Windows의 Git Bash·WSL)**

```bash
./install.sh                 # ~/.claude/skills 에 설치
./install.sh /path/to/proj   # 특정 프로젝트의 .claude/skills 에 설치
```

**스크립트 없이 손으로 하기 (모든 OS 공통)**

`skills\` 안의 폴더 4개(`dev`, `feature-research`, `codebase-planning`, `plan-driven-implementation`)를
아래 위치로 그대로 복사하면 끝입니다. 결과는 스크립트와 동일합니다.

- Windows: `C:\Users\<사용자명>\.claude\skills\`
- macOS/Linux: `~/.claude/skills/`

복사 후 구조가 이렇게 되어야 합니다:

```
.claude/skills/dev/SKILL.md
.claude/skills/feature-research/SKILL.md
.claude/skills/codebase-planning/SKILL.md
.claude/skills/plan-driven-implementation/SKILL.md
```

설치 확인: Claude Code를 새로 열고 `/dev` 를 입력했을 때 자동완성에 뜨면 성공입니다.

### 방법 B — 추천: GitHub에 올려두고 어디서든 설치

이 폴더를 그대로 GitHub 저장소로 푸시해두면 (플러그인 구조가 이미 갖춰져 있음),
새 컴퓨터에서는 Claude Code 안에서 두 줄이면 됩니다:

```
/plugin marketplace add dodi-opt/agent-skills
/plugin install dev-workflow@agent-skills
```

이 방법의 장점: 스킬을 개선하면 저장소에 커밋 한 번으로 모든 컴퓨터에 업데이트를 배포할 수 있습니다.

### 방법 C — 팀/프로젝트 공유

프로젝트 저장소 안에 `.claude/skills/`로 커밋해두면 그 저장소를 클론하는 모든 사람(및 클라우드 세션)이 자동으로 사용하게 됩니다. 참고: 로컬 `~/.claude/skills`는 Cowork/클라우드 세션에서는 읽히지 않으므로, 원격 세션에서도 쓰려면 이 방법 C 또는 claude.ai 계정에 스킬 등록이 필요합니다.

## 사용법

- `/dev <하고 싶은 것>` — 라우팅부터 자동. 이미 명확한 요청이면 질문 없이 바로 해당 단계로 갑니다.
- 개별 단계 직접 호출도 가능: `/feature-research`, `/codebase-planning`, `/plan-driven-implementation`
- 세션이 끊겼으면 새 세션에서 `/dev` 또는 "todo.md 보고 이어서 진행해"

`tasks/*.md` 가 상태 저장소이므로 **git에 커밋**해두면 컴퓨터를 옮겨도 이어집니다 — 코드와 함께 계획·진행상황이 저장소를 따라다닙니다.

## 자동 발동 확률 높이기 (선택)

`~/.claude/CLAUDE.md`(전역) 또는 프로젝트 `CLAUDE.md`에 한 단락:

```markdown
## 개발 워크플로우
기능 개발/수정 요청이 오면 dev 스킬(조사→계획→구현 파이프라인)을 따른다.
계획 승인 전에는 소스코드를 수정하지 않는다. tasks/ 문서는 git에 커밋한다.
```

## 커스터마이징

- 라우팅 질문 문구/단계 변경 → `skills/dev/SKILL.md`
- 체크포인트 주기, 커밋 컨벤션 → `skills/plan-driven-implementation/SKILL.md`
- 실패 패턴이 발견되면 해당 스킬의 Rationalizations / Red flags 표에 추가해서 키워가세요
