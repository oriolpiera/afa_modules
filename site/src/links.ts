// Prefix an in-site path with the configured `base` (e.g. /afa_modules).
// All internal links in .astro files must go through this helper.
export function u(path: string): string {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  if (path === '/' || path === '') return base + '/' || '/';
  return base + (path.startsWith('/') ? path : '/' + path);
}

export const REPO = 'https://github.com/oriolpiera/afa_modules';

export function repo(path: string): string {
  return `${REPO}/${path}`;
}
