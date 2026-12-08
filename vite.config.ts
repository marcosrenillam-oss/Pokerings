import { defineConfig } from 'vite';

// base relativa: el juego funciona en la raíz o bajo cualquier subruta del alojamiento estático
export default defineConfig({
  base: './',
  build: {
    target: 'es2020',
    assetsInlineLimit: 0,
    chunkSizeWarningLimit: 900,
  },
  server: { host: true },
});
