import { defineConfig } from 'vitest/config';

// Só as camadas em TS puro (src/api e src/domain) são testadas aqui, sem emulador.
export default defineConfig({
  test: {
    include: ['tests/**/*.test.ts'],
    environment: 'node',
  },
  resolve: {
    alias: { '~': new URL('./src', import.meta.url).pathname },
  },
});
