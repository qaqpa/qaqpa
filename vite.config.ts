import { defineConfig } from 'vite';

// base: './' — сборка открывается из любой папки и с GitHub Pages
export default defineConfig({
  base: './',
  build: { chunkSizeWarningLimit: 2000 },
});
