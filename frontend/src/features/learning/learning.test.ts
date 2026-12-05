import { describe, expect, test } from 'vitest';
import {
  createMockLearningAdapter,
  createStudyTimer,
  formatDurationSeconds,
  formatEstimatedMinutes,
  MOCK_DEMO_GRAPH,
  MOCK_DEMO_PATH,
} from './index';

describe('Learning timer and duration formatting', () => {
  test('distinguishes estimated minutes from actual measured seconds', () => {
    expect(formatEstimatedMinutes(25)).toBe('25분 (예상)');
    expect(formatDurationSeconds(45)).toBe('45초');
    expect(formatDurationSeconds(125)).toBe('2분 5초');
    expect(formatDurationSeconds(-10)).toBe('0초');
  });

  test('measures elapsed seconds deterministically with custom clock', () => {
    let now = 1_000;
    const timer = createStudyTimer(() => now);
    timer.start();
    now += 35_400;
    expect(timer.elapsedSeconds()).toBe(35);
    expect(timer.stop()).toBe(35);
    now += 10_000;
    // Stopped timer does not keep accumulating
    expect(timer.elapsedSeconds()).toBe(35);
    timer.reset();
    expect(timer.elapsedSeconds()).toBe(0);
  });
});

describe('Learning independent mock adapter', () => {
  test('fetches lesson without leaking correct_answer', async () => {
    const adapter = createMockLearningAdapter(MOCK_DEMO_GRAPH);
    const lesson = await adapter.getLesson('chain_rule');

    expect(lesson.concept_id).toBe('chain_rule');
    expect(lesson.explanation.length).toBeGreaterThan(0);
    expect(lesson.examples.length).toBeGreaterThanOrEqual(2);
    expect(lesson.question.question_id).toBe('lq_chain_rule');
    expect('correct_answer' in lesson.question).toBe(false);
  });

  test('grades answers with attempt_id idempotency and conflict rejection', async () => {
    const adapter = createMockLearningAdapter(MOCK_DEMO_GRAPH);
    const lesson = await adapter.getLesson('composite_function');

    const attempt = {
      session_id: MOCK_DEMO_PATH.session_id,
      question_id: lesson.question.question_id,
      concept_id: lesson.concept_id,
      answer: '(x + 3)²',
      attempt_id: 'fe-att-1',
    };

    const first = await adapter.answerLesson(attempt);
    expect(first.correct).toBe(true);

    const retry = await adapter.answerLesson(attempt);
    expect(retry).toEqual(first);

    const records = await adapter.getSessionRecords(MOCK_DEMO_PATH.session_id);
    expect(records.attempts).toHaveLength(1);

    await expect(
      adapter.answerLesson({ ...attempt, answer: 'x² + 3' }),
    ).rejects.toThrow(/409/);
  });

  test('records actual completion time independently of estimated path minutes', async () => {
    const adapter = createMockLearningAdapter(MOCK_DEMO_GRAPH);

    const c1 = await adapter.completeLesson({
      session_id: 'fe-session-1',
      concept_id: 'composite_function',
      elapsed_seconds: 90,
      attempt_id: 'comp-1',
    });
    const c1Retry = await adapter.completeLesson({
      session_id: 'fe-session-1',
      concept_id: 'composite_function',
      elapsed_seconds: 90,
      attempt_id: 'comp-1',
    });
    expect(c1Retry).toEqual(c1);

    await adapter.completeLesson({
      session_id: 'fe-session-1',
      concept_id: 'chain_rule',
      elapsed_seconds: 120,
      attempt_id: 'comp-2',
    });

    const records = await adapter.getSessionRecords('fe-session-1');
    expect(records.total_elapsed_seconds).toBe(210);
    expect(records.completions).toHaveLength(2);
  });

  test('creates privacy-safe share links containing only public target and graph', async () => {
    const adapter = createMockLearningAdapter(MOCK_DEMO_GRAPH);
    const created = await adapter.createShare({
      session_id: 'secret-sender-session',
      graph_id: MOCK_DEMO_GRAPH.graph_id,
      graph_version: MOCK_DEMO_GRAPH.version,
    });

    expect(created.url).toBe(`/share/${created.share_id}`);

    const shared = await adapter.getShare(created.share_id);
    expect(shared.target_id).toBe('chain_rule');
    expect(shared.graph.graph_id).toBe('demo-chain-rule');
    const serialized = JSON.stringify(shared);
    expect(serialized).not.toContain('secret-sender-session');
    expect(serialized).not.toContain('mastery');
    expect(serialized).not.toContain('correct_answer');
  });

  test('provides lessons for computation_graph, gradient, and backpropagation', async () => {
    const adapter = createMockLearningAdapter(MOCK_DEMO_GRAPH);
    for (const conceptId of ['computation_graph', 'gradient', 'backpropagation']) {
      const lesson = await adapter.getLesson(conceptId);
      expect(lesson.concept_id).toBe(conceptId);
      expect(lesson.question.question_id).toBe(`lq_${conceptId}`);
      expect('correct_answer' in lesson.question).toBe(false);
    }
  });
});
