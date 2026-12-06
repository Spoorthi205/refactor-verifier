import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    // The browser only talks to Vite; Vite forwards /api to FastAPI, so no CORS setup is needed.
    proxy: { '/api': 'http://localhost:8000' },
  },
});
