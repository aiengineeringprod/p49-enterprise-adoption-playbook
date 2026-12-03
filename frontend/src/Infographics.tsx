/** Inline SVG infographics. Motion uses SMIL and CSS, and the CSS turns motion off under prefers-reduced-motion. */

export function ScoringInfographic() {
  const steps = ["17 answers", "5 domain scores", "1 overall score", "band + gates", "plan"];
  return (
    <figure className="infographic" aria-label="Scoring flow from answers to plan">
      <svg viewBox="0 0 900 150" role="img" aria-labelledby="scoring-title">
        <title id="scoring-title">Answers flow through deterministic scoring into a plan</title>
        {steps.map((label, index) => {
          const x = 10 + index * 180;
          return (
            <g key={label} className="infographic-node" style={{ animationDelay: `${index * 0.12}s` }}>
              <rect x={x} y={44} width={150} height={56} rx={12} />
              <text x={x + 75} y={78} textAnchor="middle">{label}</text>
              {index < steps.length - 1 && <line x1={x + 150} y1={72} x2={x + 180} y2={72} className="infographic-link" />}
            </g>
          );
        })}
        <circle r={6} className="infographic-dot">
          <animateMotion dur="5s" repeatCount="indefinite" path="M 85 72 L 800 72" />
        </circle>
        <text x={450} y={130} textAnchor="middle" className="infographic-caption">Same answers, same numbers. No model call is made.</text>
      </svg>
    </figure>
  );
}

export function GapPlanInfographic() {
  const stages = [["Gap", "level below 3"], ["Priority", "P1, P2 or P3 rule"], ["Window", "days 0-30, 31-60, 61-90"], ["Plan item", "owner, action, evidence"]];
  return (
    <figure className="infographic" aria-label="Gap to priority to window to plan item">
      <svg viewBox="0 0 900 150" role="img" aria-labelledby="gap-plan-title">
        <title id="gap-plan-title">A gap becomes a dated, owned plan item</title>
        {stages.map(([label, caption], index) => {
          const x = 20 + index * 220;
          return (
            <g key={label} className="infographic-node" style={{ animationDelay: `${index * 0.15}s` }}>
              <rect x={x} y={40} width={190} height={64} rx={10} className={index === 0 ? "seg-drop" : "seg-kept"} />
              <text x={x + 95} y={68} textAnchor="middle">{label}</text>
              <text x={x + 95} y={90} textAnchor="middle" className="infographic-caption">{caption}</text>
            </g>
          );
        })}
      </svg>
    </figure>
  );
}

export function IdempotencyInfographic() {
  return (
    <figure className="infographic" aria-label="A write that times out is retried with the same key and replays">
      <svg viewBox="0 0 900 160" role="img" aria-labelledby="idem-title">
        <title id="idem-title">Retry with the same Idempotency-Key replays instead of duplicating</title>
        <rect x={20} y={20} width={220} height={44} rx={8} className="seg-policy" />
        <text x={130} y={47} textAnchor="middle" className="infographic-caption">POST, key K, deadline hit: 504</text>
        <rect x={20} y={92} width={220} height={44} rx={8} className="seg-policy" />
        <text x={130} y={119} textAnchor="middle" className="infographic-caption">POST, key K again: 200 replayed</text>
        <line x1={240} y1={42} x2={420} y2={80} className="infographic-link" />
        <line x1={240} y1={114} x2={420} y2={80} className="infographic-link" />
        <rect x={420} y={54} width={220} height={52} rx={10} className="seg-kept" />
        <text x={530} y={85} textAnchor="middle">One row per (tenant, key)</text>
        <line x1={640} y1={80} x2={720} y2={80} className="infographic-link" />
        <rect x={720} y={54} width={160} height={52} rx={10} className="seg-trunc" />
        <text x={800} y={85} textAnchor="middle">Stored once</text>
      </svg>
    </figure>
  );
}
