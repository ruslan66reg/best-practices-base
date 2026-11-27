// Единая точка общения с API. Токен храним в localStorage,
// права проверяет сервер — фронтенд только прячет недоступные кнопки.
const TOKEN_KEY = 'bp_token';

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) =>
  t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY);

async function request(path, { method = 'GET', body, raw = false, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Token ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  const res = await fetch(`/api/v1${path}`, {
    method,
    headers,
    body: form !== undefined ? form : body === undefined ? undefined : JSON.stringify(body),
  });
  if (raw) return res;
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = new Error(data?.detail || 'Ошибка запроса');
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  login: (username, password) =>
    request('/auth/token', { method: 'POST', body: { username, password } }),
  me: () => request('/auth/me'),

  list: (params) => request('/practices/?' + new URLSearchParams(params).toString()),
  get: (id) => request(`/practices/${id}/`),
  create: (body) => request('/practices/', { method: 'POST', body }),
  update: (id, body) => request(`/practices/${id}/`, { method: 'PATCH', body }),

  submit: (id) => request(`/practices/${id}/submit/`, { method: 'POST' }),
  approve: (id) => request(`/practices/${id}/approve/`, { method: 'POST' }),
  sendBack: (id, comment) => request(`/practices/${id}/return/`, { method: 'POST', body: { comment } }),
  queue: () => request('/practices/moderation-queue/'),

  calc: (before, after, direction) =>
    request('/metrics/calc', { method: 'POST', body: { before, after, direction } }),

  industries: () => request('/industries/'),
  tools: () => request('/tools/'),
  processes: () => request('/processes/'),

  portfolio: (ids) => request('/portfolio/export', { method: 'POST', body: { ids }, raw: true }),
  slide: (id) => request(`/practices/${id}/slide/`, { raw: true }),

  // загрузка файлов идёт как multipart, поэтому Content-Type ставит браузер
  uploadImage: (id, file) => {
    const form = new FormData();
    form.append('image', file);
    return request(`/practices/${id}/image/`, { method: 'POST', form });
  },
  uploadAttachment: (id, file) => {
    const form = new FormData();
    form.append('file', file);
    return request(`/practices/${id}/attachments/`, { method: 'POST', form });
  },

  registerPartner: (data) => request('/partners/register', { method: 'POST', body: data }),
  partnerRequests: (status) => request('/partners/requests/' + (status ? `?status=${status}` : '')),
  approvePartner: (id) => request(`/partners/requests/${id}/approve/`, { method: 'POST' }),
  rejectPartner: (id) => request(`/partners/requests/${id}/reject/`, { method: 'POST' }),

  createDictItem: (kind, name) => request(`/${kind}/`, { method: 'POST', body: { name } }),
  renameDictItem: (kind, id, name) => request(`/${kind}/${id}/`, { method: 'PATCH', body: { name } }),
  deleteDictItem: (kind, id) => request(`/${kind}/${id}/`, { method: 'DELETE' }),
};

// скачивание файла из ответа API
export async function downloadFrom(res, filename) {
  if (!res.ok) throw new Error('Не удалось сформировать файл');
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename; a.click();
  URL.revokeObjectURL(url);
}
