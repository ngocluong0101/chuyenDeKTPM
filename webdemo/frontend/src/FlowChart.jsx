import { useEffect, useId, useMemo, useRef } from 'react';

const GAP = 230;
const LGAP = 112;
const W = 190;

const succ = (s) => {
  const r = [];
  if (s.next) r.push([s.next, '']);
  if (s.on_true) r.push([s.on_true, 'Có']);
  if (s.on_false) r.push([s.on_false, 'Không']);
  return r;
};

const hOf = (s) => (s.type === 'condition' ? 72 : 68);

const wrap = (t, n) => {
  const out = [];
  let cur = '';
  for (const x of String(t).split(' ')) {
    if ((cur + ' ' + x).trim().length > n) {
      out.push(cur);
      cur = x;
    } else cur = (cur + ' ' + x).trim();
  }
  if (cur) out.push(cur);
  return out.slice(0, 3);
};

function layout(plan) {
  const steps = {};
  plan.steps.forEach((s) => (steps[s.id] = s));
  const state = {};
  const back = new Set();
  const order = [];
  const dfs = (id) => {
    state[id] = 1;
    for (const [t] of succ(steps[id])) {
      if (!steps[t]) continue;
      if (state[t] === 1) back.add(id + '>' + t);
      else if (!state[t]) dfs(t);
    }
    state[id] = 2;
    order.push(id);
  };
  dfs(plan.start);
  order.reverse();
  const level = {};
  order.forEach((id) => (level[id] = 0));
  order.forEach((id) => {
    for (const [t] of succ(steps[id])) {
      if (steps[t] && !back.has(id + '>' + t)) level[t] = Math.max(level[t], level[id] + 1);
    }
  });
  const byLevel = {};
  order.forEach((id) => (byLevel[level[id]] = byLevel[level[id]] || []).push(id));
  const maxN = Math.max(...Object.values(byLevel).map((a) => a.length));
  const parents = {};
  const elab = {};
  order.forEach((id) => (parents[id] = []));
  order.forEach((id) =>
    succ(steps[id]).forEach(([t, lab]) => {
      if (!steps[t]) return;
      elab[id + '>' + t] = lab;
      if (!back.has(id + '>' + t)) parents[t].push(id);
    })
  );
  const pos = {};
  const avg = (id) => {
    const p = parents[id].filter((x) => pos[x]);
    if (!p.length) return 0;
    return p.reduce((s, x) => s + pos[x].x + (elab[x + '>' + id] === 'Có' ? -60 : elab[x + '>' + id] === 'Không' ? 60 : 0), 0) / p.length;
  };
  Object.keys(byLevel)
    .map(Number)
    .sort((a, b) => a - b)
    .forEach((L) => {
      const arr = byLevel[L];
      if (L > 0) arr.sort((a, b) => avg(a) - avg(b));
      arr.forEach((id, i) => (pos[id] = { x: (maxN * GAP) / 2 + (i - (arr.length - 1) / 2) * GAP, y: 50 + L * LGAP }));
    });
  const edges = [];
  order.forEach((id) =>
    succ(steps[id]).forEach(([t, lab]) => {
      if (steps[t]) edges.push({ from: id, to: t, lab, isBack: back.has(id + '>' + t) });
    })
  );
  return { steps, order, pos, edges, width: maxN * GAP, height: Math.max(...Object.keys(byLevel).map(Number)) * LGAP + 110 };
}

export default function FlowChart({ plan, trace = [], upto = 0, tools = {} }) {
  const L = useMemo(() => layout(plan), [plan]);
  const mid = useId().replace(/:/g, '');
  const refs = useRef({});
  const seen = new Set(trace.slice(0, upto).map((e) => e.id));
  const cur = upto > 0 ? trace[upto - 1].id : null;
  const taken = new Set();
  for (let i = 0; i < upto - 1; i++) taken.add(trace[i].id + '>' + trace[i + 1].id);

  useEffect(() => {
    if (cur && refs.current[cur]) refs.current[cur].scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }, [cur]);

  return (
    <div className="chart-wrap">
      <svg width={L.width} height={L.height} viewBox={`0 0 ${L.width} ${L.height}`}>
        <defs>
          <marker id={`ar-${mid}`} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse">
            <path d="M0 0L10 5L0 10z" fill="var(--mute)" />
          </marker>
        </defs>
        {L.edges.map((e) => {
          const s = L.pos[e.from];
          const d = L.pos[e.to];
          const from = L.steps[e.from];
          const to = L.steps[e.to];
          const off = from.type === 'condition' ? (e.lab === 'Có' ? -34 : 34) : 0;
          const x1 = s.x + off;
          const y1 = s.y + hOf(from) / 2;
          const x2 = d.x;
          const y2 = d.y - hOf(to) / 2;
          const path = e.isBack
            ? `M${x1} ${y1} C${x1 + 140} ${y1 + 50},${x2 + 160} ${y2 - 50},${x2} ${y2}`
            : `M${x1} ${y1} C${x1} ${y1 + 38},${x2} ${y2 - 38},${x2} ${y2}`;
          const on = taken.has(e.from + '>' + e.to);
          return (
            <g key={e.from + '>' + e.to + e.lab}>
              <path d={path} className={'edge' + (on ? ' taken' : '')} markerEnd={`url(#ar-${mid})`} />
              {e.lab && (
                <text x={x1 + (off < 0 ? -26 : 8)} y={y1 + 14} className="elabel">
                  {e.lab}
                </text>
              )}
            </g>
          );
        })}
        {L.order.map((id) => {
          const s = L.steps[id];
          const p = L.pos[id];
          const h = hOf(s);
          const risky = s.type === 'action' && tools[s.tool] && tools[s.tool].risk === 'high';
          const missing = s.type === 'action' && s.tool === 'NONE';
          const cls = ['node', s.type, risky ? 'risk' : '', missing ? 'missing' : '', seen.has(id) ? 'visited' : '', id === cur ? 'current' : '']
            .filter(Boolean)
            .join(' ');
          const label = s.type === 'event' ? `Chờ ${s.seconds}s` : s.description;
          return (
            <g key={id} className={cls} transform={`translate(${p.x},${p.y})`} ref={(el) => (refs.current[id] = el)}>
              {s.type === 'condition' ? (
                <polygon points={`${-W / 2 - 16},0 ${-W / 2 + 8},${-h / 2} ${W / 2 - 8},${-h / 2} ${W / 2 + 16},0 ${W / 2 - 8},${h / 2} ${-W / 2 + 8},${h / 2}`} />
              ) : (
                <rect x={-W / 2} y={-h / 2} width={W} height={h} rx={s.type === 'event' ? 22 : 8} />
              )}
              <text x="0" y={-h / 2 + 15} textAnchor="middle" className="nid">
                {id + (s.type === 'action' && s.tool ? ' · ' + s.tool : '')}
              </text>
              {wrap(label, 28).map((ln, i) => (
                <text key={i} x="0" y={-h / 2 + 31 + i * 14} textAnchor="middle">
                  {ln}
                </text>
              ))}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
