'use client';
import {useState} from 'react';
import {exampleStateAdapter, getExample, PathScreen, type ExampleSession} from '../../features/navigation';
import {Button, ErrorMessage} from '../../shared/ui';
import '../../shared/ui/ui.css';

/** 경로 화면 단독 진입점. 통합 앱 shell(팀원 4)에서는 PathScreen 컴포넌트를 직접 쓴다. */
export default function PathPage() {
  const [example, setExample] = useState<ExampleSession>();
  const [busy, setBusy] = useState(false);
  const [run, setRun] = useState(0);
  const [error, setError] = useState<unknown>(null);

  async function start() {
    setBusy(true);
    setError(null);
    try {
      setExample(await getExample());
      setRun(n => n + 1);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="kg-root path-page">
      <style>{`.path-page{max-width:var(--content-max-width);margin:0 auto;padding:var(--space-xl) var(--space-md);display:grid;grid-template-columns:minmax(0,1fr);gap:var(--space-xl);background:var(--color-canvas);border-radius:0}
      .path-page h1{margin:0;font-size:var(--text-heading-3);line-height:var(--leading-heading-3);color:var(--color-ink)}
      .path-page__intro{display:grid;gap:var(--space-sm)}.path-page__intro p{margin:0;color:var(--color-slate)}`}</style>
      <div className="path-page__intro">
        <h1>Knowledge GPS 학습 경로</h1>
        <p>이미 아는 개념은 건너뛰고, 목표까지 필요한 개념만 순서대로 보여드려요.</p>
        <Button onClick={start} loading={busy} loadingText="예시를 불러오는 중…">{example ? '예시 다시 시작하기' : '예시로 체험하기'}</Button>
        <ErrorMessage error={error} title="예시를 불러오지 못했습니다" />
      </div>
      {example && (
        <PathScreen
          key={run}
          graph={example.graph}
          initialState={example.state}
          adapter={exampleStateAdapter}
          learnerLabel={example.learner_label}
        />
      )}
    </main>
  );
}
