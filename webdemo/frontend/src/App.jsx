import { useEffect, useState } from 'react';
import * as api from './api';
import IncidentPage from './IncidentPage.jsx';
import PreparePage from './PreparePage.jsx';

export default function App() {
  const [meta, setMeta] = useState(null);
  const [tab, setTab] = useState('incident');
  const [plan, setPlan] = useState(null);
  const [planLabel, setPlanLabel] = useState('Plan lưu sẵn (đã duyệt)');
  const [err, setErr] = useState('');

  useEffect(() => {
    api.getMeta().then(setMeta).catch((e) => setErr(e.message));
    api.getSavedPlan().then(setPlan).catch((e) => setErr(e.message));
  }, []);

  const onApprove = (p, label) => {
    setPlan(p);
    setPlanLabel(label);
  };

  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <span className="logo">AI</span>
          <div>
            <div className="brand-t">Agent xử lý sự cố phần mềm</div>
            <div className="brand-s">Demo mô phỏng Planner / Executor (lấy cảm hứng từ LLexus)</div>
          </div>
        </div>
        <nav className="tabs">
          <button className={'tab' + (tab === 'incident' ? ' on' : '')} onClick={() => setTab('incident')}>Sự cố xảy ra</button>
          <button className={'tab' + (tab === 'prepare' ? ' on' : '')} onClick={() => setTab('prepare')}>Chuẩn bị: Planner và kỹ sư duyệt</button>
        </nav>
        <div className="chips">
          <span className="chip">Môi trường mô phỏng</span>
          {meta && <span className="chip">Mô hình: {meta.model}</span>}
          {meta && <span className={'chip ' + (meta.ollama ? 'good' : 'bad')}>Ollama: {meta.ollama ? 'sẵn sàng' : 'chưa có model (không bắt buộc)'}</span>}
        </div>
      </header>

      {err && <div className="banner bad" style={{ margin: 16 }}>{err}</div>}

      <main>
        <div hidden={tab !== 'incident'}>
          <IncidentPage meta={meta} plan={plan} planLabel={planLabel} onGoPrepare={() => setTab('prepare')} />
        </div>
        <div hidden={tab !== 'prepare'}>
          <PreparePage meta={meta} onApprove={onApprove} onGoIncident={() => setTab('incident')} />
        </div>
      </main>

      <footer>
        Bản demo mô phỏng đơn giản hóa; không kết nối hệ thống thật. Chỉ số, cảnh báo và đồng hồ là giả lập; kịch bản nghẽn Database Connection Pool là giả định của báo cáo.
      </footer>
    </div>
  );
}
