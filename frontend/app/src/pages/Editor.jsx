import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { api } from '../api.js';
import { fmtNum, fmtPct } from './MetricList.jsx';

const emptyMetric = () => ({ name: '', unit: '', before: '', after: '', direction: 'up', is_key: false, calc: null });

export default function Editor() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [industries, setIndustries] = useState([]);
  const [processes, setProcesses] = useState([]);
  const [form, setForm] = useState({
    title: '', industry: '', process: '', flow: '', company: '', year: '',
    confidential: false, result: '', activities: [''], metrics: [emptyMetric()],
  });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [files, setFiles] = useState([]);
  const [image, setImage] = useState(null);
  const [uploading, setUploading] = useState('');

  useEffect(() => {
    api.industries().then(setIndustries).catch(() => {});
    api.processes().then(setProcesses).catch(() => {});
  }, []);

  useEffect(() => {
    if (!id) return;
    api.get(id).then((p) => setForm({
      title: p.title || '',
      industry: p.industry?.id || p.industry || '',
      process: p.process?.id || p.process || '',
      flow: p.flow || '', company: p.company || '', year: p.year || '',
      confidential: !!p.confidential, result: p.result || '',
      activities: (p.activities || []).map((a) => a.text || a).concat(''),
      metrics: (p.metrics || []).map((m) => ({ ...m, calc: { pct: m.pct, multiplier: m.multiplier, verdict: m.verdict, warning: m.warning } })),
    })).catch(() => setError('Не удалось загрузить карточку'));
    api.get(id).then((p) => { setFiles(p.attachments || []); setImage(p.image || null); }).catch(() => {});
  }, [id]);

  const setMetric = (i, patch) =>
    setForm((f) => ({ ...f, metrics: f.metrics.map((m, j) => (j === i ? { ...m, ...patch } : m)) }));

  // живой расчёт: та же формула, что при сохранении, считает сервер
  async function recalc(i, metric) {
    if (metric.before === '' || metric.after === '') { setMetric(i, { calc: null }); return; }
    try {
      const r = await api.calc(metric.before, metric.after, metric.direction);
      setMetric(i, { calc: r });
    } catch { setMetric(i, { calc: null }); }
  }

  async function save(sendToReview) {
    setBusy(true); setError('');
    const payload = {
      title: form.title,
      industry: form.industry || null,
      process: form.process || null,
      flow: form.flow,
      company: form.company,
      confidential: form.confidential,
      year: form.year ? Number(form.year) : null,
      result: form.result,
      activities: form.activities.filter((a) => a.trim()),
      metrics: form.metrics
        .filter((m) => m.name && m.before !== '' && m.after !== '')
        .map((m) => ({ name: m.name, unit: m.unit, before: m.before, after: m.after, direction: m.direction, is_key: m.is_key })),
    };
    try {
      const saved = id ? await api.update(id, payload) : await api.create(payload);
      if (sendToReview) await api.submit(saved.id);
      navigate('/my');
    } catch (e) {
      setError(describe(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1>{id ? 'Редактирование карточки' : 'Новая карточка'}</h1>
      <p className="sub">Вводите только «было» и «стало» — процент, множитель и цвет считает система по смыслу показателя.</p>

      <div style={{ maxWidth: 760 }}>
        <div className="field">
          <label>Название практики *</label>
          <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
        </div>
        <div className="row">
          <div className="field" style={{ flex: 1 }}>
            <label>Отрасль *</label>
            <select value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })}>
              <option value="">— выберите —</option>
              {industries.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
            </select>
          </div>
          <div className="field" style={{ flex: 1 }}>
            <label>Процесс</label>
            <select value={form.process} onChange={(e) => setForm({ ...form, process: e.target.value })}>
              <option value="">— выберите —</option>
              {processes.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </div>
          <div className="field" style={{ width: 120 }}>
            <label>Год</label>
            <input value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value.replace(/\D/g, '') })} />
          </div>
        </div>
        <div className="field">
          <label>Пилотный поток *</label>
          <input value={form.flow} onChange={(e) => setForm({ ...form, flow: e.target.value })} />
        </div>
        <div className="row">
          <div className="field" style={{ flex: 1 }}>
            <label>Предприятие</label>
            <input value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })}
                   disabled={form.confidential} />
          </div>
          <label className="row" style={{ marginBottom: 14 }}>
            <input type="checkbox" style={{ width: 'auto' }} checked={form.confidential}
                   onChange={(e) => setForm({ ...form, confidential: e.target.checked })} />
            <span>Конфиденциально (скрыть предприятие и фото)</span>
          </label>
        </div>
        <div className="field">
          <label>Основной результат *</label>
          <textarea rows={3} value={form.result} onChange={(e) => setForm({ ...form, result: e.target.value })} />
        </div>

        <h2>Показатели</h2>
        {form.metrics.map((m, i) => (
          <div className="card" key={i} style={{ marginBottom: 12 }}>
            <div className="row">
              <div className="field" style={{ flex: 2 }}>
                <label>Показатель</label>
                <input value={m.name} onChange={(e) => setMetric(i, { name: e.target.value })} />
              </div>
              <div className="field" style={{ flex: 1 }}>
                <label>Единица</label>
                <input value={m.unit} onChange={(e) => setMetric(i, { unit: e.target.value })} />
              </div>
            </div>
            <div className="row">
              <div className="field" style={{ width: 120 }}>
                <label>Было</label>
                <input value={m.before} onChange={(e) => setMetric(i, { before: e.target.value })}
                       onBlur={() => recalc(i, { ...m, before: m.before })} />
              </div>
              <div className="field" style={{ width: 120 }}>
                <label>Стало</label>
                <input value={m.after} onChange={(e) => setMetric(i, { after: e.target.value })}
                       onBlur={() => recalc(i, { ...m, after: m.after })} />
              </div>
              <div className="field" style={{ flex: 1 }}>
                <label>Что лучше</label>
                <select value={m.direction}
                        onChange={(e) => { setMetric(i, { direction: e.target.value }); recalc(i, { ...m, direction: e.target.value }); }}>
                  <option value="up">больше — лучше</option>
                  <option value="down">меньше — лучше</option>
                </select>
              </div>
              <label className="row" style={{ marginBottom: 14 }}>
                <input type="checkbox" style={{ width: 'auto' }} checked={m.is_key}
                       onChange={(e) => setMetric(i, { is_key: e.target.checked })} />
                <span>ключевой</span>
              </label>
            </div>
            {m.calc && (
              <div className="note">
                Изменение: <b className={m.calc.verdict}>{fmtPct(m.calc.pct)}</b>
                {m.calc.multiplier && <> · множитель <b>×{fmtNum(m.calc.multiplier)}</b></>}
                {m.calc.warning && <div className="warn">⚠ {m.calc.warning}</div>}
              </div>
            )}
          </div>
        ))}
        <button className="ghost" onClick={() => setForm({ ...form, metrics: [...form.metrics, emptyMetric()] })}
                disabled={form.metrics.length >= 6}>+ Показатель</button>

        {id ? (
          <>
            <h2>Фотография и материалы</h2>
            <div className="field">
              <label>Фотография (необязательна — у закрытых предприятий её может не быть)</label>
              <input type="file" accept="image/*" onChange={async (e) => {
                const f = e.target.files?.[0]; if (!f) return;
                setUploading('Загружаем фотографию…');
                try { const saved = await api.uploadImage(id, f); setImage(saved.image || null); }
                catch (err) { setError(describe(err)); }
                finally { setUploading(''); e.target.value = ''; }
              }} />
            </div>
            {image && <p className="sub">Загружена: <a href={image} target="_blank" rel="noreferrer">посмотреть</a></p>}
            <div className="field">
              <label>Файлы (до 20 МБ, видны партнёрам)</label>
              <input type="file" onChange={async (e) => {
                const f = e.target.files?.[0]; if (!f) return;
                setUploading('Загружаем файл…');
                try { const saved = await api.uploadAttachment(id, f); setFiles((list) => [...list, saved]); }
                catch (err) { setError(describe(err)); }
                finally { setUploading(''); e.target.value = ''; }
              }} />
            </div>
            {uploading && <p className="sub">{uploading}</p>}
            {files.length > 0 && (
              <ul>{files.map((f) => <li key={f.id}>{f.name || f.file_name}</li>)}</ul>
            )}
          </>
        ) : (
          <div className="note" style={{ marginTop: 20 }}>
            Фотографию и файлы можно приложить после того, как карточка сохранена черновиком.
          </div>
        )}

        <h2>Мероприятия</h2>
        {form.activities.map((a, i) => (
          <div className="field" key={i}>
            <input value={a} placeholder={`Мероприятие ${i + 1}`}
                   onChange={(e) => {
                     const next = form.activities.map((x, j) => (j === i ? e.target.value : x));
                     if (i === form.activities.length - 1 && e.target.value) next.push('');
                     setForm({ ...form, activities: next });
                   }} />
          </div>
        ))}

        {error && <p className="err">{error}</p>}
        <div className="row" style={{ marginTop: 18 }}>
          <button onClick={() => save(false)} disabled={busy}>Сохранить черновик</button>
          <button className="primary" onClick={() => save(true)} disabled={busy}>Отправить на модерацию</button>
        </div>
      </div>
    </>
  );
}

function describe(e) {
  if (!e.data) return e.message || 'Ошибка сохранения';
  if (typeof e.data === 'string') return e.data;
  if (e.data.detail) return e.data.detail;
  return Object.entries(e.data).map(([k, v]) => `${k}: ${[].concat(v).join(', ')}`).join('; ');
}
