import type { Gap, PlanItem, PlanPriority, QuestionnaireView, Readiness } from "./types";

export const LEVELS = [0, 1, 2, 3, 4] as const;
export const LEVEL_SHORT = ["Absent", "Ad hoc", "Defined", "Managed", "Optimised"];
export const PHASE_ORDER: PlanPriority[] = ["P1", "P2", "P3", "SUSTAIN"];
export const RADAR_CENTER = 150;
export const RADAR_RADIUS = 120;

/** Question ids that still have no answer. An assessment can be submitted only when this list is empty. */
export function missingAnswers(questionnaire: QuestionnaireView, answers: Record<string, number>): string[] {
  return questionnaire.domains.flatMap((domain) => domain.questions.map((question) => question.id))
    .filter((id) => !Number.isInteger(answers[id]));
}

export function totalQuestions(questionnaire: QuestionnaireView): number {
  return questionnaire.domains.reduce((sum, domain) => sum + domain.questions.length, 0);
}

/** Vertex of a radar axis. Axis 0 points straight up; axes run clockwise. Scores are 0 to 100. */
export function radarPoint(index: number, count: number, score: number,
  radius = RADAR_RADIUS, center = RADAR_CENTER): { x: number; y: number } {
  const angle = -Math.PI / 2 + (2 * Math.PI * index) / count;
  const distance = (radius * Math.max(0, Math.min(100, score))) / 100;
  return { x: round1(center + distance * Math.cos(angle)), y: round1(center + distance * Math.sin(angle)) };
}

export function radarPolygon(scores: number[], radius = RADAR_RADIUS, center = RADAR_CENTER): string {
  return scores.map((score, index) => {
    const point = radarPoint(index, scores.length, score, radius, center);
    return `${point.x},${point.y}`;
  }).join(" ");
}

export function round1(value: number): number {
  return Math.round(value * 10) / 10;
}

export function readinessLabel(readiness: Readiness | string): string {
  switch (readiness) {
    case "blocked": return "Blocked: a gate question is below the minimum";
    case "conditional": return "Conditional: fix the priority-one gaps first";
    case "ready": return "Ready: no gate or priority-one gaps";
    default: return readiness;
  }
}

export function priorityLabel(priority: PlanPriority): string {
  return { P1: "Priority 1 - days 0-30", P2: "Priority 2 - days 31-60", P3: "Priority 3 - days 61-90", SUSTAIN: "Sustain" }[priority];
}

export function sortGaps(gaps: Gap[]): Gap[] {
  const rank = { P1: 1, P2: 2, P3: 3 } as const;
  return [...gaps].sort((a, b) => rank[a.priority] - rank[b.priority] || b.severity - a.severity);
}

export function groupPlan(plan: PlanItem[]): { priority: PlanPriority; phase: string; window: string; items: PlanItem[] }[] {
  return PHASE_ORDER.map((priority) => {
    const items = plan.filter((item) => item.priority === priority);
    const sample = items[0];
    return { priority, phase: sample?.phase ?? priority, window: sample?.window ?? "", items };
  }).filter((group) => group.items.length > 0);
}

export function bandTone(score: number): "low" | "mid" | "high" {
  if (score < 40) return "low";
  if (score < 75) return "mid";
  return "high";
}

export function exportUrl(assessmentId: string, format: "markdown" | "json"): string {
  return `/api/v1/assessments/${encodeURIComponent(assessmentId)}/plan/export?format=${format}`;
}

export function exportFileName(assessmentId: string, format: "markdown" | "json"): string {
  return `adoption-plan-${assessmentId}.${format === "markdown" ? "md" : "json"}`;
}
