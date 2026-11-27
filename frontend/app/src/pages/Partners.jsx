import { useEffect, useState } from 'react';
import { api } from '../api.js';

const STATUS = { pending: 'на подтверждении', approved: 'подтверждён', rejected: 'отклонён' };

export default function Partners() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('pending');

  const reload = () => {
    setLoading(true);
    api.partnerRequests(filter)
      .then((d) => setItems(Array.isArray(d) ? d : d.results || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  };
  useEffect(reload, [filter]);

  async function decide(id, approve) {
    try {
      approve ? await api.approvePartner(id) : await api.rejectPartner(id);
      reload();
    } catch (e) {
      alert(e.data?.detail || 'Не удалось изменить заявку');
    }
  }

  return (
    <>
      <h1>Партнёры</h1>
      <p className="sub">Доступ к закрытой части открывается только после подтверждения заявки.</p>
      <div className="row" style={{ marginBottom: 16 }}>
        {['pending', 'approved', 'rejected', ''].map((s) => (
          <button key={s || 'all'} className={filter === s ? 'primary' : 'ghost'} onClick={() => setFilter(s)}>
            {s ? STATUS[s] : 'все'}
          </button>
        ))}
      </div>
      {loading && <p>Загрузка…</p>}
      {!loading && items.length === 0 && <div className="locked">Заявок нет.</div>}
      {items.map((r) => (
        <article className="card" key={r.id} style={{ marginBottom: 12 }}>
          <div className="row">
            <div style={{ flex: 1, minWidth: 260 }}>
              <h3 style={{ marginBottom: 4 }}>{r.organization || '—'}</h3>
              <p className="sub" style={{ margin: 0 }}>
                {r.full_name || '—'} · {r.email}{r.inn ? ` · ИНН ${r.inn}` : ''}
              </p>
            </div>
            <span className={`status ${r.status === 'approved' ? 's-published' : r.status === 'rejected' ? 's-rework' : 's-review'}`}>
              {STATUS[r.status] || r.status}
            </span>
            {r.status === 'pending' && (
              <>
                <button onClick={() => decide(r.id, false)}>Отклонить</button>
                <button className="primary" onClick={() => decide(r.id, true)}>Подтвердить</button>
              </>
            )}
          </div>
        </article>
      ))}
    </>
  );
}
