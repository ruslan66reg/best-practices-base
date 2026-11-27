import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';

export default function Register() {
  const [form, setForm] = useState({ organization: '', inn: '', full_name: '', email: '', password: '' });
  const [done, setDone] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      await api.registerPartner(form);
      setDone(true);
    } catch (err) {
      const d = err.data || {};
      setError(Object.entries(d).map(([k, v]) => `${k}: ${[].concat(v).join(', ')}`).join('; ') || 'Не удалось отправить заявку');
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <div style={{ maxWidth: 520 }}>
        <h1>Заявка отправлена</h1>
        <div className="note">
          Администратор проверит заявку и откроет доступ к закрытой части: мероприятиям, предприятию и файлам.
          После подтверждения войдите по своей почте и паролю.
        </div>
        <p style={{ marginTop: 16 }}><Link to="/">← В каталог</Link></p>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 520 }}>
      <h1>Заявка на доступ партнёра</h1>
      <p className="sub">Гость видит витрину. Мероприятия, название предприятия и файлы открываются подтверждённым партнёрам.</p>
      <form onSubmit={submit}>
        <div className="field"><label>Организация *</label>
          <input value={form.organization} onChange={(e) => setForm({ ...form, organization: e.target.value })} required /></div>
        <div className="field"><label>ИНН</label>
          <input value={form.inn} onChange={(e) => setForm({ ...form, inn: e.target.value.replace(/\D/g, '') })} maxLength={12} /></div>
        <div className="field"><label>ФИО</label>
          <input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
        <div className="field"><label>Рабочая почта *</label>
          <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required autoComplete="username" /></div>
        <div className="field"><label>Пароль *</label>
          <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required autoComplete="new-password" /></div>
        {error && <p className="err">{error}</p>}
        <button className="primary" disabled={busy}>{busy ? 'Отправляем…' : 'Отправить заявку'}</button>
      </form>
    </div>
  );
}
