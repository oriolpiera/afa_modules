import { defineConfig } from 'astro/config';

// GitHub Pages project site: https://oriolpiera.github.io/afa_modules/
// With `base` configured, every internal link must include the prefix.
// Use the `u()` helper from src/links.ts instead of hard-coding paths.
export default defineConfig({
  site: 'https://oriolpiera.github.io',
  base: '/afa_modules',
  trailingSlash: 'ignore',
});
