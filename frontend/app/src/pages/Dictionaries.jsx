import { useEffect, useState } from 'react';
import { api } from '../api.js';

const KINDS = [
  { key: 'industries', title: 'Отрасли', load: () => api.industries() },
  { key: 'processes', title: 'Процессы', load: () => api.processes() },
  { key: 'tools', title: 'Инструменты', load: () => api.tools() },
];

export default function Dictionaries() {
  const [data, setData] = useState({});
  const [adding, setAdding] = useState({});
  const [editing, setEditing] = useState({});

  const reload = (kind) => {
    const k = KINDS.find((x) => x.key === kind);
    k.load().then((rows) => setData((d) => ({ ...d, [kind]: rows })));
  };
  useEffect(() => { KINDS.forEach((k) => reload(k.key)); }, []);

  async function add(kind) {
    const name = (adding[kind] || '').trim();
    if (!name) return;
    try { await api.createDictItem(kind, name); setAdding({ ...adding, [kind]: '' }); reload(kind); }
    catch (e) { alert(e.data?.detail || 'Не удалось добавить значение'); }
  }

  async function rename(kind, id) {
    const name = (editing[`${kind}-${id}`] || '').trim();
    if (!name) return;
    try { await api.renameDictItem(kind, id, name); setEditing({ ...editing, [`${kind}-${id}`]: undefined }); reload(kind); }
    catch (e) { alert(e.data?.detail || 'Не удалось переименовать'); }
  }

  async function remove(kind, id, name) {
    if (!confirm(`Удалить «${name}»? Значение исчезнет из фильтров каталога.`)) return;
    try { await api.deleteDictItem(kind, id); reload(kind); }
    catch (e) { alert(e.data?.detail || 'Значение используется в карточках и не может быть удалено'); }
  }

  return (
    <>
      <h1>Справочники</h1>
      <p className="sub">Отрасли, процессы и инструменты — из них собираются фильтры каталога и поля карточки.</p>
      {KINDS.map((k) => (
        <section key={k.key}>
          <h2>{k.title}</h2>
          <div className="row" style={{ marginBottom: 12 }}>
            <input placeholder={`Новое значение: ${k.title.toLowerCase()}`} value={adding[k.key] || ''}
                   onChange={(e) => setAdding({ ...adding, [k.key]: e.target.value })}
                   onKeyDown={(e) => e.key === 'Enter' && add(k.key)}
                   style={{ maxWidth: 420 }} />
            <button className="primary" onClick={() => add(k.key)}>Добавить</button>
          </div>
          <div className="grid">
            {(data[k.key] || []).map((item) => {
              const editKey = `${k.key}-${item.id}`;
              const isEditing = editing[editKey] !== undefined;
              return (
                <div className="card" key={item.id} style={{ padding: 12 }}>
                  {isEditing ? (
                    <div className="row">
                      <input value={editing[editKey]} onChange={(e) => setEditing({ ...editing, [editKey]: e.target.value })}
                             onKeyDown={(e) => e.key === 'Enter' && rename(k.key, item.id)} />
                      <button className="primary" onClick={() => rename(k.key, item.id)}>ОК</button>
                    </div>
                  ) : (
                    <div className="row">
                      <span style={{ flex: 1 }}>{item.name}</span>
                      <button className="ghost" onClick={() => setEditing({ ...editing, [editKey]: item.name })}>Переименовать</button>
                      <button className="ghost" onClick={() => remove(k.key, item.id, item.name)}>Удалить</button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      ))}
    </>
  );
}
