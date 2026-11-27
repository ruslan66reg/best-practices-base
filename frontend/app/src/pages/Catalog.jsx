import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import MetricList from './MetricList.jsx';

export default function Catalog({ user }) {
  const [items, setItems] = useState([]);
  const [count, setCount] = useState(0);
  const [industries, setIndustries] = useState([]);
  const [tools, setTools] = useState([]);
  const [filters, setFilters] = useState({ q: '', industry: '', tool: '', year: '' });
  const [loading, setLoading] = useState(true);
  const [picked, setPicked] = useState([]);

  useEffect(() => {
    api.industries().then(setIndustries).catch(() => {});
    api.tools().then(setTools).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== ''));
    const t = setTimeout(() => {
      api.list(params)
        .then((d) => { setItems(d.results || []); setCount(d.count ?? 0); })
        .catch(() => setItems([]))
        .finally(() => setLoading(false));
    }, 250);
    return () => clearTimeout(t);
  }, [filters]);

  const canExport = user && (user.role === 'author' || user.role === 'admin');
  const toggle = (id) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]));

  async function exportPortfolio() {
    const res = await api.portfolio(picked.length ? picked : items.map((i) => i.id));
    if (!res.ok) { alert('Не удалось сформировать файл'); return; }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = 'Портфель_практик.pptx'; a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <>
      <h1>Каталог практик</h1>
      <p className="sub">Проверенные решения предприятия. Гость видит результат и показатели, партнёр — мероприятия и файлы.</p>

      <div className="filters">
        <input placeholder="Поиск: название, процесс, инструмент…" value={filters.q}
               onChange={(e) => setFilters({ ...filters, q: e.target.value })} />
        <select value={filters.industry} onChange={(e) => setFilters({ ...filters, industry: e.target.value })}>
          <option value="">Все отрасли</option>
          {industries.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
        </select>
        <select value={filters.tool} onChange={(e) => setFilters({ ...filters, tool: e.target.value })}>
          <option value="">Все инструменты</option>
          {tools.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
        </select>
        <input placeholder="Год" value={filters.year}
               onChange={(e) => setFilters({ ...filters, year: e.target.value.replace(/\D/g, '') })} />
        <button className="ghost" onClick={() => setFilters({ q: '', industry: '', tool: '', year: '' })}>Сбросить</button>
      </div>

      <div className="row" style={{ marginBottom: 14 }}>
        <span className="sub" style={{ margin: 0 }}>{loading ? 'Загрузка…' : `Найдено: ${count}`}</span>
        {canExport && items.length > 0 && (
          <button className="primary" style={{ marginLeft: 'auto' }} onClick={exportPortfolio}>
            Портфель → PPTX {picked.length ? `(${picked.length})` : '(все)'}
          </button>
        )}
      </div>

      {!loading && items.length === 0 && (
        <div className="locked">Ничего не найдено. Попробуйте изменить запрос или сбросить фильтры.</div>
      )}

      <div className="grid">
        {items.map((p) => (
          <article className="card" key={p.id}>
            <h3><Link to={`/practice/${p.id}`}>{p.title}</Link></h3>
            <div>
              <span className="tag">{p.industry?.name || p.industry}</span>
              {p.year && <span className="tag">{p.year}</span>}
              {p.confidential && <span className="tag">конфиденциально</span>}
            </div>
            <p style={{ fontSize: 14, color: 'var(--muted)', margin: '6px 0 12px' }}>{p.flow}</p>
            <MetricList metrics={p.metrics} compact />
            {canExport && (
              <label className="row" style={{ marginTop: 12, fontSize: 13 }}>
                <input type="checkbox" style={{ width: 'auto' }} checked={picked.includes(p.id)} onChange={() => toggle(p.id)} />
                <span>в портфель</span>
              </label>
            )}
          </article>
        ))}
      </div>
    </>
  );
}
