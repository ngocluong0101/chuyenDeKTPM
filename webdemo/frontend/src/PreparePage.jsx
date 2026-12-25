import { useEffect, useRef, useState } from 'react';
import * as api from './api';
import FlowChart from './FlowChart.jsx';
import { srcText } from './planText';

const clone = (o) => JSON.parse(JSON.stringify(o));
const TOOL_LABEL = {
  identify_service: 'nhận diện', get_pool_metrics: 'đo pool', list_idle_sessions: 'liệt kê phiên',
  terminate_sessions: 'đóng phiên', increase_pool_size: 'tăng pool', close_incident: 'đóng sự cố', escalate_incident: 'leo thang',
};

function Chain({ tools, other }) {
  return (
    <span className="chain">
      {tools.map((t, i) => (
        <span key={i} className={'chain-i' + (other && other[i] !== t ? ' diff' : '')}>{TOOL_LABEL[t] || t}</span>
      ))}
    </span>
  );
}

export default function PreparePage({ meta, onApprove, onGoIncident }) {
  const [replay, setReplay] = useState(null);
  const [replayErr, setReplayErr] = useState('');
  const [stage, setStage] = useState('intro'); // intro | playing | review
  const [shown, setShown] = useState([]);
  const [plan, setPlan] = useState(null);
  const [orig, setOrig] = useState(null);
  const [source, setSource] = useState('');
  const [errors, setErrors] = useState([]);
  const [opts, setOpts] = useState(null);
  const [dry, setDry] = useState(null);
  const [busy, setBusy] = useState(false);
  const [approved, setApproved] = useState(false);
  const [err, setErr] = useState('');
  const [liveTsg, setLiveTsg] = useState('');
  const [liveLog, setLiveLog] = useState([]);
  const [liveRun, setLiveRun] = useState(false);
  const timers = useRef([]);
  const logRef = useRef(null);

  useEffect(() => {
    api.getReplay().then((r) => { setReplay(r); setLiveTsg(r.tsg); }).catch((e) => setReplayErr(e.message));
    return () => timers.current.forEach(clearTimeout);
  }, []);

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [shown, liveLog]);

  const enterReview = (p, src) => {
    setPlan(clone(p));
    setOrig(clone(p));
    setSource(src);
    setApproved(false);
    setDry(null);
    setStage('review');
  };

  const play = () => {
    timers.current.forEach(clearTimeout);
    setShown([]);
    setStage('playing');
    const factor = Math.max(1, replay.duration_s / 22);
    replay.log.forEach((l) => timers.current.push(setTimeout(() => setShown((s) => [...s, l.text]), (l.t / factor) * 1000)));
    const end = (replay.log.length ? replay.log[replay.log.length - 1].t : 0) / factor * 1000 + 900;
    timers.current.push(setTimeout(() => enterReview(replay.plan, 'Plan do Planner sinh (bản ghi sẵn)'), end));
  };

  const skip = () => {
    timers.current.forEach(clearTimeout);
    setShown(replay.log.map((l) => l.text));
    enterReview(replay.plan, 'Plan do Planner sinh (bản ghi sẵn)');
  };

  // kiểm tra Compiler + chạy thử trên 4 kịch bản mỗi khi Plan thay đổi
  useEffect(() => {
    if (!plan) return undefined;
    setBusy(true);
    const h = setTimeout(async () => {
      try {
        const [c, o, d] = await Promise.all([api.checkPlan(plan), api.planOptions(plan), api.dryRun(plan)]);
        setErrors(c.errors);
        setOpts(o);
        setDry(d.results);
      } catch (e) {
        setErr(e.message);
      } finally {
        setBusy(false);
      }
    }, 350);
    return () => clearTimeout(h);
  }, [plan]);

  const patch = (id, p) => {
    setApproved(false);
    setPlan((cur) => ({ ...cur, approved: false, steps: cur.steps.map((s) => (s.id === id ? { ...s, ...p } : s)) }));
  };

  const undo = () => { setPlan(clone(orig)); setApproved(false); };

  const addCondition = () => {
    setApproved(false);
    setPlan((cur) => {
      const n = Math.max(...cur.steps.map((s) => parseInt(s.id.slice(1), 10) || 0)) + 1;
      const last = cur.steps[cur.steps.length - 1].id;
      const step = {
        id: 's' + n, type: 'condition', description: 'Điều kiện mới (kỹ sư thêm)',
        left: { from: 'step', step: cur.steps[0].id, output: 'db_id' }, op: '>', right: { from: 'const', value: 0 },
        on_true: last, on_false: last,
      };
      return { ...cur, approved: false, steps: [...cur.steps, step] };
    });
  };

  const approve = async () => {
    const mism = dry ? dry.filter((r) => !r.match).length : 0;
    if (mism && !window.confirm(`Chạy thử còn lệch yêu cầu TSG ở ${mism} kịch bản. Vẫn duyệt Plan này?`)) return;
    try {
      const approvedPlan = await api.approvePlan(plan);
      setApproved(true);
      const edited = JSON.stringify(plan.steps) !== JSON.stringify(orig.steps);
      onApprove(approvedPlan, edited ? 'Plan do Planner sinh, kỹ sư đã sửa và duyệt' : 'Plan do Planner sinh, kỹ sư duyệt');
    } catch (e) {
      setErr(e.message);
    }
  };

  const liveGenerate = async () => {
    setLiveLog([]);
    setLiveRun(true);
    setErr('');
    try {
      const { job_id } = await api.generatePlan(liveTsg, 'TSG nhập trên web');
      api.streamJob(job_id, (ev) => {
        if (ev.type === 'log') setLiveLog((l) => [...l, ev.text]);
        else if (ev.type === 'result') {
          setLiveRun(false);
          if (ev.plan) enterReview(ev.plan, 'Plan sinh live bằng Ollama');
          else setErr('Planner không dựng được Plan hợp lệ lần này (model nhỏ không ổn định). Thử lại hoặc dùng bản ghi sẵn.');
        } else {
          setLiveRun(false);
          setErr(ev.text);
        }
      });
    } catch (e) {
      setLiveRun(false);
      setErr(e.message);
    }
  };

  const ids = plan ? plan.steps.map((s) => s.id) : [];
  const stepNo = approved ? 3 : stage === 'review' ? 2 : 1;
  const mism = dry ? dry.filter((r) => !r.match).length : 0;
  const changedIds = plan && orig ? plan.steps.filter((s, i) => JSON.stringify(s) !== JSON.stringify(orig.steps[i])).map((s) => s.id) : [];

  return (
    <div className="page">
      <div className="steps-bar card">
        {['Planner sinh Plan từ TSG', 'Kỹ sư rà soát, sửa và chạy thử', 'Duyệt Plan'].map((t, i) => (
          <div key={t} className={'stp' + (stepNo === i + 1 ? ' on' : stepNo > i + 1 ? ' done' : '')}><span>{i + 1}</span>{t}</div>
        ))}
      </div>
      {err && <div className="banner bad" onClick={() => setErr('')}>{err}</div>}

      <div className="prep-top">
        <div className="card">
          <h3>TSG (đầu vào của Planner)</h3>
          <pre className="tsg">{replay ? replay.tsg : replayErr || 'Đang tải…'}</pre>
        </div>
        <div className="card">
          <h3>Planner (LLM) biến TSG thành Plan</h3>
          {replay && (
            <div className="banner rec">
              <b>GHI SẴN</b> · lần chạy thật của {replay.model} lúc {replay.recorded_at.replace('T', ' ')} · {replay.llm_calls} lần gọi LLM · {replay.duration_s}s
              {stage === 'playing' && ' (phát lại tua nhanh)'}
            </div>
          )}
          <pre className="log" ref={logRef}>{stage === 'intro' ? 'Bấm "Phát lại" để xem Planner làm việc.' : shown.join('\n')}{stage === 'playing' ? '\n▌' : ''}</pre>
          <div className="row">
            <button className="primary" onClick={play} disabled={!replay || stage === 'playing'}>Phát lại lần chạy ghi sẵn</button>
            <button onClick={skip} disabled={!replay || stage === 'review'}>Bỏ qua, xem Plan</button>
          </div>
          <details className="live">
            <summary>Nâng cao: sinh Plan live bằng Ollama (có thể không ổn định)</summary>
            <textarea value={liveTsg} onChange={(e) => setLiveTsg(e.target.value)} rows={7} spellCheck={false} />
            <div className="row">
              <button onClick={liveGenerate} disabled={liveRun || !(meta && meta.ollama) || !liveTsg.trim()}>{liveRun ? 'Planner đang chạy…' : 'Sinh Plan live'}</button>
              {!(meta && meta.ollama) && <span className="muted">Ollama chưa chạy hoặc chưa có model.</span>}
            </div>
            {liveLog.length > 0 && <pre className="log small">{liveLog.join('\n')}</pre>}
          </details>
        </div>
      </div>

      {stage === 'review' && plan && (
        <>
          <p className="muted src-note"><span className="tag sim">{source}</span> Plan này đã <b>qua Plan Compiler</b> chưa chắc đã <b>đúng ý TSG</b>: kỹ sư phải rà soát và chạy thử trước khi duyệt.</p>
          <div className="prep-main">
            <div className="card">
              <h3>Lưu đồ Plan</h3>
              <FlowChart plan={plan} tools={meta ? meta.tools : {}} />
            </div>

            <div className="card">
              <div className="row between">
                <h3>Rà soát và sửa Plan</h3>
                <div className="row" style={{ margin: 0 }}>
                  <button onClick={addCondition}>+ Thêm bước điều kiện</button>
                  <button onClick={undo} disabled={!changedIds.length && plan.steps.length === orig.steps.length}>Hoàn tác mọi chỉnh sửa</button>
                </div>
              </div>
              {replay && replay.presenter_notes && (
                <details className="live">
                  <summary>Gợi ý các chỗ cần sửa (dành cho người trình bày)</summary>
                  <ol>{replay.presenter_notes.map((n, i) => <li key={i}>{n}</li>)}</ol>
                </details>
              )}
              <div className={'banner ' + (errors.length ? 'bad' : 'good')}>
                {errors.length === 0 ? 'Plan Compiler: Plan hợp lệ (đầy đủ và thực thi được).' : (<><b>Plan Compiler phát hiện lỗi:</b><ul>{errors.map((e, i) => <li key={i}>[{e.step || 'Plan'}] {e.msg}</li>)}</ul></>)}
              </div>
              <table className="edit">
                <thead><tr><th>Bước</th><th>Mô tả</th><th>Cấu hình (sửa được)</th></tr></thead>
                <tbody>
                  {plan.steps.map((s) => {
                    const changed = changedIds.includes(s.id);
                    return (
                      <tr key={s.id} className={changed ? 'changed' : ''}>
                        <td><b>{s.id}</b>{changed && <span className="tag proposal">đã sửa</span>}</td>
                        <td>
                          {s.type === 'condition'
                            ? <input type="text" className="desc" value={s.description} onChange={(e) => patch(s.id, { description: e.target.value })} />
                            : s.description}
                        </td>
                        <td>
                          {s.type === 'condition' && (
                            <div className="edit-grid">
                              <select value={srcText(s.left).replace(/^"|"$/g, '')} onChange={(e) => { const [st, ...o] = e.target.value.split('.'); patch(s.id, { left: { from: 'step', step: st, output: o.join('.') } }); }}>
                                {[...new Set([srcText(s.left), ...((opts && opts.refs[s.id]) || [])])].map((r) => <option key={r} value={r}>{r}</option>)}
                              </select>
                              <select value={s.op} onChange={(e) => patch(s.id, { op: e.target.value })}>
                                {(opts ? opts.ops : ['>', '<']).map((o) => <option key={o} value={o}>{o}</option>)}
                              </select>
                              <input type="number" value={s.right && s.right.value} onChange={(e) => patch(s.id, { right: { from: 'const', value: Number(e.target.value) } })} />
                              <label>đúng → <select value={s.on_true || ''} onChange={(e) => patch(s.id, { on_true: e.target.value })}>{ids.map((i) => <option key={i} value={i}>{i}</option>)}</select></label>
                              <label>sai → <select value={s.on_false || ''} onChange={(e) => patch(s.id, { on_false: e.target.value })}>{ids.map((i) => <option key={i} value={i}>{i}</option>)}</select></label>
                            </div>
                          )}
                          {s.type === 'action' && (
                            <div className="edit-grid">
                              <code>{s.tool}({Object.entries(s.inputs || {}).map(([p, v]) => `${p}=${srcText(v)}`).join(', ')})</code>
                              {Object.entries(s.inputs || {}).filter(([, v]) => v.from === 'const' && typeof v.value === 'string').map(([p, v]) => (
                                <label key={p} className="wide">{p}: <input type="text" value={v.value} onChange={(e) => patch(s.id, { inputs: { ...s.inputs, [p]: { from: 'const', value: e.target.value } } })} /></label>
                              ))}
                              <label>tiếp → <select value={s.next || ''} onChange={(e) => patch(s.id, { next: e.target.value || null })}><option value="">KẾT THÚC</option>{ids.map((i) => <option key={i} value={i}>{i}</option>)}</select></label>
                            </div>
                          )}
                          {s.type === 'event' && (
                            <div className="edit-grid">
                              <label>chờ <input type="number" value={s.seconds} onChange={(e) => patch(s.id, { seconds: Number(e.target.value) })} /> giây</label>
                              <label>tiếp → <select value={s.next || ''} onChange={(e) => patch(s.id, { next: e.target.value || null })}><option value="">KẾT THÚC</option>{ids.map((i) => <option key={i} value={i}>{i}</option>)}</select></label>
                            </div>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <p className="muted">Gợi ý: bước điều kiện phải so đúng <i>giá trị đo</i>, đúng <i>toán tử và ngưỡng</i>, và hai nhánh phải dẫn tới đúng việc mà TSG nêu.</p>
            </div>
          </div>

          <div className="card">
            <div className="row between"><h3>Chạy thử Plan trên 4 kịch bản (hộp cát, trước khi duyệt)</h3>{busy && <span className="muted">đang chạy thử…</span>}</div>
            <table className="dry">
              <thead><tr><th>Kịch bản</th><th>TSG yêu cầu</th><th>Plan này chạy ra</th><th>Pool cuối</th><th>Kết quả</th></tr></thead>
              <tbody>
                {(dry || []).map((r) => (
                  <tr key={r.scenario} className={r.match ? 'okrow' : 'badrow'}>
                    <td><b>{r.scenario}</b><div className="muted small">{r.desc}</div></td>
                    <td><Chain tools={r.expect_tools} /></td>
                    <td>{r.error ? <span className="badtxt">{r.error}</span> : <Chain tools={r.tools} other={r.expect_tools} />}</td>
                    <td>{r.pool != null ? r.pool + '%' : '—'}</td>
                    <td>{r.match ? <span className="ok">khớp</span> : <span className="badtxt">LỆCH</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {dry && <p className="muted">{mism === 0 ? 'Cả 4 kịch bản đều chạy đúng yêu cầu của TSG.' : `${mism}/4 kịch bản lệch yêu cầu của TSG: hãy sửa Plan ở bảng bên trên (các bước tô đậm màu là chỗ khác biệt).`}</p>}
          </div>

          <div className="card approve-bar">
            {approved ? (
              <>
                <span className="chip good">Plan đã được duyệt và dùng cho màn Sự cố</span>
                <button className="primary" onClick={onGoIncident}>Sang màn Sự cố</button>
              </>
            ) : (
              <>
                <button className="primary big" onClick={approve} disabled={errors.length > 0 || busy}>Duyệt Plan này</button>
                <span className="muted">{errors.length ? 'Plan còn lỗi Compiler nên chưa thể duyệt.' : mism ? `Cảnh báo: còn ${mism} kịch bản lệch TSG.` : 'Plan sẵn sàng để duyệt.'}</span>
              </>
            )}
          </div>
        </>
      )}
    </div>
  );
}
