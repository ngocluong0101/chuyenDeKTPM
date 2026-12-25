import { useCallback, useEffect, useRef, useState } from 'react';
import * as api from './api';
import FlowChart from './FlowChart.jsx';
import MetricCard from './MetricCard.jsx';

const T_STEP = 10; // giây giả lập giữa hai điểm khi chưa có sự cố
const RAMP_POINTS = 7;

const levelUsage = (v) => (v >= 90 ? 'bad' : v >= 70 ? 'warn' : 'good');
const levelLatency = (v) => (v >= 1000 ? 'bad' : v >= 500 ? 'warn' : 'good');
const levelError = (v) => (v >= 5 ? 'bad' : v >= 1 ? 'warn' : 'good');
const worst = (...ls) => (ls.includes('bad') ? 'bad' : ls.includes('warn') ? 'warn' : 'good');

const jitter = (seed) => {
  const x = Math.sin(seed * 12.9898) * 43758.5453;
  return x - Math.floor(x) - 0.5;
};
const baselinePoint = (t, i) => ({
  t, usage: 34 + jitter(i) * 6, latency: 120 + jitter(i + 99) * 30, error: Math.max(0.05, 0.2 + jitter(i + 7) * 0.2),
});

// Cùng công thức với SimEnv.snapshot() trong demo/env.py: độ trễ và lỗi chỉ tăng vọt khi pool gần đầy
const modelLatency = (usagePct) => { const u = usagePct / 100; return 120 + 40 * u + 3000 * Math.max(0, (u - 0.7) / 0.3) ** 2; };
const modelError = (usagePct) => { const u = usagePct / 100; return 0.2 + 35 * Math.max(0, (u - 0.85) / 0.15) ** 2; };

const short = (v) => {
  if (Array.isArray(v)) return `[${v.length} phần tử]`;
  if (typeof v === 'string') return v.length > 54 ? v.slice(0, 52) + '…' : v;
  if (v && typeof v === 'object') return JSON.stringify(v);
  return String(v);
};
const kv = (o) => Object.entries(o || {}).map(([k, v]) => `${k}=${short(v)}`).join(', ');

const STATUS = {
  none: ['Chưa có sự cố', 'muted'],
  open: ['Mới mở', 'bad'],
  working: ['Agent đang xử lý', 'warn'],
  confirm: ['Chờ kỹ sư xác nhận', 'warn'],
  mitigated: ['Đã khắc phục tạm', 'good'],
  escalated: ['Đã chuyển kỹ sư (leo thang)', 'warn'],
  halted: ['Dừng: kỹ sư từ chối', 'bad'],
  failed: ['Dừng do lỗi: cần kỹ sư xử lý', 'bad'],
};

function baseline() {
  const pts = [];
  for (let i = 0; i < 20; i++) pts.push(baselinePoint(-(19 - i) * T_STEP, i));
  return pts;
}

export default function IncidentPage({ meta, plan, planLabel, onGoPrepare }) {
  const [scenario, setScenario] = useState('idle');
  const [speed, setSpeed] = useState(1);
  const [gate, setGate] = useState(false);
  const [useLlm, setUseLlm] = useState(false);
  const [phase, setPhase] = useState('idle'); // idle | ramp | running | done
  const [series, setSeries] = useState(baseline);
  const [entries, setEntries] = useState([]);
  const [feed, setFeed] = useState([]);
  const [awaiting, setAwaiting] = useState(null);
  const [final, setFinal] = useState(null);
  const [incStatus, setIncStatus] = useState('none');
  const [alerted, setAlerted] = useState(null);
  const [err, setErr] = useState('');
  const [rep, setRep] = useState(null);
  const runId = useRef(null);
  const closeStream = useRef(null);
  const t0 = useRef(0); // thời điểm biểu đồ lúc bắt đầu sự cố
  const feedRef = useRef(null);
  const idCounter = useRef(0);

  const addFeed = useCallback((item) => setFeed((f) => [...f, { id: ++idCounter.current, ...item }]), []);

  // nhịp "đang theo dõi" khi chưa có sự cố
  useEffect(() => {
    if (phase !== 'idle') return undefined;
    const t = setInterval(() => {
      setSeries((s) => {
        const last = s[s.length - 1];
        const next = baselinePoint(last.t + T_STEP, s.length + Math.round(last.t));
        return [...s.slice(-23), next];
      });
    }, 1500);
    return () => clearInterval(t);
  }, [phase]);

  useEffect(() => () => closeStream.current && closeStream.current(), []);

  useEffect(() => {
    if (feedRef.current) feedRef.current.scrollTop = feedRef.current.scrollHeight;
  }, [feed]);

  const scen = meta && meta.scenarios.find((s) => s.id === scenario);

  const reset = () => {
    if (closeStream.current) closeStream.current();
    runId.current = null;
    setPhase('idle');
    setSeries(baseline());
    setEntries([]);
    setFeed([]);
    setAwaiting(null);
    setFinal(null);
    setIncStatus('none');
    setAlerted(null);
    setErr('');
    setRep(null);
  };

  const onEvent = (ev) => {
    if (ev.type === 'start') {
      addFeed({ kind: 'info', title: 'Agent nhận sự cố INC-1042', detail: `Tìm TSG khớp: "Xử lý nghẽn Database Connection Pool". Dùng Plan đã duyệt: ${planLabel}.` });
      setIncStatus('working');
    } else if (ev.type === 'step') {
      const e = ev.entry;
      setEntries((x) => [...x, e]);
      const snap = ev.snapshot;
      setSeries((s) => [...s, { t: t0.current + RAMP_POINTS * T_STEP + snap.t, usage: snap.usage_pct, latency: snap.latency_ms, error: snap.error_pct }]);
      addFeed({ kind: 'step', e });
    } else if (ev.type === 'await_confirm') {
      setAwaiting(ev);
      setIncStatus('confirm');
      addFeed({ kind: 'confirm', ev });
    } else if (ev.type === 'end') {
      setAwaiting(null);
      setFinal(ev);
      setPhase('done');
      const last = ev.status.startsWith('halted') ? 'halted' : ev.status === 'completed' ? null : 'failed';
      setIncStatus((cur) => last || (cur === 'escalated' ? 'escalated' : cur === 'mitigated' ? 'mitigated' : 'working'));
      addFeed({ kind: 'end', ev });
    } else if (ev.type === 'error') {
      setErr(ev.text);
      setPhase('done');
      setIncStatus('failed');
    }
  };

  // cập nhật trạng thái sự cố theo bước đã chạy
  useEffect(() => {
    if (!entries.length) return;
    const last = entries[entries.length - 1];
    if (last.type === 'action' && last.tool === 'close_incident') setIncStatus('mitigated');
    if (last.type === 'action' && last.tool === 'escalate_incident') setIncStatus('escalated');
  }, [entries]);

  const startRun = async () => {
    try {
      const { run_id } = await api.startIncident({ plan, scenario, use_llm: useLlm, gate, speed });
      runId.current = run_id;
      setPhase('running');
      closeStream.current = api.streamIncident(run_id, onEvent);
    } catch (e) {
      setErr(e.message);
      setPhase('done');
    }
  };

  const trigger = () => {
    reset();
    setTimeout(() => {
      setPhase('ramp');
      setIncStatus('open');
      const from = baselinePoint(0, 19);
      const tgt = scen.initial;
      t0.current = from.t;
      addFeed({ kind: 'info', title: 'Giám sát: chỉ số bắt đầu xấu đi', detail: `Kịch bản "${scenario}": ${scen.desc}` });
      let i = 0;
      const tick = setInterval(() => {
        i += 1;
        const k = i / RAMP_POINTS;
        const e = k * k * (3 - 2 * k);
        const usage = from.usage + (tgt.usage_pct - from.usage) * e;
        // phần "nguyên nhân khác" (vd. kịch bản healthy) = chênh lệch giữa chỉ số đích và công thức theo pool
        const extraLat = tgt.latency_ms - modelLatency(tgt.usage_pct);
        const extraErr = tgt.error_pct - modelError(tgt.usage_pct);
        const p = {
          t: from.t + i * T_STEP,
          usage,
          latency: modelLatency(usage) + (from.latency - modelLatency(from.usage)) * (1 - e) + extraLat * e,
          error: Math.max(0.05, modelError(usage) + (from.error - modelError(from.usage)) * (1 - e) + extraErr * e),
        };
        setSeries((s) => [...s, p]);
        setAlerted((a) => {
          if (a) return a;
          if (p.usage >= 90) {
            addFeed({ kind: 'alert', title: 'CẢNH BÁO: pool kết nối vượt 90%', detail: 'Quy tắc giám sát tạo sự cố INC-1042 (Sev2) cho payment-service.' });
            return 'usage';
          }
          if (p.error >= 5) {
            addFeed({ kind: 'alert', title: 'CẢNH BÁO: tỉ lệ lỗi vượt 5%', detail: 'Quy tắc giám sát tạo sự cố INC-1042 (Sev2) cho payment-service.' });
            return 'error';
          }
          return a;
        });
        if (i >= RAMP_POINTS) {
          clearInterval(tick);
          setTimeout(startRun, 1100);
        }
      }, 520);
    }, 50);
  };

  const confirm = async (approve) => {
    setAwaiting(null);
    setIncStatus('working');
    setFeed((f) => f.map((x) => (x.kind === 'confirm' && !x.answered ? { ...x, answered: approve ? 'yes' : 'no' } : x)));
    try {
      await api.confirmIncident(runId.current, approve);
    } catch (e) {
      setErr(e.message);
    }
  };

  const repeat = () => {
    setRep({ loading: true });
    api.repeatPlan(plan, scenario, false, 10).then(setRep).catch((e) => setRep({ error: e.message }));
  };

  const tMin = series[0].t;
  const tMax = Math.max(series[series.length - 1].t, tMin + 120);
  const pts = (k) => series.map((p) => ({ t: p.t, v: p[k] }));
  const lastP = series[series.length - 1];
  const health = worst(levelUsage(lastP.usage), levelLatency(lastP.latency), levelError(lastP.error));
  const running = phase === 'ramp' || phase === 'running';
  const [stText, stCls] = STATUS[incStatus];

  return (
    <div className="page">
      <div className="toolbar card">
        <div className="seg" role="group" aria-label="Kịch bản">
          {(meta ? meta.scenarios : []).map((s) => (
            <button key={s.id} className={scenario === s.id ? 'sel' : ''} disabled={running} onClick={() => { setScenario(s.id); if (phase === 'done') reset(); }} title={s.desc}>
              {s.id}
            </button>
          ))}
        </div>
        <label className="opt">Tốc độ
          <select value={speed} onChange={(e) => setSpeed(+e.target.value)} disabled={running}>
            <option value={0.5}>x0,5</option><option value={1}>x1</option><option value={2}>x2</option><option value={4}>x4</option>
          </select>
        </label>
        <label className="opt"><input type="checkbox" checked={gate} onChange={(e) => setGate(e.target.checked)} disabled={running} /> Kỹ sư xác nhận bước rủi ro cao</label>
        <label className="opt" title="Cần Ollama; mặc định dùng luật để demo không phụ thuộc mô hình">
          <input type="checkbox" checked={useLlm} onChange={(e) => setUseLlm(e.target.checked)} disabled={running || !(meta && meta.ollama)} /> Nhận diện dịch vụ bằng LLM
        </label>
        <span className="grow" />
        {phase === 'idle' && <button className="primary big danger" onClick={trigger} disabled={!plan || !meta}>Gây sự cố</button>}
        {running && <button className="big" disabled>Đang diễn ra…</button>}
        {phase === 'done' && (<><button onClick={reset}>Đặt lại</button><button className="primary big danger" onClick={trigger}>Gây sự cố lại</button></>)}
      </div>
      {scen && <p className="muted scen-desc">Kịch bản <b>{scenario}</b>: {scen.desc}. <span className="tag sim">MÔ PHỎNG</span> {gate && <span className="tag proposal">Chốt xác nhận: đề xuất của báo cáo (mục 5.3)</span>}</p>}
      {err && <div className="banner bad" onClick={() => setErr('')}>{err}</div>}

      <div className="incident-grid">
        <div className="col-left">
          <div className={'card status-card lvl-' + health}>
            <div className="svc">
              <span className="dot" />
              <div>
                <div className="svc-name">payment-service</div>
                <div className="svc-state">{health === 'good' ? 'Hoạt động bình thường' : health === 'warn' ? 'Có dấu hiệu bất thường' : 'Suy giảm nghiêm trọng'}</div>
              </div>
            </div>
          </div>

          <MetricCard title="Mức dùng pool kết nối" unit="%" points={pts('usage')} domain={[tMin, tMax]} yMax={100} level={levelUsage} threshold={90} decimals={1} hint="Ngưỡng cảnh báo 90%" />
          <MetricCard title="Độ trễ phản hồi" unit=" ms" points={pts('latency')} domain={[tMin, tMax]} yMax={3000} level={levelLatency} threshold={1000} />
          <MetricCard title="Tỉ lệ lỗi / timeout" unit="%" points={pts('error')} domain={[tMin, tMax]} yMax={25} level={levelError} threshold={5} decimals={1} />
          <div className="axis-note">Trục thời gian: giây giả lập (bước "chờ 5 phút" được tua nhanh)</div>

          <div className="card incident-card">
            <div className="inc-top"><b>INC-1042</b><span className="tag sev">Sev2</span><span className={'pill ' + stCls}>{stText}</span></div>
            <div className="muted">{meta ? meta.incident.title : ''}</div>
            <div className="plan-ref">Plan dùng để xử lý: <b>{planLabel}</b>{' '}<button className="link" onClick={onGoPrepare}>xem / sửa Plan</button></div>
          </div>
        </div>

        <div className="col-right">
          <div className="card flow-card">
            <h3>Plan đang được Executor chạy</h3>
            {plan && <FlowChart plan={plan} trace={entries} upto={entries.length} tools={meta ? meta.tools : {}} />}
          </div>

          <div className="card feed-card">
            <h3>Nhật ký Agent theo thời gian thực</h3>
            <div className="feed" ref={feedRef}>
              {feed.length === 0 && <p className="muted">Bấm <b>Gây sự cố</b>: chỉ số sẽ xấu đi, cảnh báo nổ rồi Agent tự bắt đầu xử lý theo Plan đã duyệt.</p>}
              {feed.map((f) => <FeedItem key={f.id} f={f} onConfirm={confirm} awaiting={awaiting} />)}
            </div>
          </div>

          {final && (
            <div className="card summary-card">
              <h3>Kết quả</h3>
              <div className="sum-grid">
                <div><span className="muted">Trạng thái</span><b className={final.status === 'completed' ? 'ok' : 'badtxt'}>{final.status}</b></div>
                <div><span className="muted">Pool cuối</span><b>{final.snapshot.active}/{final.snapshot.max} ({final.snapshot.usage_pct}%)</b></div>
                <div><span className="muted">Độ trễ cuối</span><b>{final.snapshot.latency_ms} ms</b></div>
                <div><span className="muted">Lần Executor gọi LLM</span><b>{final.llm_calls}</b></div>
              </div>
              <pre className="audit">{final.audit.length ? final.audit.join('\n') : '(không có hành động nào)'}</pre>
              <p className="muted note">LLexus chỉ <b>khắc phục tạm</b> theo Plan đã duyệt; tìm nguyên nhân gốc (RCA) là quy trình riêng sau sự cố, chuyển cho kỹ sư/đội DBA.</p>
              {final.status === 'completed' && (
                <div className="row">
                  <button onClick={repeat} disabled={rep && rep.loading}>Chạy lại 10 lần (kiểm tra tính xác định)</button>
                  {rep && !rep.loading && !rep.error && <span className={rep.same === rep.n ? 'ok' : 'badtxt'}>{rep.same}/{rep.n} lần cho cùng đường đi: {rep.path.join(' → ')}</span>}
                  {rep && rep.error && <span className="badtxt">{rep.error}</span>}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function FeedItem({ f, onConfirm, awaiting }) {
  if (f.kind === 'alert') return (<div className="feed-item alert"><div className="fi-title">{f.title}</div><div className="muted">{f.detail}</div></div>);
  if (f.kind === 'info') return (<div className="feed-item info"><div className="fi-title">{f.title}</div><div className="muted">{f.detail}</div></div>);
  if (f.kind === 'confirm') {
    const open = awaiting && awaiting.step === f.ev.step && !f.answered;
    return (
      <div className={'feed-item confirm' + (open ? ' open' : '')}>
        <div className="fi-title">Bước rủi ro cao cần kỹ sư xác nhận</div>
        <div><span className="chip tool">{f.ev.tool}</span> {f.ev.description}</div>
        <div className="muted mono">{kv(f.ev.args)}</div>
        {open && (<div className="row"><button className="primary" onClick={() => onConfirm(true)}>Xác nhận chạy</button><button className="danger-outline" onClick={() => onConfirm(false)}>Từ chối</button></div>)}
        {f.answered === 'yes' && <div className="ok">Kỹ sư đã xác nhận.</div>}
        {f.answered === 'no' && <div className="badtxt">Kỹ sư đã từ chối, Executor dừng.</div>}
      </div>
    );
  }
  if (f.kind === 'end') return (<div className="feed-item end"><div className="fi-title">Executor kết thúc: {f.ev.status}</div></div>);
  const e = f.e;
  return (
    <div className={'feed-item step ' + e.type + (e.risk === 'high' ? ' risk' : '')}>
      <div className="fi-top"><span className="fi-time">t+{e.t}s</span><span className="fi-id">{e.id}</span><span className="fi-title">{e.description}</span></div>
      {e.type === 'action' && (<>
        <div className="chips"><span className="chip tool">{e.tool}</span><span className="chip kind">{e.kind}</span>{e.risk === 'high' && <span className="chip risk">rủi ro cao</span>}</div>
        <div className="muted mono">vào: {kv(e.inputs)}</div>
        {e.skipped ? <div className="badtxt">{e.skipped}</div> : <div className="mono out">ra: {kv(e.outputs)}</div>}
      </>)}
      {e.type === 'condition' && (<div className="mono out">{e.expr} → <b className={e.result ? 'ok' : 'warntxt'}>{e.result ? 'ĐÚNG' : 'SAI'}</b> · rẽ nhánh sang {e.next}</div>)}
      {e.type === 'event' && <div className="mono out">chờ {e.waited}s (đồng hồ giả lập, đã tua nhanh)</div>}
      {e.error && <div className="badtxt">{e.error}</div>}
    </div>
  );
}
