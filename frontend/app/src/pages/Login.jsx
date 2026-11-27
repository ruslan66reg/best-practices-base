import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, setToken } from '../api.js';

export default function Login({ onLogin }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      const { token } = await api.login(email, password);
      setToken(token);
      onLogin(await api.me());
      navigate('/');
    } catch {
      setError('Не удалось войти: проверьте почту и пароль');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ maxWidth: 420 }}>
      <h1>Вход</h1>
      <p className="sub">Гость видит каталог без входа. Полная карточка и файлы — после подтверждения администратором.</p>
      <form onSubmit={submit}>
        <div className="field">
          <label htmlFor="email">Почта</label>
          <input id="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" />
        </div>
        <div className="field">
          <label htmlFor="pwd">Пароль</label>
          <input id="pwd" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
        </div>
        {error && <p className="err">{error}</p>}
        <button className="primary" disabled={busy}>{busy ? 'Проверяем…' : 'Войти'}</button>
        <p style={{ marginTop: 16 }}>Нет доступа? <Link to="/register">Подать заявку партнёра</Link></p>
      </form>
    </div>
  );
}
