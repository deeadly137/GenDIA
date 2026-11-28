// Reprova cor literal (#hex, rgb(), hsl()) fora de src/styles/variables.css.
// Os componentes só podem usar tokens (var(--cor-...)), como no Design System gov.br.
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const PADRAO = /#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(/g;
const arquivos = readdirSync('src/styles').filter(f => f.endsWith('.css') && f !== 'variables.css').map(f => join('src/styles', f));
let erros = 0;
for (const arq of arquivos) {
  readFileSync(arq, 'utf8').split('\n').forEach((linha, i) => {
    const sem = linha.replace(/\/\*.*?\*\//g, '');
    for (const m of sem.matchAll(PADRAO)) { console.error(`${arq}:${i + 1}: cor literal "${m[0]}" (use um token)`); erros++; }
  });
}
if (erros) { console.error(`\n${erros} cor(es) literal(is) fora de variables.css.`); process.exit(1); }
console.log('Tokens ok: nenhuma cor literal fora de variables.css.');
