import type {Graph, Path, State, Status} from '../../shared/contracts';

/** POST /path/generate 응답: 공통 Path + 화면 표시용 상세. */
export type PathStep = {
  order: number;
  concept_id: string;
  name: string;
  status: Status;
  unconfirmed: boolean;
  evidence: string[];
  estimated_minutes: number;
  reason: {is_target: boolean; required_by: string[]; chain: string[]; text: string};
};

export type SkippedConcept = {
  concept_id: string;
  name: string;
  status: Status;
  evidence: string[];
  estimated_minutes: number;
  reason: string;
};

export type PathEdge = {from: string; to: string; evidence_status: 'verified' | 'inferred' | 'unverified'; sources: string[]};

export type NavigationPath = Path & {
  status: 'in_progress' | 'completed';
  total_concepts: number;
  prerequisite_count: number;
  learn_count: number;
  skipped_count: number;
  minutes_saved: number;
  unconfirmed_concepts: string[];
  steps: PathStep[];
  skipped: SkippedConcept[];
  edges: PathEdge[];
  estimate_note: string;
};

export type RerouteReason = {
  source: 'remediation' | 'manual' | 'assessment';
  concept_ids: string[];
  confirmed?: boolean;
  message?: string | null;
};

/** POST /path/recalculate 응답. path, added_concepts, removed_concepts는 공통 계약 필드. */
export type RerouteResult = {
  status: 'changed' | 'no_change';
  path: NavigationPath;
  previous_path: Path;
  added_concepts: string[];
  removed_concepts: string[];
  reordered_concepts: string[];
  reason: RerouteReason & {message: string};
  remaining_minutes_before: number;
  remaining_minutes_after: number;
};

export type ExampleSession = {learner_label: string; graph: Graph; state: State};
