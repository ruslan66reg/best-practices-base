import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Запросы /api уходят на Django, поэтому фронтенд и бэкенд работают с одного адреса
// и в браузере не возникает проблем с CORS.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true } },
  },
});
