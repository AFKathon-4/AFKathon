import type { Attempt, Graph, Lesson, Path, Result } from '../../shared/contracts';
import type {
  CompleteRequest,
  CompleteResponse,
  LearningAdapter,
  LearningAttemptLog,
  LearningCompletionLog,
  PublicShareResponse,
  SessionLearningRecords,
  ShareRequest,
  ShareResponse,
} from './types';

export const MOCK_DEMO_GRAPH: Graph = {
  graph_id: 'demo-chain-rule',
  version: 1,
  target_id: 'chain_rule',
  nodes: [
    { id: 'function', name: '함수', estimated_minutes: 5 },
    { id: 'derivative', name: '미분', estimated_minutes: 10 },
    { id: 'composite_function', name: '합성함수', estimated_minutes: 10 },
    { id: 'chain_rule', name: '연쇄법칙', estimated_minutes: 15 },
  ],
  edges: [
    { from: 'function', to: 'derivative', kind: 'required', evidence_status: 'unverified', sources: [] },
    { from: 'function', to: 'composite_function', kind: 'required', evidence_status: 'unverified', sources: [] },
    { from: 'derivative', to: 'chain_rule', kind: 'required', evidence_status: 'unverified', sources: [] },
    { from: 'composite_function', to: 'chain_rule', kind: 'required', evidence_status: 'unverified', sources: [] },
  ],
};

export const MOCK_DEMO_PATH: Path = {
  session_id: 'demo-session',
  graph_id: 'demo-chain-rule',
  graph_version: 1,
  state_version: 1,
  path_version: 1,
  target_id: 'chain_rule',
  ordered_concepts: ['composite_function', 'chain_rule'],
  skipped_concepts: ['function', 'derivative'],
  baseline_minutes: 40,
  estimated_minutes: 25,
  estimated_savings_percent: 37.5,
};

type PrivateLessonFixture = {
  concept_id: string;
  explanation: string;
  examples: string[];
  question: {
    question_id: string;
    concept_id: string;
    prompt: string;
    options: string[];
    correct_answer: string;
    explanation: string;
  };
};

const PRIVATE_LESSONS: Record<string, PrivateLessonFixture> = {
  function: {
    concept_id: 'function',
    explanation: '함수는 정의역의 각 입력값 x에 출력값 f(x)를 정확히 하나씩 대응시키는 규칙이다.',
    examples: ['f(x) = 2x + 1', 'g(x) = x²'],
    question: {
      question_id: 'lq_function',
      concept_id: 'function',
      prompt: '다음 중 함수의 조건을 만족하는 대응은?',
      options: [
        '모든 실수 x에 대해 x²을 대응시키는 규칙',
        '양수 x에 대해 +√x와 -√x를 동시에 대응시키는 규칙',
      ],
      correct_answer: '모든 실수 x에 대해 x²을 대응시키는 규칙',
      explanation: '각 입력 x마다 출력이 단 하나로 결정되어야 함수가 된다.',
    },
  },
  derivative: {
    concept_id: 'derivative',
    explanation: '미분은 입력의 미소 변화에 대한 출력의 순간 변화율이다.',
    examples: ['(x³)′ = 3x²', '(4x² + 5)′ = 8x'],
    question: {
      question_id: 'lq_derivative',
      concept_id: 'derivative',
      prompt: 'f(x) = 3x² + 2의 도함수 f′(x)는?',
      options: ['6x', '3x + 2'],
      correct_answer: '6x',
      explanation: '3x²의 미분은 6x이고 상수항 2의 미분은 0이다.',
    },
  },
  composite_function: {
    concept_id: 'composite_function',
    explanation: '합성함수 f(g(x))는 안쪽 함수 g(x)의 결과를 바깥 함수 f에 대입하는 함수다.',
    examples: ['f(u) = u³, g(x) = x + 2 ⇒ (x + 2)³', 'f(u) = 2u, g(x) = x² + 1 ⇒ 2(x² + 1)'],
    question: {
      question_id: 'lq_composite_function',
      concept_id: 'composite_function',
      prompt: 'f(u) = u², g(x) = x + 3일 때 합성함수 f(g(x))는?',
      options: ['(x + 3)²', 'x² + 3'],
      correct_answer: '(x + 3)²',
      explanation: '안쪽 함수 g(x) = x + 3 전체를 바깥 함수의 u 자리에 대입한다.',
    },
  },
  chain_rule: {
    concept_id: 'chain_rule',
    explanation: '연쇄법칙은 바깥 함수의 미분 f′(g(x))에 안쪽 함수의 미분 g′(x)를 곱하는 규칙이다.',
    examples: ['d/dx (2x + 1)³ = 6(2x + 1)²', 'd/dx sin(x²) = 2x cos(x²)'],
    question: {
      question_id: 'lq_chain_rule',
      concept_id: 'chain_rule',
      prompt: 'y = (2x + 1)³의 도함수 dy/dx는?',
      options: ['6(2x + 1)²', '3(2x + 1)²'],
      correct_answer: '6(2x + 1)²',
      explanation: '바깥 함수의 미분 3(2x + 1)²에 안쪽 함수의 미분 2를 곱한다.',
    },
  },
  computation_graph: {
    concept_id: 'computation_graph',
    explanation: '계산 그래프는 수식의 연산을 노드로, 값의 의존성을 방향 간선으로 표현한 방향 비순환 그래프(DAG)다.',
    examples: ['z = (x + y) · w → 덧셈 노드 a = x + y, 곱셈 노드 z = a · w', '곱셈 노드 국소 미분: ∂z/∂a = w, ∂z/∂w = a'],
    question: {
      question_id: 'lq_computation_graph',
      concept_id: 'computation_graph',
      prompt: '계산 그래프에서 각 연산 노드가 역전파를 위해 활용하는 핵심 값은?',
      options: [
        '해당 노드의 입력에 대한 출력의 국소 미분(local gradient)',
        '모든 입력 변수의 평균값',
      ],
      correct_answer: '해당 노드의 입력에 대한 출력의 국소 미분(local gradient)',
      explanation: '각 노드는 상류 기울기에 자신의 국소 미분을 곱해 하류로 전달한다.',
    },
  },
  gradient: {
    concept_id: 'gradient',
    explanation: '그래디언트(∇f)는 다변수 함수의 각 입력 변수에 대한 편미분을 모은 벡터다.',
    examples: ['f(x, y) = x² + 3y ⇒ ∇f(x, y) = (2x, 3)', '경사하강법 갱신: wᵢ ← wᵢ - η · (∂L/∂wᵢ)'],
    question: {
      question_id: 'lq_gradient',
      concept_id: 'gradient',
      prompt: 'f(x, y) = x² + 2xy의 그래디언트 ∇f(x, y)는?',
      options: ['(2x + 2y, 2x)', '(2x, 2y)'],
      correct_answer: '(2x + 2y, 2x)',
      explanation: 'x에 대한 편미분은 2x + 2y, y에 대한 편미분은 2x이다.',
    },
  },
  backpropagation: {
    concept_id: 'backpropagation',
    explanation: '역전파는 계산 그래프의 출력에서 입력 방향으로 연쇄법칙을 반복 적용해 모든 파라미터의 그래디언트를 계산한다.',
    examples: ['∂L/∂w = (∂L/∂ŷ) · (∂ŷ/∂w)', '중간 노드의 상류 기울기를 재사용해 계산을 효율화한다.'],
    question: {
      question_id: 'lq_backpropagation',
      concept_id: 'backpropagation',
      prompt: '역전파 알고리즘이 계산 그래프를 출력에서 입력 방향으로 거슬러 올라가며 반복 적용하는 미분 법칙은?',
      options: ['연쇄법칙(Chain Rule)', "로피탈의 정리(L'Hôpital's Rule)"],
      correct_answer: '연쇄법칙(Chain Rule)',
      explanation: '역전파는 상류 기울기와 국소 미분을 곱하는 연쇄법칙을 반복 적용한다.',
    },
  },
};

function sanitizePublicGraph(graph: Graph): Graph {
  return {
    graph_id: graph.graph_id,
    version: graph.version,
    target_id: graph.target_id,
    nodes: graph.nodes.map((node) => ({
      id: node.id,
      name: node.name,
      estimated_minutes: node.estimated_minutes,
    })),
    edges: graph.edges.map((edge) => ({
      from: edge.from,
      to: edge.to,
      kind: edge.kind,
      evidence_status: edge.evidence_status,
      sources: [...edge.sources],
    })),
  };
}

/**
 * Independent mock adapter for running and testing Learning without
 * backend or other teammates' modules.
 */
export function createMockLearningAdapter(graph: Graph = MOCK_DEMO_GRAPH): LearningAdapter {
  const attempts = new Map<string, { payload: string; result: Result }>();
  const attemptLogs = new Map<string, LearningAttemptLog[]>();
  const completions = new Map<string, { payload: string; response: CompleteResponse }>();
  const completionLogs = new Map<string, LearningCompletionLog[]>();
  const shares = new Map<string, Graph>();
  let recordSeq = 0;
  let shareSeq = 0;

  return {
    async getLesson(conceptId: string): Promise<Lesson> {
      const fixture = PRIVATE_LESSONS[conceptId];
      if (!fixture) {
        throw new Error(`API 404: Unknown lesson (${conceptId})`);
      }
      return {
        concept_id: fixture.concept_id,
        explanation: fixture.explanation,
        examples: [...fixture.examples],
        question: {
          question_id: fixture.question.question_id,
          concept_id: fixture.question.concept_id,
          prompt: fixture.question.prompt,
          options: [...fixture.question.options],
        },
      };
    },

    async answerLesson(attempt: Attempt): Promise<Result> {
      const fixture = PRIVATE_LESSONS[attempt.concept_id];
      if (!fixture || fixture.question.question_id !== attempt.question_id) {
        throw new Error('API 404: Unknown question');
      }
      const key = `${attempt.session_id}:${attempt.attempt_id}`;
      const serialized = JSON.stringify(attempt);
      const existing = attempts.get(key);
      if (existing) {
        if (existing.payload !== serialized) {
          throw new Error('API 409: Attempt mismatch');
        }
        return { ...existing.result };
      }
      const result: Result = {
        correct: attempt.answer === fixture.question.correct_answer,
        explanation: fixture.question.explanation,
        concept_id: attempt.concept_id,
        attempt_id: attempt.attempt_id,
      };
      attempts.set(key, { payload: serialized, result });
      const list = attemptLogs.get(attempt.session_id) ?? [];
      list.push({
        attempt_id: attempt.attempt_id,
        concept_id: attempt.concept_id,
        question_id: attempt.question_id,
        correct: result.correct,
        submitted_at: new Date().toISOString(),
      });
      attemptLogs.set(attempt.session_id, list);
      return { ...result };
    },

    async completeLesson(request: CompleteRequest): Promise<CompleteResponse> {
      if (!PRIVATE_LESSONS[request.concept_id]) {
        throw new Error('API 404: Unknown concept');
      }
      const key = `${request.session_id}:${request.attempt_id}`;
      const serialized = JSON.stringify({
        concept_id: request.concept_id,
        elapsed_seconds: request.elapsed_seconds,
      });
      const existing = completions.get(key);
      if (existing) {
        if (existing.payload !== serialized) {
          throw new Error('API 409: Completion mismatch');
        }
        return { ...existing.response };
      }
      recordSeq += 1;
      const response: CompleteResponse = {
        record_id: `mock-record-${recordSeq}`,
        elapsed_seconds: request.elapsed_seconds,
      };
      completions.set(key, { payload: serialized, response });
      const list = completionLogs.get(request.session_id) ?? [];
      list.push({
        record_id: response.record_id,
        attempt_id: request.attempt_id,
        concept_id: request.concept_id,
        elapsed_seconds: request.elapsed_seconds,
        completed_at: new Date().toISOString(),
      });
      completionLogs.set(request.session_id, list);
      return { ...response };
    },

    async getSessionRecords(sessionId: string): Promise<SessionLearningRecords> {
      const sessionCompletions = completionLogs.get(sessionId) ?? [];
      const sessionAttempts = attemptLogs.get(sessionId) ?? [];
      const totalElapsed = sessionCompletions.reduce((sum, item) => sum + item.elapsed_seconds, 0);
      return {
        session_id: sessionId,
        total_elapsed_seconds: totalElapsed,
        completions: sessionCompletions.map((item) => ({ ...item })),
        attempts: sessionAttempts.map((item) => ({ ...item })),
      };
    },

    async createShare(request: ShareRequest): Promise<ShareResponse> {
      if (request.graph_id !== graph.graph_id || request.graph_version !== graph.version) {
        throw new Error('API 404: Unknown graph');
      }
      shareSeq += 1;
      const shareId = `mock-share-${shareSeq}`;
      shares.set(shareId, sanitizePublicGraph(graph));
      return {
        share_id: shareId,
        url: `/share/${shareId}`,
      };
    },

    async getShare(shareId: string): Promise<PublicShareResponse> {
      const publicGraph = shares.get(shareId);
      if (!publicGraph) {
        throw new Error('API 404: Unknown share');
      }
      return {
        share_id: shareId,
        target_id: publicGraph.target_id,
        graph: sanitizePublicGraph(publicGraph),
      };
    },
  };
}
