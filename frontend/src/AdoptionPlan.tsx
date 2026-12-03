import { Download } from "lucide-react";
import { exportFileName, exportUrl, groupPlan, priorityLabel } from "./logic";
import type { Assessment } from "./types";

/** The adoption plan grouped by phase, with an export that downloads Markdown or JSON through the API. */
export default function AdoptionPlan({ assessment, onExport }: {
  assessment: Assessment;
  onExport: (url: string, fileName: string) => void;
}) {
  const groups = groupPlan(assessment.plan);
  return (
    <section className="adoption-plan">
      <div className="plan-actions">
        <button className="primary" onClick={() => onExport(exportUrl(assessment.id, "markdown"), exportFileName(assessment.id, "markdown"))}>
          <Download size={15} /> Export Markdown
        </button>
        <button className="secondary" onClick={() => onExport(exportUrl(assessment.id, "json"), exportFileName(assessment.id, "json"))}>
          <Download size={15} /> Export JSON
        </button>
      </div>
      <ol className="phase-track" aria-label="Plan phases">
        {groups.map((group, index) => (
          <li key={group.priority} className="phase-step" style={{ animationDelay: `${index * 0.15}s` }}>
            <span className="phase-name">{group.phase}</span>
            <span className="muted">{group.window}</span>
            <strong>{group.items.length} action{group.items.length === 1 ? "" : "s"}</strong>
          </li>
        ))}
      </ol>
      {groups.map((group) => (
        <div className="card plan-group" key={group.priority}>
          <h3>{priorityLabel(group.priority)}</h3>
          <table className="plan-table">
            <thead><tr><th scope="col">Question</th><th scope="col">Owner</th><th scope="col">Action</th><th scope="col">Evidence to produce</th></tr></thead>
            <tbody>
              {group.items.map((item) => (
                <tr key={`${item.domain_key}-${item.question_id ?? "sustain"}`}>
                  <td>{item.question_id ?? item.domain_key}</td>
                  <td>{item.owner}</td>
                  <td>{item.action}</td>
                  <td>{item.evidence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </section>
  );
}
