import { describe, expect, it } from "vitest";
import { scoreAnswers, TRACKS } from "./Quiz";
import { quizzes } from "./knowledge-data";

describe("Check My Understanding scoring", () => {
  it("counts only answers that match the correct index", () => {
    const questions = [{ correct: 0 }, { correct: 2 }, { correct: 1 }];
    expect(scoreAnswers(questions, { 0: 0, 1: 3, 2: 1 })).toBe(2);
  });

  it("scores zero when nothing is answered", () => {
    expect(scoreAnswers(quizzes[TRACKS[0]], {})).toBe(0);
  });

  it("lists the tracks in the order the Knowledge Base expects", () => {
    expect(TRACKS).toEqual(["Scoring and Maturity", "Gaps and the Adoption Plan", "Security, Tenancy and Data",
      "Governance and Operations"]);
  });

  it("answers a known question correctly when the right option is chosen", () => {
    const scoring = quizzes["Scoring and Maturity"];
    const allCorrect = Object.fromEntries(scoring.map((question, index) => [index, question.correct]));
    expect(scoreAnswers(scoring, allCorrect)).toBe(scoring.length);
  });
});
