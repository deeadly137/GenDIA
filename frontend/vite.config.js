import { defineConfig } from 'vite';
import { resolve } from 'node:path';

// Build vai para ../web/dist, que a API (src/api/app.py) serve em http://localhost:8000.
export default defineConfig({
  base: './',
  build: {
    outDir: '../web/dist',
    emptyOutDir: true,
    rollupOptions: {
      input: {
        index: resolve(__dirname, 'index.html'),
        home: resolve(__dirname, 'home.html'),
        geneticista: resolve(__dirname, 'geneticista.html'),
        clinica: resolve(__dirname, 'clinica.html')
      }
    }
  },
  // No `npm run dev` as chamadas /api vão para a API local (./run.sh).
  server: { port: 5173, proxy: { '/api': 'http://localhost:8000' } }
});
