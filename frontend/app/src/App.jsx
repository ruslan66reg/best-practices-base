import { useEffect, useState } from 'react';
import { NavLink, Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import { api, getToken, setToken } from './api.js';
import Catalog from './pages/Catalog.jsx';
import PracticeView from './pages/PracticeView.jsx';
import Editor from './pages/Editor.jsx';
import Moderation from './pages/Moderation.jsx';
import MyCards from './pages/MyCards.jsx';
import Login from './pages/Login.jsx';
import Register from './pages/Register.jsx';
import Partners from './pages/Partners.jsx';
import Dictionaries from './pages/Dictionaries.jsx';

export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (!getToken()) { setReady(true); return; }
    api.me().then(setUser).catch(() => setToken(null)).finally(() => setReady(true));
  }, []);

  const logout = () => { setToken(null); setUser(null); navigate('/'); };

  const isAuthor = user && (user.role === 'author' || user.role === 'admin');
  const isAdmin = user && user.role === 'admin';

  if (!ready) return <main>Загрузка…</main>;

  return (
    <>
      <header className="top">
        <span className="brand">База стандартов и лучших практик</span>
        <nav>
          <NavLink to="/" end>Каталог</NavLink>
          {isAuthor && <NavLink to="/my">Мои карточки</NavLink>}
          {isAuthor && <NavLink to="/new">+ Новая карточка</NavLink>}
          {isAdmin && <NavLink to="/moderation">Модерация</NavLink>}
          {isAdmin && <NavLink to="/partners">Партнёры</NavLink>}
          {isAdmin && <NavLink to="/dictionaries">Справочники</NavLink>}
          {user
            ? <>
                <span className="who">{user.full_name || user.email} · {roleName(user.role)}</span>
                <button className="ghost" style={{ color: '#fff', borderColor: '#36507F' }} onClick={logout}>Выйти</button>
              </>
            : <NavLink to="/login">Войти</NavLink>}
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Catalog user={user} />} />
          <Route path="/practice/:id" element={<PracticeView user={user} />} />
          <Route path="/login" element={<Login onLogin={setUser} />} />
          <Route path="/register" element={<Register />} />
          <Route path="/my" element={isAuthor ? <MyCards /> : <Navigate to="/login" />} />
          <Route path="/new" element={isAuthor ? <Editor /> : <Navigate to="/login" />} />
          <Route path="/edit/:id" element={isAuthor ? <Editor /> : <Navigate to="/login" />} />
          <Route path="/moderation" element={isAdmin ? <Moderation /> : <Navigate to="/login" />} />
          <Route path="/partners" element={isAdmin ? <Partners /> : <Navigate to="/login" />} />
          <Route path="/dictionaries" element={isAdmin ? <Dictionaries /> : <Navigate to="/login" />} />
          <Route path="*" element={<p>Страница не найдена</p>} />
        </Routes>
      </main>
    </>
  );
}

export function roleName(role) {
  return { guest: 'Гость', partner: 'Партнёр', author: 'Автор', admin: 'Администратор' }[role] || role;
}
