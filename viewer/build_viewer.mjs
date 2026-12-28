import { build } from 'esbuild';
import { mkdir, copyFile, access } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const root=path.dirname(fileURLToPath(import.meta.url));
const project=path.dirname(root);
const out=path.join(root,'dist');
await mkdir(path.join(out,'files'),{recursive:true});
try { await access(path.join(out,'model.json')); }
catch { throw new Error('Export CAD geometry first: npm run model'); }
await build({
  absWorkingDir: root,
  entryPoints: { app: 'viewer.js', compare: 'compare.js', review: 'review.js' },
  bundle: true,
  format: 'esm',
  target: 'es2022',
  outdir: out,
  minify: true,
  sourcemap: true,
  legalComments: 'eof',
});

await copyFile(path.join(root, 'viewer.html'), path.join(out, 'index.html'));
await copyFile(path.join(root, 'viewer.css'), path.join(out, 'style.css'));

for (const file of ['compare.html', 'compare.css', 'review.html', 'review.css']) {
  await copyFile(path.join(root, file), path.join(out, file));
}

for (const file of [
  'concept/cabinet_stowed.step',
  'concept/cabinet_deployed.step',
  'concept/layout.png',
  'concept/panel_list.csv',
  'concept/door_cups_mm.dxf',
  'concept/validation.json',
  'COMPONENTS.md',
  'parameters.json',
  'decisions.json',
]) {
  await copyFile(path.join(project, file), path.join(out, 'files', path.basename(file)));
}
console.log('Browser viewer built in viewer/dist/. Start with npm start.');
