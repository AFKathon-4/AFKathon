import {api} from '../../shared/api';
import type {State, Status} from '../../shared/contracts';

/**
 * 지식 상태 변경 경계. 지식 상태의 유일한 쓰기 책임자는 팀원 2(Diagnosis)다.
 * Navigation은 바뀐 상태를 받아 경로만 다시 계산한다.
 */
export type KnowledgeStateAdapter = {
  setStatus: (state: State, conceptId: string, status: Status) => Promise<State>;
};

/** 실제 세션: 팀원 2의 PATCH /diagnosis/state 호출. */
export const diagnosisStateAdapter: KnowledgeStateAdapter = {
  setStatus: (state, concept_id, status) =>
    api<State>('/diagnosis/state', {session_id: state.session_id, concept_id, status, state_version: state.state_version}, 'PATCH'),
};

/**
 * 예시 학습자 전용 스텁. 현재 Diagnosis mock은 연쇄법칙 그래프 세션만 알기 때문에,
 * 역전파 예시에서는 PATCH /diagnosis/state와 같은 계약(state_version +1, evidence에 'manual' 추가)을 로컬에서 흉내 낸다.
 * 팀원 2가 예시 그래프 세션을 지원하면 diagnosisStateAdapter로 바꾼다. 경로 계산은 항상 백엔드에서 실제로 수행된다.
 */
export const exampleStateAdapter: KnowledgeStateAdapter = {
  setStatus: async (state, conceptId, status) => ({
    ...state,
    state_version: state.state_version + 1,
    mastery: state.mastery.some(m => m.concept_id === conceptId)
      ? state.mastery.map(m => (m.concept_id === conceptId ? {...m, status, evidence: [...m.evidence, 'manual']} : m))
      : [...state.mastery, {concept_id: conceptId, status, evidence: ['manual']}],
  }),
};
