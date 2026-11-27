import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, downloadFrom } from '../api.js';
import MetricList from './MetricList.jsx';

export default function PracticeView({ user }) {
  const { id } = useParams();
  const [p, setP] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get(id).then(setP).catch(() => setError('Карточка не найдена или недоступна'));
  }, [id]);

  if (error) return <p className="err">{error}</p>;
  if (!p) return <p>Загрузка…</p>;

  const closed = p.locked;

  return (
    <>
      <p className="sub"><Link to="/">← В каталог</Link></p>
      <h1>{p.title}</h1>
      <div style={{ marginBottom: 16 }}>
        <span className="tag">{p.industry?.name || p.industry}</span>
        {p.process && <span className="tag">{p.process?.name || p.process}</span>}
        {p.year && <span className="tag">{p.year}</span>}
        {p.confidential && <span className="tag">конфиденциально</span>}
        {p.status && <span className={`status s-${p.status}`}>{statusName(p.status)}</span>}
      </div>

      <h2>Пилотный поток</h2>
      <p>{p.flow}</p>

      <h2>Основной результат</h2>
      <p>{p.result}</p>

      <h2>Показатели пилотного потока</h2>
      <MetricList metrics={p.metrics} />

      {!closed && (
        <p>
          <button className="ghost" onClick={async () => {
            try { await downloadFrom(await api.slide(p.id), `Карточка_${p.id}.pptx`); }
            catch { alert('Не удалось сформировать слайд'); }
          }}>Выгрузить слайд (PPTX)</button>
        </p>
      )}

      <h2>Мероприятия</h2>
      {closed ? (
        <div className="locked">
          <p style={{ marginTop: 0 }}>Мероприятия, предприятие и файлы доступны партнёрам.</p>
          <div className="row" style={{ justifyContent: 'center' }}>
            {!user && <Link to="/login"><button className="primary">Войти для полного доступа</button></Link>}
            <Link to="/register"><button className="ghost">Стать партнёром</button></Link>
          </div>
        </div>
      ) : (
        <>
          <ol>{(p.activities || []).map((a, i) => <li key={i}>{a.text || a}</li>)}</ol>
          {p.company && <p><b>Предприятие:</b> {p.company}</p>}
          {(p.attachments || []).length > 0 && (
            <>
              <h2>Материалы</h2>
              <ul>
                {p.attachments.map((f) => (
                  <li key={f.id}><a href={`/api/v1/attachments/${f.id}/download`}>{f.name || f.file_name}</a></li>
                ))}
              </ul>
            </>
          )}
        </>
      )}
    </>
  );
}

export function statusName(s) {
  return { draft: 'Черновик', review: 'На модерации', published: 'Опубликовано', rework: 'На доработке' }[s] || s;
}
