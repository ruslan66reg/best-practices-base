import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import MetricList from './MetricList.jsx';

export default function Moderation() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [comment, setComment] = useState({});
  const [error, setError] = useState('');

  const reload = () => {
    setLoading(true);
    api.queue()
      .then((d) => setItems(Array.isArray(d) ? d : d.results || []))
      .catch(() => setError('Не удалось загрузить очередь'))
      .finally(() => setLoading(false));
  };
  useEffect(reload, []);

  async function approve(id) {
    try { await api.approve(id); reload(); }
    catch (e) { alert(e.data?.detail || 'Не удалось опубликовать'); }
  }

  async function sendBack(id) {
    const text = (comment[id] || '').trim();
    if (!text) { alert('Напишите комментарий: без него карточку вернуть нельзя'); return; }
    try { await api.sendBack(id, text); setComment({ ...comment, [id]: '' }); reload(); }
    catch (e) { alert(e.data?.detail || 'Не удалось вернуть карточку'); }
  }

  if (loading) return <p>Загрузка…</p>;
  if (error) return <p className="err">{error}</p>;

  return (
    <>
      <h1>Модерация</h1>
      <p className="sub">Система заранее подсвечивает подозрительные значения: изменение больше 100 %, «было» равно нулю, незаполненные поля.</p>
      {items.length === 0 && <div className="locked">Очередь пуста — все карточки проверены.</div>}

      {items.map((p) => {
        const warnings = (p.metrics || []).filter((m) => m.warning);
        return (
          <article className="card" key={p.id} style={{ marginBottom: 16 }}>
            <h3><Link to={`/practice/${p.id}`}>{p.title}</Link></h3>
            <p className="sub" style={{ margin: '0 0 10px' }}>
              {p.industry?.name || p.industry} · {p.flow} · автор: {p.author?.full_name || p.author || '—'}
            </p>
            {warnings.length > 0 && (
              <div className="note" style={{ background: '#FFF4D6', marginBottom: 12 }}>
                {warnings.map((m, i) => <div className="warn" key={i}>⚠ {m.name}: {m.warning}</div>)}
              </div>
            )}
            <MetricList metrics={p.metrics} />
            <div className="row" style={{ marginTop: 14 }}>
              <input placeholder="Комментарий для возврата на доработку"
                     value={comment[p.id] || ''}
                     onChange={(e) => setComment({ ...comment, [p.id]: e.target.value })}
                     style={{ flex: 1, minWidth: 240 }} />
              <button onClick={() => sendBack(p.id)}>Вернуть на доработку</button>
              <button className="primary" onClick={() => approve(p.id)}>Опубликовать</button>
            </div>
          </article>
        );
      })}
    </>
  );
}
