'use client';

import { useEffect, useRef, useState } from 'react';
import type { Graph, Lesson, Path, Result } from '../../shared/contracts';
import { httpLearningAdapter } from './api';
import { SharePanel } from './SharePanel';
import { createStudyTimer, formatDurationSeconds, formatEstimatedMinutes } from './timer';
import type {
  EvaluationHandoff,
  LearningAdapter,
  LearningCompletionLog,
} from './types';

let fallbackAttemptCounter = 0;

function nextAttemptId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  fallbackAttemptCounter += 1;
  return `attempt-${fallbackAttemptCounter}`;
}

export type LearningWorkspaceProps = {
  graph: Graph;
  path: Path;
  adapter?: LearningAdapter;
  /** Disable opening/answering lessons while remediation diagnosis is active. */
  disabled?: boolean;
  /**
   * Callback for handing evaluation results off to Diagnosis (Team 2).
   * Learning never mutates mastery state directly.
   */
  onEvaluationResult?: (handoff: EvaluationHandoff) => void | Promise<void>;
  onStartSharedDiagnosis?: (sharedGraph: Graph) => void;
};

export function LearningWorkspace({
  graph,
  path,
  adapter = httpLearningAdapter,
  disabled = false,
  onEvaluationResult,
  onStartSharedDiagnosis,
}: LearningWorkspaceProps) {
  const [selectedConceptId, setSelectedConceptId] = useState<string | null>(null);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [lastResult, setLastResult] = useState<Result | null>(null);
  const [completedIds, setCompletedIds] = useState<string[]>([]);
  const [completions, setCompletions] = useState<LearningCompletionLog[]>([]);
  const [liveElapsedSeconds, setLiveElapsedSeconds] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const timerRef = useRef(createStudyTimer());

  useEffect(() => {
    if (!lesson) return;
    const interval = setInterval(() => {
      setLiveElapsedSeconds(timerRef.current.elapsedSeconds());
    }, 1000);
    return () => clearInterval(interval);
  }, [lesson]);

  function conceptName(conceptId: string): string {
    return graph.nodes.find((node) => node.id === conceptId)?.name ?? conceptId;
  }

  async function openLesson(conceptId: string) {
    setBusy(true);
    setError('');
    setLastResult(null);
    try {
      const fetched = await adapter.getLesson(conceptId);
      timerRef.current.reset();
      timerRef.current.start();
      setLiveElapsedSeconds(0);
      setSelectedConceptId(conceptId);
      setLesson(fetched);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function submitAnswer(option: string) {
    if (!lesson) return;
    setBusy(true);
    setError('');
    const elapsedSeconds = timerRef.current.stop();
    setLiveElapsedSeconds(elapsedSeconds);
    const attemptId = nextAttemptId();

    try {
      const result = await adapter.answerLesson({
        session_id: path.session_id,
        question_id: lesson.question.question_id,
        concept_id: lesson.question.concept_id,
        answer: option,
        attempt_id: attemptId,
      });
      setLastResult(result);

      const completion = await adapter.completeLesson({
        session_id: path.session_id,
        concept_id: lesson.concept_id,
        elapsed_seconds: elapsedSeconds,
        attempt_id: attemptId,
      });

      setCompletions((prev) => [
        ...prev,
        {
          record_id: completion.record_id,
          attempt_id: attemptId,
          concept_id: lesson.concept_id,
          elapsed_seconds: completion.elapsed_seconds,
          completed_at: new Date().toISOString(),
        },
      ]);

      if (result.correct) {
        setCompletedIds((prev) =>
          prev.includes(lesson.concept_id) ? prev : [...prev, lesson.concept_id],
        );
      } else {
        setLesson(null);
      }

      if (onEvaluationResult) {
        await onEvaluationResult({
          session_id: path.session_id,
          concept_id: result.concept_id,
          attempt_id: result.attempt_id,
          correct: result.correct,
          explanation: result.explanation,
          elapsed_seconds: completion.elapsed_seconds,
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  const totalActualSeconds = completions.reduce((sum, item) => sum + item.elapsed_seconds, 0);
  const allCompleted =
    path.ordered_concepts.length > 0 &&
    path.ordered_concepts.every((id) => completedIds.includes(id));

  return (
    <section aria-label="개인화 학습 영역">
      <h2>학습 경로 및 학습 진행</h2>
      <p>
        예상 {path.baseline_minutes}분 → {path.estimated_minutes}분 (절감{' '}
        {path.estimated_savings_percent !== null ? `${path.estimated_savings_percent}%` : 'N/A'})
      </p>
      <p>
        경로 버전 {path.path_version} · 목표 포함 총 {graph.nodes.length}개 중 학습 대상{' '}
        {path.ordered_concepts.length}개 · 제외 {path.skipped_concepts.length}개
      </p>
      <p>
        예상 학습 시간: {formatEstimatedMinutes(path.estimated_minutes)} · 실측 학습 시간:{' '}
        {formatDurationSeconds(totalActualSeconds)}
      </p>

      <div aria-label="학습 개념 목록">
        {path.ordered_concepts.map((conceptId) => {
          const isDone = completedIds.includes(conceptId);
          const isTarget = conceptId === path.target_id;
          return (
            <button
              key={conceptId}
              type="button"
              disabled={busy || disabled}
              aria-pressed={selectedConceptId === conceptId}
              onClick={() => openLesson(conceptId)}
            >
              {conceptName(conceptId)}
              {isTarget ? ' (목표)' : ''}
              {isDone ? ' ✓' : ''}
            </button>
          );
        })}
      </div>

      {error && <p role="alert">{error}</p>}

      {lesson && !disabled && (
        <article aria-label="개념 학습 카드">
          <h3>{conceptName(lesson.concept_id)}</h3>
          <p>현재 개념 실측 시간: {formatDurationSeconds(liveElapsedSeconds)}</p>
          <p>{lesson.explanation}</p>
          <h4>예시</h4>
          <ul>
            {lesson.examples.map((example) => (
              <li key={example}>{example}</li>
            ))}
          </ul>

          <h4>이해도 확인 문제</h4>
          <p>{lesson.question.prompt}</p>
          <div>
            {lesson.question.options.map((option) => (
              <button
                key={option}
                type="button"
                disabled={busy}
                onClick={() => submitAnswer(option)}
              >
                {option}
              </button>
            ))}
          </div>
        </article>
      )}

      {lastResult && (
        <div role="status" aria-label="평가 결과">
          <p>
            <strong>{lastResult.correct ? '정답입니다.' : '오답입니다.'}</strong>{' '}
            {lastResult.explanation}
          </p>
          {!lastResult.correct && (
            <p>진단 모듈로 오답 결과를 전달했습니다. 부족한 선수 개념 추가 진단을 진행하세요.</p>
          )}
        </div>
      )}

      {allCompleted && (
        <section aria-label="학습 완료 요약">
          <h3>학습 완료</h3>
          <p>
            모든 학습 대상 개념({path.ordered_concepts.length}개)을 완료했습니다. 총 실측 학습
            시간: {formatDurationSeconds(totalActualSeconds)} (예상 학습 시간:{' '}
            {formatEstimatedMinutes(path.estimated_minutes)})
          </p>
        </section>
      )}

      <SharePanel
        sessionId={path.session_id}
        graph={graph}
        adapter={adapter}
        onStartSharedDiagnosis={onStartSharedDiagnosis}
      />
    </section>
  );
}
