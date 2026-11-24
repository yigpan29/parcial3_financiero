import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Todo el codigo y los estilos se empaquetan localmente: sin CDN ni servicios
// externos, para que el sistema funcione sin internet una vez instalado.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.API_URL ?? 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    chunkSizeWarningLimit: 1200,
  },
});
