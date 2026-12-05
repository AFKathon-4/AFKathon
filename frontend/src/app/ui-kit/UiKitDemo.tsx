'use client';
import {useState} from 'react';
import {Button, Card, ChoiceButtonGroup, ErrorMessage, LoadingState, StatusBadge, TextInput} from '../../shared/ui';

const code = (s: string) => <pre className="uikit-code">{s}</pre>;

export default function UiKitDemo() {
  const [goal, setGoal] = useState('');
  const [level, setLevel] = useState<'new' | 'some' | 'good' | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);

  function fakeRequest(fail: boolean) {
    setLoading(true);
    setError(null);
    setTimeout(() => {
      setLoading(false);
      if (fail) setError(new Error('API 409: {"error":{"code":"409","message":"version mismatch"}}'));
    }, 900);
  }

  return (
    <main className="kg-root uikit">
      <style>{`
        .uikit{max-width:var(--content-max-width);margin:0 auto;padding:var(--space-xl) var(--space-md);display:grid;grid-template-columns:minmax(0,1fr);gap:var(--space-xl);background:var(--color-canvas);border-radius:0}
        .uikit h1{margin:0;font-size:var(--text-heading-3);line-height:var(--leading-heading-3);color:var(--color-ink)}
        .uikit-row{display:flex;flex-wrap:wrap;gap:var(--space-xs);align-items:center;margin-bottom:var(--space-sm)}
        .uikit-code{margin:var(--space-sm) 0 0;padding:var(--space-sm);background:var(--color-surface-code);color:var(--color-on-dark);border-radius:var(--radius-md);font:var(--text-micro)/1.5 var(--font-mono);white-space:pre-wrap;word-break:break-all}
        .uikit-swatch{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:var(--space-xs)}
        .uikit-swatch div{padding:var(--space-sm);border-radius:var(--radius-md);font-size:var(--text-caption)}
      `}</style>
      <header>
        <h1>UI Kit — Knowledge GPS 공통 컴포넌트</h1>
        <p>개발 모드 전용 페이지입니다. 규칙은 <code>docs/UI_RULES.md</code>, 스타일 근거는 <code>DESIGN.md</code>를 보세요.</p>
      </header>

      <Card title="Button — 주 / 보조 / 위험 / 로딩">
        <div className="uikit-row">
          <Button>예시로 체험하기</Button>
          <Button variant="secondary">근거 보기</Button>
          <Button variant="danger">모르겠어요</Button>
          <Button loading>저장</Button>
          <Button disabled>비활성</Button>
        </div>
        {code(`import {Button} from '../../shared/ui'; // features/<모듈>/ 기준 상대경로
<Button onClick={start}>예시로 체험하기</Button>
<Button variant="secondary">근거 보기</Button>
<Button variant="danger">모르겠어요</Button>
<Button loading={busy} loadingText="경로 계산 중…">경로 만들기</Button>`)}
      </Card>

      <Card title="TextInput — placeholder 필수">
        <TextInput placeholder="배우고 싶은 개념을 입력하세요 (예: 역전파)" value={goal} onChange={e => setGoal(e.target.value)} />
        {code(`<TextInput placeholder="배우고 싶은 개념을 입력하세요 (예: 역전파)" value={v} onChange={e=>setV(e.target.value)} />`)}
      </Card>

      <Card title="StatusBadge — 상태 3색 + 텍스트 라벨">
        <div className="uikit-row">
          <StatusBadge status="unknown" />
          <StatusBadge status="needs_learning" />
          <StatusBadge status="mastered" />
          <StatusBadge status="unknown" label="미확인" />
        </div>
        <div className="uikit-swatch">
          <div style={{background: 'var(--status-pending-bg)', color: 'var(--status-pending-text)'}}>unknown → 학습 대기</div>
          <div style={{background: 'var(--status-needs-bg)', color: 'var(--status-needs-text)'}}>needs_learning → 보완 필요</div>
          <div style={{background: 'var(--status-done-bg)', color: 'var(--status-done-text)'}}>mastered → 이해 완료</div>
        </div>
        {code(`<StatusBadge status={m.status} />            // 라벨 자동
<StatusBadge status="unknown" label="미확인" /> // 라벨만 교체`)}
      </Card>

      <Card title="ChoiceButtonGroup — select 대신">
        <ChoiceButtonGroup
          legend="이 개념을 얼마나 알고 있나요?"
          options={[{value: 'new', label: '처음 봐요'}, {value: 'some', label: '들어봤어요'}, {value: 'good', label: '설명할 수 있어요'}]}
          value={level}
          onChange={setLevel}
        />
        <p>선택값: {level ?? '없음'}</p>
        {code(`<ChoiceButtonGroup legend="질문" options={[{value:'a',label:'보기 A'}]} value={v} onChange={setV} />
// 진단 보기처럼 긴 선택지는 direction="vertical"`)}
      </Card>

      <Card title="LoadingState · ErrorMessage">
        <div className="uikit-row">
          <Button loading={loading} loadingText="요청 중…" onClick={() => fakeRequest(false)}>성공 요청</Button>
          <Button variant="secondary" disabled={loading} onClick={() => fakeRequest(true)}>실패 요청</Button>
        </div>
        {loading && <LoadingState message="경로를 계산하고 있습니다…" />}
        <ErrorMessage error={error} />
        {code(`{busy && <LoadingState message="경로를 계산하고 있습니다…" />}
<ErrorMessage error={err} />   // 예외 객체를 넣으면 사람이 읽는 문장으로 변환`)}
      </Card>

      <Card title="Card — 기본 / muted / highlight" tone="muted">
        <Card title="강조 카드" titleAs="h3" tone="highlight">재탐색으로 새로 추가된 단계 등에 사용합니다.</Card>
        {code(`<Card title="학습 경로">…</Card>
<Card tone="muted">…</Card>
<Card tone="highlight">…</Card>`)}
      </Card>
    </main>
  );
}
