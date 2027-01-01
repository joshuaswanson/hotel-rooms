import { execFileSync } from 'node:child_process';
import { readdirSync, rmSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { defineConfig } from 'vite';

/** GitHub Pages takes sites of up to 1 GB, so the largest files are fetched from the repository itself. */
const ROOM_ON_SITE = 900e6;
const HOTEL = ['first', 'corridor', 'lobby', 'lift', 'stairs'].flatMap((name) => [`/world/${name}.glb`, `/phone/${name}.glb`]);
const PUBLIC = join(import.meta.dirname, 'public');

function largest() {
  const files = readdirSync(PUBLIC, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => join(entry.parentPath, entry.name))
    .map((path) => ({ path: `/${relative(PUBLIC, path)}`, size: statSync(path).size }))
    .sort((a, b) => HOTEL.includes(b.path) - HOTEL.includes(a.path) || a.size - b.size);
  let total = 0;
  return files.filter(({ size }) => (total += size) > ROOM_ON_SITE).map(({ path }) => path);
}

export default defineConfig(({ mode }) => {
  const paths = mode === 'pages' ? largest() : [];
  const commit = paths.length ? execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim() : '';
  return {
    base: mode === 'pages' ? '/hotel-rooms/' : '/',
    define: { __DISTANT__: JSON.stringify({ from: `https://raw.githubusercontent.com/joshuaswanson/hotel-rooms/${commit}/public`, paths }) },
    build: { target: 'es2023' },
    worker: { format: 'es' },
    plugins: [{
      name: 'leave-out-distant-files',
      closeBundle() {
        for (const path of paths) rmSync(join(import.meta.dirname, 'dist', path));
      },
    }],
  };
});
