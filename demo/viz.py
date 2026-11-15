"""Xuất một file HTML độc lập: lưu đồ Plan + dòng thời gian Executor chạy từng bước (không phụ thuộc thư viện ngoài)."""
import json

from env import INCIDENT, SCENARIOS

TEMPLATE = r"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Demo Planner/Executor</title>
<style>
:root{--bg:#f6f4ef;--card:#fff;--ink:#1c2430;--mute:#667085;--line:#cfd4dc;--action:#dbeafe;--action-b:#3b82f6;
--cond:#fef3c7;--cond-b:#d97706;--event:#ede9fe;--event-b:#7c3aed;--risk:#dc2626;--taken:#16a34a;--cur:#f97316;--visit:#e7f6ea}
@media (prefers-color-scheme:dark){:root{--bg:#11161d;--card:#1a212b;--ink:#e6e9ee;--mute:#9aa4b2;--line:#364152;
--action:#1e3a5f;--action-b:#60a5fa;--cond:#4a3a12;--cond-b:#f59e0b;--event:#35295e;--event-b:#a78bfa;--taken:#4ade80;--visit:#173424}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif}
header{padding:16px 20px;border-bottom:1px solid var(--line)}h1{margin:0 0 4px;font-size:20px}
.sub{color:var(--mute);font-size:14px}
main{display:grid;grid-template-columns:minmax(0,1fr) 380px;gap:16px;padding:16px 20px}
@media(max-width:1000px){main{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
.ctrl{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:10px}
button{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);cursor:pointer}
button:hover{border-color:var(--action-b)}input[type=range]{flex:1;min-width:120px}
#wrap{overflow:auto;max-height:78vh}svg text{font:12px system-ui,sans-serif;fill:var(--ink)}
.node rect,.node polygon{stroke-width:1.6}.node.action rect{fill:var(--action);stroke:var(--action-b)}
.node.event rect{fill:var(--event);stroke:var(--event-b);stroke-dasharray:5 3}.node.condition polygon{fill:var(--cond);stroke:var(--cond-b)}
.node.risk rect{stroke:var(--risk);stroke-width:2.6}.node.visited rect,.node.visited polygon{fill:var(--visit)}
.node.current rect,.node.current polygon{stroke:var(--cur);stroke-width:4}
.node .id{font-weight:700;fill:var(--mute)}.edge{fill:none;stroke:var(--line);stroke-width:1.6}
.edge.taken{stroke:var(--taken);stroke-width:3}.elabel{fill:var(--mute)!important;font-size:11px!important}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--mute);margin-top:8px}
.legend i{display:inline-block;width:14px;height:14px;border-radius:3px;vertical-align:-2px;margin-right:4px;border:2px solid}
ol{margin:0;padding-left:0;list-style:none}li.t{padding:6px 8px;border-radius:8px;border:1px solid transparent;cursor:pointer;font-size:14px}
li.t.on{border-color:var(--cur);background:var(--visit)}li.t.future{opacity:.35}.badge{font-size:11px;color:var(--mute)}
pre{white-space:pre-wrap;word-break:break-word;font:12px/1.5 ui-monospace,Consolas,monospace;margin:6px 0 0}
h3{margin:14px 0 6px;font-size:15px}.ok{color:var(--taken)}.bad{color:var(--risk)}
</style>
</head>
<body>
<header><h1 id="title"></h1><div class="sub" id="sub"></div></header>
<main>
<section class="card"><div class="ctrl">
<button id="reset">⏮ Về đầu</button><button id="prev">◀ Lùi</button><button id="play">▶ Chạy</button><button id="next">Tiến ▶</button>
<input id="slider" type="range" min="0" value="0"><span id="pos" class="sub"></span></div>
<div id="wrap"><svg id="svg"></svg></div>
<div class="legend"><span><i style="background:var(--action);border-color:var(--action-b)"></i>Hành động</span>
<span><i style="background:var(--cond);border-color:var(--cond-b)"></i>Điều kiện</span>
<span><i style="background:var(--event);border-color:var(--event-b);border-style:dashed"></i>Sự kiện (chờ)</span>
<span><i style="background:transparent;border-color:var(--risk)"></i>Hành động rủi ro cao</span>
<span><i style="background:var(--visit);border-color:var(--cur)"></i>Đã chạy / đang chạy</span></div></section>
<aside class="card"><h3 style="margin-top:0">Các bước Executor đã chạy</h3><ol id="steps"></ol>
<h3>Chi tiết bước đang chọn</h3><pre id="detail">—</pre>
<div id="end" style="display:none"><h3>Nhật ký sự cố (audit)</h3><pre id="audit"></pre><h3>Kết quả</h3><div id="status"></div></div></aside>
</main>
<script>
const D = __DATA__;
const plan = D.plan, trace = D.trace, steps = {};
plan.steps.forEach(s => steps[s.id] = s);
const succ = s => { const r = []; if (s.next) r.push([s.next, '']); if (s.on_true) r.push([s.on_true, 'Có']); if (s.on_false) r.push([s.on_false, 'Không']); return r; };
const state = {}, back = new Set(), order = [];
(function dfs(id){ state[id] = 1; for (const [t] of succ(steps[id])) { if (state[t] === 1) back.add(id + '>' + t); else if (!state[t]) dfs(t); } state[id] = 2; order.push(id); })(plan.start);
order.reverse();
const level = {}; order.forEach(id => level[id] = 0);
order.forEach(id => { for (const [t] of succ(steps[id])) if (!back.has(id + '>' + t)) level[t] = Math.max(level[t], level[id] + 1); });
const byLevel = {}; order.forEach(id => (byLevel[level[id]] = byLevel[level[id]] || []).push(id));
const GAP = 230, LGAP = 112, W = 190, pos = {};
const maxN = Math.max(...Object.values(byLevel).map(a => a.length));
const parents = {}; order.forEach(id => parents[id] = []);
const elab = {};
order.forEach(id => succ(steps[id]).forEach(([t, lab]) => { elab[id + '>' + t] = lab; if (!back.has(id + '>' + t)) parents[t].push(id); }));
function avg(id){ const p = parents[id].filter(x => pos[x]); return p.length ? p.reduce((s, x) => s + pos[x].x + (elab[x + '>' + id] === 'Có' ? -60 : elab[x + '>' + id] === 'Không' ? 60 : 0), 0) / p.length : 0; }
Object.keys(byLevel).map(Number).sort((a, b) => a - b).forEach(L => {
  const arr = byLevel[L];
  if (L > 0) arr.sort((a, b) => avg(a) - avg(b));
  arr.forEach((id, i) => pos[id] = { x: (maxN * GAP) / 2 + (i - (arr.length - 1) / 2) * GAP, y: 50 + L * LGAP });
});
const wrap = (t, n) => { const w = t.split(' '), out = []; let cur = ''; for (const x of w) { if ((cur + ' ' + x).trim().length > n) { out.push(cur); cur = x; } else cur = (cur + ' ' + x).trim(); } if (cur) out.push(cur); return out.slice(0, 3); };
const NS = 'http://www.w3.org/2000/svg';
const svg = document.getElementById('svg');
const H = Math.max(...Object.keys(byLevel).map(Number)) * LGAP + 110;
svg.setAttribute('width', maxN * GAP); svg.setAttribute('height', H); svg.setAttribute('viewBox', `0 0 ${maxN * GAP} ${H}`);
svg.innerHTML = '<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--mute)"/></marker></defs>';
const el = (n, a, p = svg) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); p.appendChild(e); return e; };
const hOf = id => steps[id].type === 'condition' ? 72 : 68;
const edges = [];
order.forEach(id => succ(steps[id]).forEach(([t, lab]) => {
  const s = pos[id], d = pos[t], isBack = back.has(id + '>' + t);
  const off = steps[id].type === 'condition' ? (lab === 'Có' ? -34 : 34) : 0;
  const x1 = s.x + off, y1 = s.y + hOf(id) / 2, x2 = d.x, y2 = d.y - hOf(t) / 2;
  const dp = isBack ? `M${x1} ${y1} C${x1 + 140} ${y1 + 50},${x2 + 160} ${y2 - 50},${x2} ${y2}` : `M${x1} ${y1} C${x1} ${y1 + 38},${x2} ${y2 - 38},${x2} ${y2}`;
  const p = el('path', { d: dp, class: 'edge', 'marker-end': 'url(#ar)', style: 'color:var(--line)' });
  if (lab) { const tx = el('text', { x: x1 + (off < 0 ? -26 : 8), y: y1 + 14, class: 'elabel' }); tx.textContent = lab; }
  edges.push({ from: id, to: t, p });
}));
const nodeEls = {};
order.forEach(id => {
  const s = steps[id], p = pos[id], h = hOf(id);
  const risk = s.type === 'action' && ['terminate_sessions', 'restart_service'].includes(s.tool);
  const g = el('g', { class: 'node ' + s.type + (risk ? ' risk' : ''), transform: `translate(${p.x},${p.y})` });
  if (s.type === 'condition') el('polygon', { points: `${-W / 2 - 16},0 ${-W / 2 + 8},${-h / 2} ${W / 2 - 8},${-h / 2} ${W / 2 + 16},0 ${W / 2 - 8},${h / 2} ${-W / 2 + 8},${h / 2}` }, g);
  else el('rect', { x: -W / 2, y: -h / 2, width: W, height: h, rx: s.type === 'event' ? 22 : 8 }, g);
  const label = s.type === 'event' ? `Chờ ${s.seconds}s` : s.description;
  const lines = wrap(label, 28);
  const t0 = el('text', { x: 0, y: -h / 2 + 15, 'text-anchor': 'middle', class: 'id' }, g); t0.textContent = id + (s.tool && s.type === 'action' ? ' · ' + s.tool : '');
  lines.forEach((ln, i) => { const t = el('text', { x: 0, y: -h / 2 + 31 + i * 14, 'text-anchor': 'middle' }, g); t.textContent = ln; });
  nodeEls[id] = g;
});
document.getElementById('title').textContent = plan.title;
document.getElementById('sub').textContent = `Sự cố ${D.incident.id}: ${D.incident.title} · Kịch bản mô phỏng "${D.scenario}": ${D.scenarioDesc}`;
const slider = document.getElementById('slider'); slider.max = trace.length;
const list = document.getElementById('steps');
trace.forEach((e, i) => { const li = document.createElement('li'); li.className = 't'; li.dataset.i = i + 1;
  li.innerHTML = `<b>${i + 1}. [${e.id}]</b> ${e.description}<div class="badge">${e.type === 'action' ? e.tool + (e.risk === 'high' ? ' · RỦI RO CAO' : '') : e.type === 'condition' ? e.expr + ' → ' + (e.result ? 'ĐÚNG' : 'SAI') : 'chờ ' + e.waited + 's'}</div>`;
  li.onclick = () => show(i + 1); list.appendChild(li); });
let k = 0, timer = null;
function show(n) {
  k = n; slider.value = n;
  const seen = new Set(trace.slice(0, n).map(e => e.id)), cur = n > 0 ? trace[n - 1].id : null;
  for (const id in nodeEls) { nodeEls[id].classList.toggle('visited', seen.has(id)); nodeEls[id].classList.toggle('current', id === cur); }
  const taken = new Set(); for (let i = 0; i < n - 1; i++) taken.add(trace[i].id + '>' + trace[i + 1].id);
  edges.forEach(e => { const on = taken.has(e.from + '>' + e.to); e.p.classList.toggle('taken', on); e.p.style.color = on ? 'var(--taken)' : 'var(--line)'; });
  if (cur) nodeEls[cur].scrollIntoView({ block: 'nearest', inline: 'nearest' });
  [...list.children].forEach((li, i) => { li.classList.toggle('on', i + 1 === n); li.classList.toggle('future', i + 1 > n); });
  document.getElementById('pos').textContent = `${n}/${trace.length} bước`;
  document.getElementById('detail').textContent = n > 0 ? JSON.stringify(trace[n - 1], null, 2) : '—';
  const end = n === trace.length;
  document.getElementById('end').style.display = end ? 'block' : 'none';
  if (end) { document.getElementById('audit').textContent = D.audit.join('\n') || '(không có hành động nào)';
    document.getElementById('status').innerHTML = `<span class="${D.status === 'completed' ? 'ok' : 'bad'}">${D.status}</span>`; }
}
const step = d => show(Math.max(0, Math.min(trace.length, k + d)));
document.getElementById('next').onclick = () => step(1); document.getElementById('prev').onclick = () => step(-1);
document.getElementById('reset').onclick = () => { stop(); show(0); };
slider.oninput = () => show(+slider.value);
function stop() { clearInterval(timer); timer = null; document.getElementById('play').textContent = '▶ Chạy'; }
document.getElementById('play').onclick = () => { if (timer) return stop(); if (k >= trace.length) show(0);
  document.getElementById('play').textContent = '⏸ Dừng';
  timer = setInterval(() => { if (k >= trace.length) return stop(); show(k + 1); }, 900); };
show(0);
</script>
</body>
</html>
"""


def write_html(plan, trace, status, audit, scenario, path):
    data = {
        "plan": plan, "trace": trace, "status": status, "audit": audit, "scenario": scenario,
        "scenarioDesc": SCENARIOS[scenario]["mo_ta"], "incident": INCIDENT,
    }
    html = TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
