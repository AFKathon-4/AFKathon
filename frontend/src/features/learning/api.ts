import { api } from '../../shared/api';
import type { Attempt, Lesson, Result } from '../../shared/contracts';
import type {
  CompleteRequest,
  CompleteResponse,
  LearningAdapter,
  PublicShareResponse,
  SessionLearningRecords,
  ShareRequest,
  ShareResponse,
} from './types';

export const getLesson = (id: string) =>
  api<Lesson>(`/learning/${encodeURIComponent(id)}`);

export const answerLesson = (attempt: Attempt) =>
  api<Result>('/learning/answer', attempt);

export const completeLesson = (request: CompleteRequest) =>
  api<CompleteResponse>('/learning/complete', request);

export const getSessionLearningRecords = (sessionId: string) =>
  api<SessionLearningRecords>(
    `/learning/sessions/${encodeURIComponent(sessionId)}/records`,
  );

export const createShareLink = (request: ShareRequest) =>
  api<ShareResponse>('/share', request);

export const getSharedGraph = (shareId: string) =>
  api<PublicShareResponse>(`/share/${encodeURIComponent(shareId)}`);

export const httpLearningAdapter: LearningAdapter = {
  getLesson,
  answerLesson,
  completeLesson,
  getSessionRecords: getSessionLearningRecords,
  createShare: createShareLink,
  getShare: getSharedGraph,
};
