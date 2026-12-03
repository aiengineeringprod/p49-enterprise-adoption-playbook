import { useState } from "react";
import type { FormEvent } from "react";
import { CheckCircle2, Send } from "lucide-react";
import { LEVEL_SHORT, LEVELS, missingAnswers, totalQuestions } from "./logic";
import type { QuestionnaireView } from "./types";

interface Props {
  questionnaire: QuestionnaireView;
  answers: Record<string, number>;
  setAnswers: (next: Record<string, number>) => void;
  onSubmit: (name: string, purpose: string) => void;
  busy: boolean;
  canWrite: boolean;
  pendingRetry: boolean;
}

/** One domain at a time. Every question needs one level from 0 to 4 before the assessment can be submitted. */
export default function AssessmentForm({ questionnaire, answers, setAnswers, onSubmit, busy, canWrite, pendingRetry }: Props) {
  const [domainIndex, setDomainIndex] = useState(0);
  const [name, setName] = useState("Illustrative pilot review");
  const [purpose, setPurpose] = useState("Illustrative: readiness check for one internal assistant.");
  const domain = questionnaire.domains[domainIndex];
  const missing = missingAnswers(questionnaire, answers);
  const answered = totalQuestions(questionnaire) - missing.length;
  const submit = (event: FormEvent) => { event.preventDefault(); onSubmit(name, purpose); };

  return (
    <form className="assessment-form card" onSubmit={submit} aria-label="Readiness questionnaire">
      <div className="domain-tabs" role="tablist" aria-label="Assessment domains">
        {questionnaire.domains.map((item, index) => (
          <button type="button" role="tab" key={item.key} aria-selected={index === domainIndex}
            className={index === domainIndex ? "selected" : ""} onClick={() => setDomainIndex(index)}>
            {item.title} <small>{item.weight}%</small>
          </button>
        ))}
      </div>
      <p className="domain-purpose"><strong>{domain.title}:</strong> {domain.purpose} <span className="muted">Owner: {domain.owner}.</span></p>
      <fieldset className="question-fields">
        {domain.questions.map((question) => (
          <div className="question-field" key={question.id}>
            <legend>
              <span className="eyebrow">{question.id.toUpperCase()} / WEIGHT {question.weight}{question.gate ? " / GATE" : ""}</span>
              <span className="question-prompt">{question.prompt}</span>
            </legend>
            <div className="level-options" role="radiogroup" aria-label={question.prompt}>
              {LEVELS.map((level) => (
                <label key={level} className={answers[question.id] === level ? "level chosen" : "level"}>
                  <input type="radio" name={question.id} value={level} checked={answers[question.id] === level}
                    onChange={() => setAnswers({ ...answers, [question.id]: level })} />
                  <span className="level-number">{level}</span>
                  <span>{LEVEL_SHORT[level]}</span>
                </label>
              ))}
            </div>
          </div>
        ))}
      </fieldset>
      <div className="domain-nav">
        <button type="button" className="secondary" disabled={domainIndex === 0} onClick={() => setDomainIndex(domainIndex - 1)}>Previous domain</button>
        <button type="button" className="secondary" disabled={domainIndex === questionnaire.domains.length - 1}
          onClick={() => setDomainIndex(domainIndex + 1)}>Next domain</button>
      </div>
      <div className="submit-block">
        <label className="field">Assessment name
          <input value={name} onChange={(event) => setName(event.target.value)} minLength={3} maxLength={120} required />
        </label>
        <label className="field">Purpose (no personal data)
          <input value={purpose} onChange={(event) => setPurpose(event.target.value)} minLength={3} maxLength={240} required />
        </label>
        <p className="progress" role="status"><CheckCircle2 size={15} /> {answered} of {totalQuestions(questionnaire)} answered</p>
        {pendingRetry && <p className="warning-note">The last submit did not confirm. Submitting again reuses the same Idempotency-Key, so it cannot create a duplicate.</p>}
        <button className="primary" disabled={!canWrite || busy || missing.length > 0}>
          <Send size={15} /> {busy ? "Scoring..." : pendingRetry ? "Retry with the same key" : "Score assessment"}
        </button>
        {!canWrite && <p className="muted">Your key has the reader role. Scoring needs an assessor key.</p>}
      </div>
    </form>
  );
}
