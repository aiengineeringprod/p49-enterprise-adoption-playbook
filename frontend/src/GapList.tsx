import { AlertTriangle } from "lucide-react";
import { priorityLabel, sortGaps } from "./logic";
import type { Gap } from "./types";

/** Gaps in priority order. Each card carries the playbook action and the evidence a reviewer should ask for. */
export default function GapList({ gaps }: { gaps: Gap[] }) {
  if (gaps.length === 0) {
    return <p className="card empty-state">No gaps: every answer meets the target level. Keep the evidence current.</p>;
  }
  return (
    <ol className="gap-list" aria-label="Gaps by priority">
      {sortGaps(gaps).map((gap) => (
        <li key={gap.question_id} className={`card gap-card priority-${gap.priority.toLowerCase()}`}>
          <header>
            <span className={`priority-badge ${gap.priority}`}><AlertTriangle size={13} /> {gap.priority}</span>
            <span className="muted">{priorityLabel(gap.priority)}</span>
            {gap.gate && <span className="gate-badge">Gate</span>}
          </header>
          <h3>{gap.prompt}</h3>
          <p className="gap-meta">{gap.domain_title} / owner: {gap.owner} / level {gap.current_level} of {gap.target_level} / severity {gap.severity}</p>
          <p><strong>Next step:</strong> {gap.action}</p>
          <p className="muted"><strong>Evidence:</strong> {gap.evidence}</p>
        </li>
      ))}
    </ol>
  );
}
