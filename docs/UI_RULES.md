# UI 규칙 — 심사 로봇 대응 + 공통 컴포넌트 사용법

심사는 **자동 브라우저 로봇**이 한다. 아래 규칙을 어긴 기능은 점수에 들어가지 않는다.
이 문서는 `DESIGN.md`보다 우선한다. 참고 디자인에 드롭다운, 커스텀 div 버튼, 호버 메뉴가 있어도 이 규칙대로 바꾼다.

- 공통 컴포넌트: `frontend/src/shared/ui/` (`import {Button, …} from '../../shared/ui'`)
- 디자인 토큰: `frontend/src/shared/ui/tokens.css` — hex·px 값을 직접 쓰지 말고 `var(--…)`를 쓴다.
- 사용 예시: 개발 모드에서 `pnpm dev` 실행 후 `/ui-kit` (production 빌드에서는 404)
- 관리: 팀원 3. 규칙 변경이나 새 공통 컴포넌트가 필요하면 PR로 제안한다.

## 1. 심사 로봇 규칙 10가지

| # | 규칙 | 지키는 방법 |
|---|---|---|
| 1 | 클릭할 수 있는 요소는 전부 `<button>` 또는 `<a href>` | `Button`, `ChoiceButtonGroup` 사용. `div`/`span`/`li`에 `onClick`만 붙이지 않는다. |
| 2 | 모든 `input`·`textarea`에 의미 있는 `placeholder` | `TextInput`은 `placeholder`가 필수 prop이다. 로봇은 `label`·`aria-label`을 읽지 못한다. |
| 3 | 기본 `<select>` 금지 | 선택지는 `ChoiceButtonGroup`(버튼 그룹)으로 만든다. |
| 4 | 새 탭·팝업, 파일 업로드, `contenteditable`, 캔버스 기반 인터랙션 금지 | `target="_blank"`, `window.open`, `<input type="file">`, `<canvas>` 클릭 처리 금지. |
| 5 | 핵심 버튼은 DOM 앞쪽에 | 로봇은 숨겨진 요소를 포함해 **인터랙티브 요소 앞쪽 60개만** 본다. 장식용·보조 버튼은 뒤로 보낸다. 경로 화면(`PathGraph`)의 그래프 노드는 버튼으로 렌더링하지 않는다. 예외: 첫 화면의 `KnowledgeMap`은 노드를 실제 `<button>`으로 렌더링해 선택할 수 있다(노드 12개 이하 그래프 전제). |
| 6 | 로봇은 아래로만 스크롤 | 버튼을 누른 결과는 **그 버튼보다 아래쪽**에 나타나야 한다. 결과를 페이지 위쪽에 띄우지 않는다. |
| 7 | 첫 화면 상단에 `예시로 체험하기` 버튼 | 문구를 정확히 `예시로 체험하기`로 쓴다. 로그인 없음. |
| 8 | '가상', 'dummy', 'test' 같은 표현 금지 | 예시 데이터는 **'예시 학습자'**로 표기한다. |
| 9 | 모바일 폭(375px)에서 레이아웃이 깨지지 않을 것 | 가로 스크롤 없이 보여야 한다(`document.documentElement.scrollWidth === 375`). 넓은 요소는 자기 영역 안에서만 스크롤한다. |
| 10 | 로딩 중 버튼 비활성화 + 상태 문구, 오류는 사람이 읽을 수 있는 문장 | `Button loading`, `LoadingState`, `ErrorMessage` 사용. `String(error)`를 그대로 화면에 찍지 않는다. |

### 인터랙티브 요소로 세는 것 (규칙 5)
`<a href>`, `<button>`, `<input>`, `<textarea>`, `<select>`, `tabindex`가 있는 요소. **숨겨진 요소(접힌 영역, `display:none`)도 센다.**
→ 접었다 펴는 UI는 펼쳤을 때만 버튼을 렌더링한다(`{open && <Button…/>}`).

## 2. 공통 컴포넌트

| 컴포넌트 | 용도 | 핵심 props |
|---|---|---|
| `Button` | 모든 클릭 동작 | `variant: 'primary' \| 'secondary' \| 'danger'`, `loading`, `loadingText`, `block` |
| `TextInput` | 한 줄 입력 | `placeholder` **필수**, `invalid` |
| `StatusBadge` | 지식 상태 표시 (색 + 텍스트 라벨) | `status: 'unknown' \| 'needs_learning' \| 'mastered'`, `label?` |
| `Card` | 묶음 영역 | `title`, `titleAs`, `tone: 'default' \| 'muted' \| 'highlight'` |
| `ChoiceButtonGroup` | `<select>`·라디오 대체 | `legend`, `options`, `value`, `onChange`, `direction` |
| `LoadingState` | 로딩 문구 (`role=status`) | `message` |
| `ErrorMessage` | 오류 문장 (`role=alert`) | `error`(예외 객체 또는 문장), `title` |

### 상태 3색
색만으로 구분하지 않는다. `StatusBadge`는 항상 텍스트 라벨을 함께 보여준다.

| enum | 라벨 | 의미 |
|---|---|---|
| `unknown` | 학습 대기 | 습득이 확인되지 않음 (경로에 포함) |
| `needs_learning` | 보완 필요 | 진단·평가에서 부족이 확인됨 |
| `mastered` | 이해 완료 | 습득으로 판정됨 (경로에서 건너뜀) |

### 예시

```tsx
import {Button, ChoiceButtonGroup, ErrorMessage, LoadingState, TextInput} from '../../shared/ui';

<TextInput placeholder="배우고 싶은 개념을 입력하세요 (예: 역전파)" value={goal} onChange={e => setGoal(e.target.value)} />
<Button loading={busy} loadingText="그래프를 만드는 중…" onClick={submit}>경로 만들기</Button>

<ChoiceButtonGroup
  legend={question.prompt}
  options={question.options.map(o => ({value: o, label: o}))}
  value={answer}
  onChange={setAnswer}
  direction="vertical"
/>

{busy && <LoadingState message="채점하고 있습니다…" />}
<ErrorMessage error={error} />   {/* 결과·오류는 버튼 아래에 */}
```

`ErrorMessage`는 `shared/api.ts`가 던지는 `API 409: {...}` 같은 예외를 받아 "다른 곳에서 내용이 바뀌었습니다. 새로고침 후 다시 시도해 주세요." 같은 문장으로 바꾼다. 서버 `error.message`가 한국어면 그대로 보여준다.

## 3. 스타일 규칙 (DESIGN.md 요약)

- 본문 16px, 줄간격 1.5 이상. 긴 설명문 폭은 `var(--content-max-width)`(720px) 이하.
- 주 버튼은 검정 알약(`primary`) 하나만 눈에 띄게 둔다. 보조 동작은 `secondary`.
- 민트색(`--color-accent`)은 포커스 링과 강조 테두리 전용이다. 글자색으로 쓰지 않는다.
- 카드 모서리 12px(`--radius-lg`), 입력창 8px(`--radius-md`), 버튼·배지는 알약 모양(`--radius-full`).
- 모바일(≤480px)에서 버튼·입력창 높이는 44px 이상이다(공통 컴포넌트에 이미 적용됨).
- 호버에서만 보이는 메뉴·툴팁 금지. 모든 정보는 클릭으로 열 수 있어야 한다.
- 전역 요소 선택자(`button {…}`, `section {…}`, `input {…}`)는 공통 컴포넌트 스타일을 깨므로 새로 추가하지 않는다. 필요하면 클래스 선택자를 쓴다.

## 4. 제출 전 점검 목록

- [ ] `div`/`span`/`li`에 `onClick`만 붙인 곳이 없다
- [ ] 모든 `input`·`textarea`에 의미 있는 `placeholder`가 있다
- [ ] `<select>`, `target="_blank"`, `window.open`, 파일 업로드, `contenteditable`, 캔버스 클릭이 없다
- [ ] 핵심 흐름의 버튼이 인터랙티브 요소 앞쪽 60개 안에 있다 (숨겨진 요소 포함)
- [ ] 버튼을 누른 결과가 버튼보다 아래에 나타난다
- [ ] 첫 화면 상단에 `예시로 체험하기`가 있다
- [ ] '가상', 'dummy', 'test' 문구가 화면에 없다. 예시 데이터는 '예시 학습자'로 표기했다
- [ ] 375px에서 가로 스크롤이 생기지 않는다
- [ ] 로딩 중 버튼이 비활성화되고 상태 문구가 보인다. 오류는 문장으로 보인다

인터랙티브 요소 수와 375px 폭은 브라우저 콘솔에서 확인할 수 있다.

```js
document.querySelectorAll('a[href],button,input,textarea,select,[tabindex]').length
document.documentElement.scrollWidth   // 375px 창에서 375여야 함
```
