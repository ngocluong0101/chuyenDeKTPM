import { useId } from 'react';

const W = 320;
const H = 92;
const PAD = 4;

// Thẻ chỉ số: số lớn + biểu đồ đường. points: [{t, v}], domain: [tMin, tMax], yMax: trần trục tung.
export default function MetricCard({ title, unit, points, domain, yMax, level, threshold, decimals = 0, hint }) {
  const gid = useId().replace(/:/g, '');
  const [t0, t1] = domain;
  const span = Math.max(1, t1 - t0);
  const x = (t) => PAD + ((t - t0) / span) * (W - 2 * PAD);
  const y = (v) => H - PAD - (Math.min(v, yMax) / yMax) * (H - 2 * PAD);
  const last = points.length ? points[points.length - 1] : null;
  const lvl = last ? level(last.v) : 'good';
  const line = points.map((p, i) => `${i ? 'L' : 'M'}${x(p.t).toFixed(1)} ${y(p.v).toFixed(1)}`).join(' ');
  const area = points.length ? `${line} L${x(last.t).toFixed(1)} ${H - PAD} L${x(points[0].t).toFixed(1)} ${H - PAD} Z` : '';

  return (
    <div className={'metric lvl-' + lvl}>
      <div className="metric-head">
        <span className="metric-title">{title}</span>
        <span className="metric-value">
          {last ? last.v.toFixed(decimals) : '—'}
          <small>{unit}</small>
        </span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="metric-svg">
        <defs>
          <linearGradient id={`g-${gid}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="currentColor" stopOpacity="0.35" />
            <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
          </linearGradient>
        </defs>
        {threshold != null && (
          <g>
            <line x1="0" x2={W} y1={y(threshold)} y2={y(threshold)} className="metric-threshold" />
          </g>
        )}
        {area && <path d={area} fill={`url(#g-${gid})`} />}
        {line && <path d={line} className="metric-line" />}
        {last && <circle cx={x(last.t)} cy={y(last.v)} r="4" className={'metric-dot' + (lvl === 'bad' ? ' pulse' : '')} />}
      </svg>
      {hint && <div className="metric-hint">{hint}</div>}
    </div>
  );
}
