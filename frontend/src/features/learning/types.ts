import type { Attempt, Graph, Lesson, Result } from '../../shared/contracts';

export type CompleteRequest = {
  session_id: string;
  concept_id: string;
  elapsed_seconds: number;
  attempt_id: string;
};

export type CompleteResponse = {
  record_id: string;
  elapsed_seconds: number;
};

export type ShareRequest = {
  session_id: string;
  graph_id: string;
  graph_version: number;
};

export type ShareResponse = {
  share_id: string;
  url: string;
};

export type PublicShareResponse = {
  share_id: string;
  target_id: string;
  graph: Graph;
};

export type LearningAttemptLog = {
  attempt_id: string;
  concept_id: string;
  question_id: string;
  correct: boolean;
  submitted_at: string;
};

export type LearningCompletionLog = {
  record_id: string;
  attempt_id: string;
  concept_id: string;
  elapsed_seconds: number;
  completed_at: string;
};

export type SessionLearningRecords = {
  session_id: string;
  total_elapsed_seconds: number;
  completions: LearningCompletionLog[];
  attempts: LearningAttemptLog[];
};

/**
 * Payload handed off from Learning to Diagnosis (Team 2).
 * Learning never mutates mastery state directly.
 */
export type EvaluationHandoff = {
  session_id: string;
  concept_id: string;
  attempt_id: string;
  correct: boolean;
  explanation: string;
  elapsed_seconds: number;
};

export interface LearningAdapter {
  getLesson(conceptId: string): Promise<Lesson>;
  answerLesson(attempt: Attempt): Promise<Result>;
  completeLesson(request: CompleteRequest): Promise<CompleteResponse>;
  getSessionRecords(sessionId: string): Promise<SessionLearningRecords>;
  createShare(request: ShareRequest): Promise<ShareResponse>;
  getShare(shareId: string): Promise<PublicShareResponse>;
}
