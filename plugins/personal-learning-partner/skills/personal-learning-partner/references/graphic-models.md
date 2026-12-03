# 그래픽 모델과 확장

먼저 학습자가 그림만 보고 답할 질문과 정답 관계를 적는다. 연결, 방향, 상태나 변화량이 그림 자체에 나타나도록 모델을 고른다. 기존의 시각 블록이나 주제별 실험도 사용할 수 있다. 재사용할 모델이 맞지 않으면 아래 절차로 새 표현을 추가한다.

## 선언형 그래픽

`type`은 `visual`, `kind`는 `graphic`이다. 공통 필드는 `id, title, intro, model`이다. 교재의 출처 구분과 참조도 함께 지정한다. ID는 소문자로 시작하는 영문 소문자·숫자·하이픈으로 64자까지다. 모든 좌표·크기는 정수다. 실제 예시는 프로젝트의 `learning-materials/v21-graphics.json`에 있다.

|model|데이터|무엇이 보이는가|
|---|---|---|
|`network`|아래의 `diagram`, `paths` 배열, 선택 `legend`. 범례가 없으면 그림에 실제 있는 선만 설명한다. 각 경로에 `label, edges, detail`. 정적 그림은 빈 배열을 쓴다.|모든 연결을 한 번에 그리고, 필요하면 선택한 간선들과 양 끝 노드를 강조한다. 여러 실패 출처를 강조할 때는 관련 간선 묶음을 지정할 수 있다.|
|`atlas`|2~12개 `panels`. 각각 `title, subtitle, detail, diagram`.|공유하는 도형과 방향을 사용하는 소형 다중 그림. 그래픽이 서로 다른 연산을 표현하는지 갈라짐과 합류 지점에서 대조한다.|
|`lifeline`|2~6명 `actors`에 `id,label`. 2~24개 `events`에 `title, label, from, to, detail`. `from=to`는 자기 동작이다. 선택 `handoff:{from,to,label}`는 사건 직전의 별도 인계로, 받는 사람이 해당 사건을 시작해야 한다. 선택 `status`는 `failure` 또는 `pass`다.|생명선과 누적 메시지, 실제 방향, 자기 검사의 되돌이, 현재/과거/예정, 실패 또는 통과 표식을 구별한다. 슬라이더와 이전·다음으로 탐색한다.|
|`tree`|`start, nodes`. 각 노드는 `id,label`과 2~8개의 `choices:[{label,to},…]` 또는 말단의 `detail`을 가진다.|모든 조건과 결론을 펼친다. 클릭, Enter 또는 Space로 선택한 노드에 이르는 뿌리 경로를 강조한다. 루트 외 각 노드는 부모 하나를 가지며 루트에서 도달 가능해야 한다.|
|`safeguards`|`sourceNote`, 2~6개 `risks:[{label,detail,gate},…]`, 2~16개 `controls:[{label,cells,scope,limit},…]`. 각 위험의 `gate`는 인과 순서의 짧은 레이블 세 개다. 각 장치에 위험 개수만큼 `guide, prevent, detect, enforce, judge, none` 중 하나를 둔다.|위험 열을 바꾸면 사례 설명과 하단 인과 경로가 함께 바뀐다. 모든 위험의 사례와 경로를 인쇄한다. 이전 원고의 최상위 `gate`는 선택과 별개의 고정 예시로 표시한다.|

### 네트워크 좌표

`diagram`의 `width, height`는 SVG 좌표계의 가로·세로다. 2~80개 `nodes`에는 `id,label,x,y,w,role`과 선택 `note`를 둔다. `x,y`는 중심, `w`는 너비다. 노드 높이는 한 줄이면 32, 두 줄이면 48이다. 도형 역할은 `input, work, check, output` 중 하나다.

1~160개 `edges`에는 `id,from,to,ports,via,style`과 선택 `caption:{text,x,y}`를 둔다. 예를 들어 `ports:"sn"`은 출발 도형의 아래쪽에서 도착 도형의 위쪽으로 향한다. 포트 문자 `n,e,s,w`는 각각 위·오른쪽·아래·왼쪽이다. `via`는 순서대로 거치는 `[x,y]` 쌍의 배열이며 직선이면 비운다. `flow, feedback, shortcut`은 각각 일반 전달, 피드백, 단축 경로다. 읽는 순서, 화살촉의 끝점, 선과 글자의 겹침을 실제 렌더링에서 확인한다.

```json
{
  "type":"visual","id":"filter","kind":"graphic","model":"network",
  "title":"입력에서 어떤 결과가 나오는가?",
  "intro":"화살표 위의 동사를 따라 검사 결과의 행선지를 찾는다.",
  "diagram":{
    "width":250,"height":150,
    "nodes":[
      {"id":"test","label":"테스트 실행","x":125,"y":26,"w":120,"role":"check"},
      {"id":"report","label":"실행 기록","x":125,"y":124,"w":120,"role":"output"}
    ],
    "edges":[{"id":"save","from":"test","to":"report","ports":"sn","via":[],"style":"flow",
      "caption":{"text":"저장","x":125,"y":80}}]
  },
  "paths":[]
}
```

## 맞춤 모델 추가

1. 필요한 입력·출력·시간·단위를 작은 계약으로 적는다. 예를 들어 알고리즘이면 유효한 입력 범위와 상태 전이, 물리 시뮬레이션이면 가정·단위·경계값, 수식이면 어느 기호의 변화가 곡선의 어느 부분을 움직이는지 정한다.
2. 스킬의 `scripts/graphics_schema.py`에 검사 함수를 추가해 `validate_graphic`의 모델 사전에 연결한다. ID와 참조, 배열·수치 범위, 가능한 상태·연산을 검사한다. 모르는 모델은 빌드 단계에서 오류로 처리한다.
3. `assets/graphics.js`의 고정된 `renderers` 사전에 신뢰하는 로컬 함수를 등록한다. `canvas, label, chooser`와 DOM/SVG 생성 도우미를 재사용할 수 있다. 수식 계산이나 알고리즘은 허용한 로컬 함수로 구현한다. 원자료의 마크업·스크립트·CSS·이벤트 속성·임의 URL·문자열 수식 실행은 입력 계약에 넣지 않는다.
4. `assets/graphics.css`에 모델별 규칙을 국소적으로 추가한다. 조건을 고르기 전에도 읽을 관계, 색 외의 표시, 키보드 조작, 요약 설명, 인쇄 상태를 제공한다. 제작자가 모바일·데스크톱 픽셀을 확인하고 전체 교재를 독립 검토에 넘긴다. 검토 라운드는 교재 전체에 대해 최초 포함 3회 이내다.
