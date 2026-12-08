// Tras `vite build`: genera dist/recursos.json (manifiesto completo con tamaños y huellas)
// y dist/sw.js con la versión y el núcleo que se precarga en la primera visita.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative, sep } from 'node:path';

const DIST = new URL('../dist/', import.meta.url).pathname;
const files = [];
const walk = (d) => {
  for (const n of readdirSync(d)) {
    const p = join(d, n);
    if (statSync(p).isDirectory()) walk(p);
    else files.push(p);
  }
};
walk(DIST);
const skip = new Set(['sw.js', 'recursos.json']);
const archivos = [];
let total = 0;
for (const p of files.sort()) {
  const u = relative(DIST, p).split(sep).join('/');
  if (skip.has(u) || u.endsWith('.map')) continue;
  const buf = readFileSync(p);
  const h = createHash('sha1').update(buf).digest('hex').slice(0, 12);
  archivos.push({ u, b: buf.length, h });
  total += buf.length;
}
const version = createHash('sha1').update(archivos.map((f) => f.u + f.h).join('|')).digest('hex').slice(0, 10);
// núcleo: aplicación, datos, interfaz, sprites, audio y la primera región (Hobbiton)
const core = archivos.map((f) => f.u).filter((u) =>
  !u.startsWith('assets/escenas/') || u.startsWith('assets/escenas/hobbiton/'));
writeFileSync(join(DIST, 'recursos.json'), JSON.stringify({ version, total, archivos }));
const sw = readFileSync(new URL('./web/sw-template.js', import.meta.url), 'utf8')
  .replace('__VERSION__', version)
  .replace('__CORE__', JSON.stringify(core));
writeFileSync(join(DIST, 'sw.js'), sw);
console.log(`recursos.json: ${archivos.length} archivos, ${(total / 1048576).toFixed(1)} MB · versión ${version} · núcleo ${core.length}`);
