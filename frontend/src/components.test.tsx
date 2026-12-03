import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import AssessmentForm from "./AssessmentForm";
import GapList from "./GapList";
import Radar from "./Radar";
import type { DomainScore, Gap, QuestionnaireView } from "./types";

afterEach(() => cleanup());

const domains: DomainScore[] = [
  { key: "governance", title: "Governance", weight: 20, score: 60, band: "Defined", level: 3 },
  { key: "security", title: "Security", weight: 25, score: 65, band: "Defined", level: 3 },
  { key: "data", title: "Data", weight: 20, score: 45, band: "Developing", level: 2 },
  { key: "operations", title: "Operations", weight: 20, score: 60.7, band: "Defined", level: 3 },
  { key: "people", title: "People", weight: 15, score: 45, band: "Developing", level: 2 },
];

describe("Radar", () => {
  it("renders one axis and one label per domain, with scores", () => {
    const { container } = render(<Radar domains={domains} reducedMotion />);
    expect(container.querySelectorAll(".radar-axis")).toHaveLength(5);
    expect(container.querySelectorAll(".radar-label")).toHaveLength(5);
    expect(screen.getByRole("img", { name: /Maturity radar/i })).toBeTruthy();
    expect(screen.getByText("60.7")).toBeTruthy();
  });

  it("animates the polygon only when reduced motion is not requested", () => {
    const { container, rerender } = render(<Radar domains={domains} reducedMotion={false} />);
    expect(container.querySelector("animate")).not.toBeNull();
    rerender(<Radar domains={domains} reducedMotion />);
    expect(container.querySelector("animate")).toBeNull();
  });
});

const gaps: Gap[] = [
  { domain_key: "security", domain_title: "Security", owner: "Security reviewer", question_id: "sec-1",
    prompt: "Are identities least-privilege?", current_level: 0, target_level: 3, weight: 3, gate: true, severity: 9,
    priority: "P1", action: "Issue one identity per agent.", evidence: "Identity inventory." },
  { domain_key: "data", domain_title: "Data", owner: "Data owner", question_id: "dat-3", prompt: "Is content redacted?",
    current_level: 2, target_level: 3, weight: 1, gate: false, severity: 1, priority: "P3", action: "Add redaction.",
    evidence: "Redaction rules." },
];

describe("GapList", () => {
  it("shows priority badges, the owner and the playbook action in priority order", () => {
    render(<GapList gaps={gaps} />);
    const items = screen.getAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(within(items[0]).getByText("P1")).toBeTruthy();
    expect(within(items[0]).getByText(/Issue one identity per agent/)).toBeTruthy();
    expect(within(items[0]).getByText("Gate")).toBeTruthy();
  });

  it("says so when there are no gaps", () => {
    render(<GapList gaps={[]} />);
    expect(screen.getByText(/No gaps/)).toBeTruthy();
  });
});

const questionnaire: QuestionnaireView = {
  questionnaire_version: "2026.1", scoring_version: "adoption-readiness/1", target_level: 3, gate_threshold: 2,
  level_anchors: { "0": "Absent" },
  domains: [{ key: "governance", title: "Governance", weight: 20, owner: "Business owner", purpose: "Purpose text",
    questions: [
      { id: "gov-1", prompt: "First question?", weight: 2, gate: true, evidence: "e", action: "a" },
      { id: "gov-2", prompt: "Second question?", weight: 1, gate: false, evidence: "e", action: "a" },
    ] }],
};

describe("AssessmentForm", () => {
  it("keeps submit disabled until every question has an answer", async () => {
    const onSubmit = vi.fn();
    const setAnswers = vi.fn();
    render(<AssessmentForm questionnaire={questionnaire} answers={{ "gov-1": 2 }} setAnswers={setAnswers}
      onSubmit={onSubmit} busy={false} canWrite pendingRetry={false} />);
    const submit = screen.getByRole("button", { name: /Score assessment/ });
    expect((submit as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByText(/1 of 2 answered/)).toBeTruthy();
  });

  it("records a chosen level through the setter", async () => {
    const setAnswers = vi.fn();
    render(<AssessmentForm questionnaire={questionnaire} answers={{}} setAnswers={setAnswers}
      onSubmit={vi.fn()} busy={false} canWrite pendingRetry={false} />);
    await userEvent.click(screen.getAllByRole("radio")[3]);
    expect(setAnswers).toHaveBeenCalledWith({ "gov-1": 3 });
  });

  it("disables scoring for a reader key", () => {
    render(<AssessmentForm questionnaire={questionnaire} answers={{ "gov-1": 1, "gov-2": 1 }} setAnswers={vi.fn()}
      onSubmit={vi.fn()} busy={false} canWrite={false} pendingRetry={false} />);
    expect((screen.getByRole("button", { name: /Score assessment/ }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByText(/reader role/)).toBeTruthy();
  });
});
