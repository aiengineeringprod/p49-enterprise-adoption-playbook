import { useCallback, useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import {
  Braces, BookOpen, ChevronRight, CircleHelp, Code2, FileText, Gauge, Layers, Library, ListChecks, LogOut, Radar as RadarIcon,
  ShieldCheck, X,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import AdoptionPlan from "./AdoptionPlan";
import AssessmentForm from "./AssessmentForm";
import { ApiError, apiRequest, downloadExport, newIdempotencyKey } from "./api";
import GapList from "./GapList";
import Knowledge from "./Knowledge";
import Quiz from "./Quiz";
import BookLink from "./BookLink";
import Radar from "./Radar";
import { bandTone, readinessLabel, round1 } from "./logic";
import type { Assessment, AssessmentSummary, ApiOperation, QuestionnaireView, Session } from "./types";

const WORKSPACE = ["Assessment", "Maturity Radar", "Gap List", "Adoption Plan"];
const KNOWLEDGE_PAGES = ["About this Project", "From the Book", "Code Explained", "Tools & Frameworks", "Term Glossary", "API Explorer"];
const QUIZ_PAGE = "Check My Understanding";
const WORKSPACE_ICONS: LucideIcon[] = [ListChecks, RadarIcon, Gauge, FileText];
const KNOWLEDGE_ICONS: Record<string, LucideIcon> = {
  "About this Project": FileText,
  "From the Book": BookOpen,
  "Code Explained": Code2,
  "Tools & Frameworks": Layers,
  "Term Glossary": BookOpen,
  "API Explorer": Braces,
};
const RETRYABLE = new Set(["UNKNOWN_OUTCOME", "DEPENDENCY_UNAVAILABLE"]);

const message = (failure: unknown, fallback: string) => (failure instanceof Error ? failure.message : fallback);

export default function App() {
  const [page, setPage] = useState("Assessment");
  const [key, setKey] = useState("");
  const [keyDraft, setKeyDraft] = useState("");
  const [session, setSession] = useState<Session | null>(null);
  const [questionnaire, setQuestionnaire] = useState<QuestionnaireView | null>(null);
  const [answers, setAnswersState] = useState<Record<string, number>>({});
  const [pendingKey, setPendingKey] = useState<string | null>(null);
  const [retryable, setRetryable] = useState(false);
  const [summaries, setSummaries] = useState<AssessmentSummary[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [selected, setSelected] = useState<Assessment | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [module, setModule] = useState("scoring");
  const [operations, setOperations] = useState<ApiOperation[]>([]);
  const [swagger, setSwagger] = useState(false);

  // Changing any answer changes the payload, so a pending retry must not reuse its key.
  const setAnswers = (next: Record<string, number>) => {
    setAnswersState(next);
    setPendingKey(null);
    setRetryable(false);
  };

  const refreshList = useCallback(async (apiKey: string) => {
    const list = await apiRequest<AssessmentSummary[]>(apiKey, "/api/v1/assessments?limit=50");
    setSummaries(list);
    return list;
  }, []);

  const loadSelected = useCallback(async (apiKey: string, id: string) => {
    if (!id) { setSelected(null); return; }
    setSelected(await apiRequest<Assessment>(apiKey, `/api/v1/assessments/${id}`));
  }, []);

  const connect = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      const candidate = keyDraft.trim();
      const who = await apiRequest<Session>(candidate, "/api/v1/session");
      const form = await apiRequest<QuestionnaireView>(candidate, "/api/v1/questionnaire");
      const list = await refreshList(candidate);
      setKey(candidate); setKeyDraft(""); setSession(who); setQuestionnaire(form);
      if (list[0]) { setSelectedId(list[0].id); await loadSelected(candidate, list[0].id); }
    } catch (failure) {
      setError(message(failure, "Could not connect"));
    } finally { setBusy(false); }
  };

  const disconnect = () => {
    setKey(""); setSession(null); setQuestionnaire(null); setSummaries([]); setSelected(null); setSelectedId("");
    setAnswersState({}); setPendingKey(null); setRetryable(false); setNotice(""); setError("");
  };

  const submit = async (name: string, purpose: string) => {
    if (!session || session.role !== "assessor") return;
    const idempotencyKey = pendingKey ?? newIdempotencyKey();
    setBusy(true); setError(""); setNotice("");
    try {
      const view = await apiRequest<Assessment>(key, "/api/v1/assessments", {
        method: "POST", headers: { "Idempotency-Key": idempotencyKey },
        body: JSON.stringify({ name, purpose, answers }),
      });
      setPendingKey(null); setRetryable(false);
      setSelected(view); setSelectedId(view.id);
      setNotice(view.outcome === "replayed" ? "That submission was already stored. Showing the stored result." : "Assessment scored and stored.");
      await refreshList(key);
      setPage("Maturity Radar");
    } catch (failure) {
      if (failure instanceof ApiError && RETRYABLE.has(failure.code)) {
        setPendingKey(idempotencyKey); setRetryable(true);
      }
      setError(message(failure, "Scoring failed"));
    } finally { setBusy(false); }
  };

  const loadSamples = async () => {
    setBusy(true); setError("");
    try {
      const list = await apiRequest<Assessment[]>(key, "/api/v1/assessments/samples", { method: "POST" });
      await refreshList(key);
      if (list[0]) { setSelectedId(list[0].id); setSelected(list[0]); }
      setNotice("Loaded the ILLUSTRATIVE samples. They are labelled demonstrations, not customer data.");
    } catch (failure) { setError(message(failure, "Sample load failed")); }
    finally { setBusy(false); }
  };

  const chooseAssessment = async (id: string) => {
    setSelectedId(id);
    try { await loadSelected(key, id); } catch (failure) { setError(message(failure, "Could not open that assessment")); }
  };

  const exportPlan = async (url: string, fileName: string) => {
    try { await downloadExport(key, url, fileName); } catch (failure) { setError(message(failure, "Export failed")); }
  };

  useEffect(() => {
    if (page !== "API Explorer" || !session) return;
    fetch("/openapi.json").then((response) => response.json()).then((schema: {
      paths: Record<string, Record<string, { summary?: string; tags?: string[] }>>;
    }) => {
      setOperations(Object.entries(schema.paths).flatMap(([path, methods]) => Object.entries(methods).map(([method, op]) => ({
        path, method: method.toUpperCase(), summary: op.summary ?? "", tags: op.tags ?? [],
      }))));
    }).catch(() => setOperations([]));
  }, [page, session]);

  useEffect(() => {
    if (!session || !key) return;
    if (page === "Maturity Radar" || page === "Gap List" || page === "Adoption Plan") {
      void loadSelected(key, selectedId).catch((failure) => setError(message(failure, "Could not load assessment")));
    }
  }, [page, session, key, selectedId, loadSelected]);

  const nav = (label: string, Icon: LucideIcon, sub = false) => (
    <button key={label} className={`nav-item ${page === label ? "active" : ""} ${sub ? "sub" : ""}`}
      aria-current={page === label ? "page" : undefined} onClick={() => setPage(label)}>
      <Icon size={17} /><span>{label}</span>{page === label && <span className="nav-indicator" />}
    </button>
  );
  const canWrite = session?.role === "assessor";
  const headline = useMemo(() => (selected ? readinessLabel(selected.scorecard.readiness) : ""), [selected]);

  const needsAssessment = (
    <div className="card empty-state">
      <h2>No assessment selected</h2>
      <p>Score an assessment on the Assessment page, or load the labelled illustrative samples.</p>
      {canWrite && <button className="secondary" onClick={() => void loadSamples()} disabled={busy}>Load illustrative samples</button>}
    </div>
  );

  const selector = (
    <label className="field assessment-picker">Assessment
      <select value={selectedId} onChange={(event) => void chooseAssessment(event.target.value)}>
        <option value="">Choose an assessment</option>
        {summaries.map((item) => <option key={item.id} value={item.id}>{item.name} ({item.overall_score.toFixed(1)})</option>)}
      </select>
    </label>
  );

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-icon"><Library size={23} /></div><div>AGENT<span>ENGINEERING LABS</span></div></div>
        <div className="project-switch"><span className="project-icon">49</span><div>Adoption Playbook<small>Volume 05 / Project 49</small></div><ChevronRight size={15} /></div>
        <nav aria-label="Main navigation">
          <span className="nav-label">WORKSPACE</span>
          {WORKSPACE.map((label, index) => nav(label, WORKSPACE_ICONS[index]))}
          <span className="nav-label knowledge-label"><BookOpen size={13} /> KNOWLEDGE BASE</span>
          {KNOWLEDGE_PAGES.map((label) => nav(label, KNOWLEDGE_ICONS[label] ?? BookOpen, true))}
        </nav>
        <div className="sidebar-bottom">
          {nav(QUIZ_PAGE, CircleHelp)}
          <div className="environment"><span className={`connection-dot ${session ? "online" : ""}`} />
            <div>{session ? "Connected workspace" : "Workspace disconnected"}<small>{session ? `${session.tenant_id} / ${session.role}` : "Connect with your API key"}</small></div>
            {session && <button className="icon-button" aria-label="Disconnect" onClick={disconnect}><LogOut size={15} /></button>}</div>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar"><div>Projects <ChevronRight size={13} /> <span>P49</span><ChevronRight size={13} /><strong>{page}</strong></div>
          <span className="top-label"><ShieldCheck size={14} /> Illustrative data only. No outcome claims.</span></header>
        <main>
          {error && <div className="error-banner" role="alert">{error}<button aria-label="Dismiss error" onClick={() => setError("")}><X size={16} /></button></div>}
          {notice && <div className="notice" role="status">{notice}</div>}
          {!session && (
            <form className="connection-card card" onSubmit={(event) => { void connect(event); }}>
              <div><strong>Connect to your playbook workspace</strong><p>Use a key from your local .env. The key stays in memory and is cleared on refresh.</p></div>
              <label className="sr-only" htmlFor="api-key">API key</label>
              <input id="api-key" type="password" autoComplete="off" placeholder="Enter your API key" value={keyDraft} onChange={(event) => setKeyDraft(event.target.value)} required />
              <button className="primary" disabled={busy}>{busy ? "Connecting..." : "Connect"}</button>
            </form>
          )}

          {page === "Assessment" && session && questionnaire && (
            <section className="fade-in">
              <div className="page-title"><div><span className="eyebrow">PROJECT 49 / READINESS ASSESSMENT</span><h1>Adoption readiness questionnaire</h1>
                <p>Rate each question from 0 to 4 against the shared anchors. Scoring is deterministic and documented in the API.</p></div>
                <span className="chapter-tag"><Layers size={14} /> questionnaire {questionnaire.questionnaire_version}</span></div>
              {!canWrite && <p className="notice">Your key has the reader role. Use an assessor key to score new assessments.</p>}
              <AssessmentForm questionnaire={questionnaire} answers={answers} setAnswers={setAnswers} onSubmit={(name, purpose) => void submit(name, purpose)}
                busy={busy} canWrite={canWrite} pendingRetry={retryable} />
              {canWrite && <button className="secondary sample-button" onClick={() => void loadSamples()} disabled={busy}>Load illustrative samples</button>}
              <details className="anchor-key"><summary>Level anchors</summary>
                <ul>{Object.entries(questionnaire.level_anchors).map(([level, text]) => <li key={level}><strong>{level}</strong> {text}</li>)}</ul>
              </details>
              {pendingKey && <p className="muted">Pending key kept for retry. Changing an answer clears it.</p>}
            </section>
          )}

          {page === "Maturity Radar" && session && (
            <section className="fade-in">
              <div className="page-title"><div><span className="eyebrow">MATURITY BY DOMAIN</span><h1>Maturity radar</h1>
                <p>{selected ? headline : "Each axis is one domain, scored 0 to 100."}</p></div></div>
              {selector}
              {!selected ? needsAssessment : (
                <div className="radar-layout">
                  <div className="card radar-card">
                    <Radar domains={selected.scorecard.domains} />
                  </div>
                  <div className="card score-card">
                    <span className="eyebrow">OVERALL</span>
                    <strong className={`overall-score tone-${bandTone(selected.scorecard.overall_score)}`}>{round1(selected.scorecard.overall_score).toFixed(1)}</strong>
                    <span className="band-label">{selected.scorecard.band}</span>
                    <span className={`readiness-pill readiness-${selected.scorecard.readiness}`}>{selected.scorecard.readiness}</span>
                    <p className="muted">{headline}</p>
                    {selected.scorecard.gate_failures.length > 0 && (
                      <p><strong>Gate questions below threshold:</strong> {selected.scorecard.gate_failures.join(", ")}</p>
                    )}
                    <table className="domain-table">
                      <thead><tr><th scope="col">Domain</th><th scope="col">Score</th><th scope="col">Band</th><th scope="col">Weight</th></tr></thead>
                      <tbody>{selected.scorecard.domains.map((domain) => (
                        <tr key={domain.key}><td>{domain.title}</td><td>{domain.score.toFixed(1)}</td><td>{domain.band}</td><td>{domain.weight}%</td></tr>
                      ))}</tbody>
                    </table>
                  </div>
                </div>
              )}
            </section>
          )}

          {page === "Gap List" && session && (
            <section className="fade-in">
              <div className="page-title"><div><span className="eyebrow">WHAT TO FIX FIRST</span><h1>Gap list</h1>
                <p>Every answer below the target level, ordered by priority and severity. Each gap names an owner role.</p></div></div>
              {selector}
              {selected ? <GapList gaps={selected.gaps} /> : needsAssessment}
            </section>
          )}

          {page === "Adoption Plan" && session && (
            <section className="fade-in">
              <div className="page-title"><div><span className="eyebrow">PHASED, OWNED, EVIDENCED</span><h1>Adoption plan</h1>
                <p>Phases are planning windows. The export is a planning artefact, not a certification or an outcome claim.</p></div></div>
              {selector}
              {selected ? <AdoptionPlan assessment={selected} onExport={(url, name) => void exportPlan(url, name)} /> : needsAssessment}
            </section>
          )}

          {page === "API Explorer" && (
            <section className="fade-in">
              <div className="page-title"><div><span className="eyebrow">VERSIONED CONTRACTS / OPENAPI 3.1</span><h1>API Explorer</h1>
                <p>Every operation from the live spec. Swagger UI is embedded from the same running API.</p></div></div>
              <div className="api-list">{operations.map((operation) => (
                <div className="card api-row" key={`${operation.method}-${operation.path}`}>
                  <span className={`http-method ${operation.method.toLowerCase()}`}>{operation.method}</span>
                  <div><code>{operation.path}</code><p>{operation.summary}</p></div>
                </div>))}</div>
              <button className="primary" onClick={() => setSwagger(!swagger)}>{swagger ? "Hide" : "Show"} interactive Swagger</button>
              {swagger && <iframe className="swagger-frame" title="Interactive Swagger API documentation" src="/docs" />}
            </section>
          )}

          {(["About this Project", "Code Explained", "Tools & Frameworks", "Term Glossary"].includes(page)) && (
            <Knowledge page={page} module={module} setModule={setModule} apiKey={key} />
          )}
          {page === "From the Book" && <BookLink />}
          {page === QUIZ_PAGE && <Quiz />}
        </main>
        <footer><span>P49 Enterprise Adoption Playbook</span><span>Deterministic rules. No model calls.</span></footer>
      </div>
    </div>
  );
}
