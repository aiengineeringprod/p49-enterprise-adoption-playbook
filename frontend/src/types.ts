export type Role = "assessor" | "reader";
export type Readiness = "blocked" | "conditional" | "ready";
export type Priority = "P1" | "P2" | "P3";
export type PlanPriority = Priority | "SUSTAIN";

export interface Session {
  tenant_id: string;
  caller_id: string;
  role: Role;
  questionnaire_version: string;
  scoring_version: string;
  contract: string;
}

export interface QuestionView {
  id: string;
  prompt: string;
  weight: number;
  gate: boolean;
  evidence: string;
  action: string;
}

export interface DomainView {
  key: string;
  title: string;
  weight: number;
  owner: string;
  purpose: string;
  questions: QuestionView[];
}

export interface QuestionnaireView {
  questionnaire_version: string;
  scoring_version: string;
  level_anchors: Record<string, string>;
  target_level: number;
  gate_threshold: number;
  domains: DomainView[];
}

export interface DomainScore {
  key: string;
  title: string;
  weight: number;
  score: number;
  band: string;
  level: number;
}

export interface Scorecard {
  overall_score: number;
  band: string;
  level: number;
  readiness: Readiness;
  gate_failures: string[];
  domains: DomainScore[];
}

export interface Gap {
  domain_key: string;
  domain_title: string;
  owner: string;
  question_id: string;
  prompt: string;
  current_level: number;
  target_level: number;
  weight: number;
  gate: boolean;
  severity: number;
  priority: Priority;
  action: string;
  evidence: string;
}

export interface PlanItem {
  priority: PlanPriority;
  phase: string;
  window: string;
  domain_key: string;
  owner: string;
  question_id: string | null;
  action: string;
  evidence: string;
}

export interface Assessment {
  id: string;
  outcome: "created" | "replayed";
  name: string;
  purpose: string;
  tenant_id: string;
  caller_id: string;
  questionnaire_version: string;
  scoring_version: string;
  created_at: string;
  request_id: string;
  answers: Record<string, number>;
  scorecard: Scorecard;
  gaps: Gap[];
  plan: PlanItem[];
}

export interface AssessmentSummary {
  id: string;
  name: string;
  overall_score: number;
  band: string;
  readiness: string;
  created_at: string;
}

export interface ApiOperation {
  path: string;
  method: string;
  summary: string;
  tags: string[];
}
