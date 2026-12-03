import { describe, expect, it } from "vitest";
import {
  bandTone, exportFileName, exportUrl, groupPlan, missingAnswers, priorityLabel, radarPoint, radarPolygon,
  readinessLabel, sortGaps, totalQuestions,
} from "./logic";
import { quizzes } from "./knowledge-data";
import type { Gap, PlanItem, QuestionnaireView } from "./types";

const questionnaire: QuestionnaireView = {
  questionnaire_version: "2026.1", scoring_version: "adoption-readiness/1", level_anchors: {}, target_level: 3,
  gate_threshold: 2,
  domains: [
    { key: "governance", title: "Governance", weight: 20, owner: "Business owner", purpose: "p",
      questions: [{ id: "gov-1", prompt: "?", weight: 2, gate: true, evidence: "e", action: "a" },
        { id: "gov-2", prompt: "?", weight: 1, gate: false, evidence: "e", action: "a" }] },
    { key: "security", title: "Security", weight: 25, owner: "Security reviewer", purpose: "p",
      questions: [{ id: "sec-1", prompt: "?", weight: 3, gate: true, evidence: "e", action: "a" }] },
  ],
};

const gap = (overrides: Partial<Gap>): Gap => ({
  domain_key: "d", domain_title: "D", owner: "o", question_id: "q", prompt: "p", current_level: 1, target_level: 3,
  weight: 1, gate: false, severity: 1, priority: "P3", action: "a", evidence: "e", ...overrides,
});

describe("answer completeness", () => {
  it("lists every question id with no integer answer", () => {
    expect(missingAnswers(questionnaire, { "gov-1": 2, "sec-1": 0 })).toEqual(["gov-2"]);
    expect(missingAnswers(questionnaire, {})).toEqual(["gov-1", "gov-2", "sec-1"]);
  });

  it("counts questions across domains", () => {
    expect(totalQuestions(questionnaire)).toBe(3);
  });

  it("treats a non-integer as missing", () => {
    expect(missingAnswers(questionnaire, { "gov-1": 2.5, "gov-2": 1, "sec-1": 3 })).toEqual(["gov-1"]);
  });
});

describe("radar geometry", () => {
  it("places a full-score first axis straight up at the radius", () => {
    expect(radarPoint(0, 5, 100)).toEqual({ x: 150, y: 30 });
  });

  it("places a zero score at the centre", () => {
    expect(radarPoint(3, 5, 0)).toEqual({ x: 150, y: 150 });
  });

  it("clamps scores to the 0 to 100 range", () => {
    expect(radarPoint(0, 5, 250)).toEqual(radarPoint(0, 5, 100));
    expect(radarPoint(0, 5, -20)).toEqual(radarPoint(0, 5, 0));
  });

  it("builds a polygon with one vertex per domain", () => {
    const points = radarPolygon([100, 100, 100, 100, 100]).split(" ");
    expect(points).toHaveLength(5);
    expect(points[0]).toBe("150,30");
  });
});

describe("labels and ordering", () => {
  it("maps readiness states to plain labels", () => {
    expect(readinessLabel("blocked")).toMatch(/Blocked/);
    expect(readinessLabel("conditional")).toMatch(/Conditional/);
    expect(readinessLabel("ready")).toMatch(/Ready/);
  });

  it("names the three priority windows", () => {
    expect(priorityLabel("P1")).toContain("0-30");
    expect(priorityLabel("P2")).toContain("31-60");
    expect(priorityLabel("P3")).toContain("61-90");
  });

  it("sorts gaps by priority then severity", () => {
    const sorted = sortGaps([
      gap({ question_id: "a", priority: "P3", severity: 9 }),
      gap({ question_id: "b", priority: "P1", severity: 2 }),
      gap({ question_id: "c", priority: "P1", severity: 6 }),
      gap({ question_id: "d", priority: "P2", severity: 4 }),
    ]);
    expect(sorted.map((g) => g.question_id)).toEqual(["c", "b", "d", "a"]);
  });

  it("groups plan items in phase order and skips empty phases", () => {
    const item = (priority: PlanItem["priority"]): PlanItem => ({
      priority, phase: priority, window: "w", domain_key: "d", owner: "o", question_id: "q", action: "a", evidence: "e",
    });
    const groups = groupPlan([item("P3"), item("P1"), item("P3")]);
    expect(groups.map((g) => g.priority)).toEqual(["P1", "P3"]);
    expect(groups[1].items).toHaveLength(2);
  });

  it("maps scores to tones at the band boundaries", () => {
    expect(bandTone(39.9)).toBe("low");
    expect(bandTone(40)).toBe("mid");
    expect(bandTone(75)).toBe("high");
  });
});

describe("export helpers", () => {
  it("builds a URL for each format with the id encoded", () => {
    expect(exportUrl("abc-123", "markdown")).toBe("/api/v1/assessments/abc-123/plan/export?format=markdown");
    expect(exportUrl("abc-123", "json")).toContain("format=json");
  });

  it("names files by format", () => {
    expect(exportFileName("x", "markdown")).toBe("adoption-plan-x.md");
    expect(exportFileName("x", "json")).toBe("adoption-plan-x.json");
  });

  it("never puts the key in the export URL", () => {
    expect(exportUrl("x", "json")).not.toMatch(/key/i);
  });
});

describe("quiz content", () => {
  it("has at least four tracks with at least seven questions each", () => {
    const tracks = Object.values(quizzes);
    expect(tracks.length).toBeGreaterThanOrEqual(4);
    tracks.forEach((track) => expect(track.length).toBeGreaterThanOrEqual(7));
  });

  it("gives every question four options and a valid correct index with an explanation", () => {
    Object.values(quizzes).flat().forEach((question) => {
      expect(question.options).toHaveLength(4);
      expect(question.correct).toBeGreaterThanOrEqual(0);
      expect(question.correct).toBeLessThan(4);
      expect(question.explanation.length).toBeGreaterThan(10);
    });
  });
});
