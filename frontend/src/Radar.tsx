import { useMemo } from "react";
import type { DomainScore } from "./types";
import { radarPoint, radarPolygon, RADAR_CENTER, RADAR_RADIUS } from "./logic";

/** True when the user asked for reduced motion. Missing matchMedia (for example in jsdom) means no preference. */
export function prefersReducedMotion(): boolean {
  return typeof window !== "undefined" && typeof window.matchMedia === "function"
    && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Animated maturity radar, one axis per domain. Inline SVG; the polygon grows from the centre on load. */
export default function Radar({ domains, reducedMotion = prefersReducedMotion() }:
  { domains: DomainScore[]; reducedMotion?: boolean }) {
  const scores = domains.map((domain) => domain.score);
  const target = useMemo(() => radarPolygon(scores), [scores]);
  const start = useMemo(() => radarPolygon(scores.map(() => 0)), [scores]);
  const summary = domains.map((domain) => `${domain.title} ${domain.score.toFixed(1)}`).join(", ");
  return (
    <figure className="radar-figure" aria-label="Maturity radar by domain">
      <svg viewBox="-70 -50 440 400" role="img" aria-labelledby="radar-title radar-desc" className="radar">
        <title id="radar-title">Maturity radar by domain</title>
        <desc id="radar-desc">{`Scores out of 100: ${summary}`}</desc>
        {[25, 50, 75, 100].map((ring) => (
          <polygon key={ring} className="radar-ring" points={radarPolygon(scores.map(() => ring))} />
        ))}
        {domains.map((domain, index) => {
          const end = radarPoint(index, domains.length, 100);
          return <line key={domain.key} className="radar-axis" x1={RADAR_CENTER} y1={RADAR_CENTER} x2={end.x} y2={end.y} />;
        })}
        <polygon className="radar-shape" points={reducedMotion ? target : start}>
          {!reducedMotion && (
            <animate attributeName="points" from={start} to={target} dur="0.9s" fill="freeze" calcMode="spline"
              keySplines="0.2 0.8 0.2 1" keyTimes="0;1" />
          )}
        </polygon>
        {domains.map((domain, index) => {
          const label = radarPoint(index, domains.length, 100, RADAR_RADIUS + 26);
          const anchor = label.x < RADAR_CENTER - 8 ? "end" : label.x > RADAR_CENTER + 8 ? "start" : "middle";
          return (
            <g key={`label-${domain.key}`}>
              <circle className="radar-dot" cx={radarPoint(index, domains.length, domain.score).x}
                cy={radarPoint(index, domains.length, domain.score).y} r={4} />
              <text x={label.x} y={label.y} textAnchor={anchor} className="radar-label">
                {domain.title}
                <tspan x={label.x} dy="1.2em" className="radar-score">{domain.score.toFixed(1)}</tspan>
              </text>
            </g>
          );
        })}
      </svg>
      <figcaption className="muted">Scores out of 100 per domain. Rings mark 25, 50, 75 and 100.</figcaption>
    </figure>
  );
}
