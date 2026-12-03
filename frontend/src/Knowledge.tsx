import { ArrowRight, BookOpen, Code2, Layers, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { GapPlanInfographic, IdempotencyInfographic, ScoringInfographic } from "./Infographics";
import { about, codeTabs, glossary, pipelineSteps, tools } from "./knowledge-data";

interface SourceView { module: string; path: string; source: string }

export default function Knowledge({ page, module, setModule, apiKey }: {
  page: string;
  module: string;
  setModule: (next: string) => void;
  apiKey: string;
}) {
  if (page === "About this Project") return <About />;
  if (page === "Code Explained") return <CodeExplained module={module} setModule={setModule} apiKey={apiKey} />;
  if (page === "Tools & Frameworks") return <Tools />;
  if (page === "Term Glossary") return <Glossary />;
  return null;
}

function About() {
  return (
    <section className="fade-in">
      <div className="page-title"><div><span className="eyebrow">PROJECT 49 / {about.chapter.toUpperCase()}</span>
        <h1>About this Project</h1><p>{about.summary}</p></div>
        <span className="chapter-tag"><Layers size={14} /> Five domains</span></div>
      <div className="stat-grid">
        <div className="card"><h2>Problem</h2><p>{about.problem}</p></div>
        <div className="card"><h2>What it does</h2><ul>{about.outcomes.map((line) => <li key={line}>{line}</li>)}</ul></div>
        <div className="card"><h2>What it does not claim</h2><p>{about.notClaimed}</p></div>
      </div>
      <div className="card"><h2>How a score is produced</h2><ScoringInfographic />
        <ol className="pipeline-list">{pipelineSteps.map(([name, detail]) => <li key={name}><strong>{name}</strong> <ArrowRight size={13} /> {detail}</li>)}</ol>
      </div>
      <div className="card"><h2>Gap to plan</h2><GapPlanInfographic /></div>
      <div className="card"><h2>Idempotent writes</h2><IdempotencyInfographic /></div>
    </section>
  );
}

function CodeExplained({ module, setModule, apiKey }: { module: string; setModule: (next: string) => void; apiKey: string }) {
  const [source, setSource] = useState<SourceView | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let cancelled = false;
    setError("");
    fetch(`/api/v1/learning/source?module=${encodeURIComponent(module)}`, { headers: { "X-API-Key": apiKey } })
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) throw new Error(data?.error?.message || "Source unavailable");
        return data as SourceView;
      })
      .then((data) => { if (!cancelled) setSource(data); })
      .catch((failure: Error) => { if (!cancelled) { setSource(null); setError(failure.message); } });
    return () => { cancelled = true; };
  }, [module, apiKey]);
  const current = codeTabs.find(([key]) => key === module);
  return (
    <section className="fade-in">
      <div className="page-title"><div><span className="eyebrow">LEARN FROM THE SOURCE</span><h1>Code Explained</h1>
        <p>The project's own modules, read through an allowlisted endpoint. Nothing else on disk is readable.</p></div>
        <span className="chapter-tag"><Code2 size={14} /> read-only</span></div>
      <div className="tabs code-tabs" role="tablist" aria-label="Modules">
        {codeTabs.map(([key]) => (
          <button key={key} role="tab" aria-selected={module === key} className={module === key ? "selected" : ""} onClick={() => setModule(key)}>{key}</button>
        ))}
      </div>
      <p className="explain-line"><ShieldCheck size={14} /> {current?.[1]}</p>
      {error && <p className="error-banner" role="alert">{error}</p>}
      <pre className="source-view" aria-label={`Source of ${module}`}>{source ? source.source : "Connect with your API key to read the source."}</pre>
    </section>
  );
}

function Tools() {
  return (
    <section className="fade-in">
      <div className="page-title"><div><span className="eyebrow">WHY EACH PIECE IS HERE</span><h1>Tools & Frameworks</h1>
        <p>The stack and the reason for each choice. Where a common tool was left out, the reason is given too.</p></div></div>
      <div className="tool-grid">{tools.map(([name, role, why]) => (
        <article className="card tool-card" key={name}><span className="eyebrow">{role.toUpperCase()}</span><h3>{name}</h3><p>{why}</p></article>
      ))}</div>
    </section>
  );
}

function Glossary() {
  return (
    <section className="fade-in">
      <div className="page-title"><div><span className="eyebrow">TERMS USED IN THE APP</span><h1>Term Glossary</h1>
        <p>Plain definitions of the words on screen, in the API, and in the exported plan.</p></div>
        <span className="chapter-tag"><BookOpen size={14} /> {glossary.length} terms</span></div>
      <dl className="glossary">{glossary.map(([term, meaning]) => (
        <div className="glossary-row card" key={term}><dt>{term}</dt><dd>{meaning}</dd></div>
      ))}</dl>
    </section>
  );
}

