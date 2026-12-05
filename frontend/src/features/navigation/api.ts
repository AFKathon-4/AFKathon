import {api} from '../../shared/api';
import type {Graph, State, Path} from '../../shared/contracts';
import type {ExampleSession, NavigationPath, RerouteReason, RerouteResult} from './types';

/** 경로 생성. 응답은 공통 Path의 상위집합이라 기존 Path 소비 코드도 그대로 동작한다. */
export const generatePath = (graph: Graph, state: State, completed_concepts: string[] = []) =>
  api<NavigationPath>('/path/generate', {graph, state, completed_concepts});

/** 재탐색. reason이 없으면 평가 결과에 의한 상태 변경으로 간주한다. */
export const recalculate = (graph: Graph, state: State, previous_path: Path, reason?: RerouteReason, completed_concepts: string[] = []) =>
  api<RerouteResult>('/path/recalculate', {graph, state, previous_path, reason, completed_concepts});

/** '예시 학습자'용 역전파 그래프와 초기 지식 상태. */
export const getExample = () => api<ExampleSession>('/path/example');
