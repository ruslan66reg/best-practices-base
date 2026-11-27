import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import { statusName } from './PracticeView.jsx';

export default function MyCards() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const reload = () => {
    setLoading(true);
    api.list({ mine: 1 })
      .then((d) => setItems(d.results || []))
      .finally(() => setLoading(false));
  };
  useEffect(reload, []);

  async function send(id) {
    try { await api.submit(id); reload(); }
    catch (e) { alert(e.data?.detail || 'Не удалось отправить на модерацию'); }
  }

  if (loading) return <p>Загрузка…</p>;

  return (
    <>
      <h1>Мои карточки</h1>
      <p className="sub">Черновики и возвращённые на доработку. После проверки администратором карточка попадает в каталог.</p>
      {items.length === 0 && <div className="locked">Пока ничего нет. <Link to="/new">Создать карточку</Link></div>}
      <div className="grid">
        {items.map((p) => (
          <article className="card" key={p.id}>
            <h3><Link to={`/practice/${p.id}`}>{p.title}</Link></h3>
            <p><span className={`status s-${p.status}`}>{statusName(p.status)}</span></p>
            {p.last_comment && <div className="note">Комментарий модератора: {p.last_comment}</div>}
            <div className="row" style={{ marginTop: 12 }}>
              <Link to={`/edit/${p.id}`}><button className="ghost">Редактировать</button></Link>
              {(p.status === 'draft' || p.status === 'rework') &&
                <button className="primary" onClick={() => send(p.id)}>Отправить на модерацию</button>}
            </div>
          </article>
        ))}
      </div>
    </>
  );
}
