async function req(path, opts) {
  const r = await fetch(path, opts);
  const data = await r.json().catch(() => null);
  if (!r.ok) {
    const d = data && data.detail;
    if (typeof d === 'string') throw new Error(d);
    const extra = d && d.errors ? ': ' + d.errors.map((e) => e.msg).join('; ') : '';
    throw new Error(((d && d.message) || 'Lỗi từ server') + extra);
  }
  return data;
}

const post = (path, body) =>
  req(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

export const getMeta = () => req('/api/meta');
export const getReplay = () => req('/api/replay');
export const checkPlan = (plan) => post('/api/plan/check', { plan });
export const planOptions = (plan) => post('/api/plan/options', { plan });
export const dryRun = (plan) => post('/api/plan/dryrun', { plan });
export const startIncident = (body) => post('/api/incident/start', body);
export const confirmIncident = (id, approve) => post(`/api/incident/${id}/confirm`, { approve });
export const getTsgPresets = () => req('/api/tsg');
export const getSavedPlan = () => req('/api/plan/saved');
export const generatePlan = (tsg, label) => post('/api/plan/generate', { tsg, label });
export const approvePlan = (plan) => post('/api/plan/approve', { plan });
export const runPlan = (plan, scenario, use_llm) => post('/api/run', { plan, scenario, use_llm });
export const repeatPlan = (plan, scenario, use_llm, n = 10) => post('/api/repeat', { plan, scenario, use_llm, n });

export function streamJob(jobId, onEvent) {
  const es = new EventSource(`/api/plan/stream/${jobId}`);
  let done = false;
  es.onmessage = (e) => {
    const ev = JSON.parse(e.data);
    if (ev.type === 'result' || ev.type === 'error') {
      done = true;
      es.close();
    }
    onEvent(ev);
  };
  es.onerror = () => {
    if (done) return;
    done = true;
    es.close();
    onEvent({ type: 'error', text: 'Mất kết nối tới server' });
  };
  return () => es.close();
}

export function streamIncident(runId, onEvent) {
  const es = new EventSource(`/api/incident/stream/${runId}`);
  let done = false;
  es.onmessage = (e) => {
    const ev = JSON.parse(e.data);
    if (ev.type === 'end' || ev.type === 'error') {
      done = true;
      es.close();
    }
    onEvent(ev);
  };
  es.onerror = () => {
    if (done) return;
    done = true;
    es.close();
    onEvent({ type: 'error', text: 'Mất kết nối tới server' });
  };
  return () => es.close();
}
