/* Gráficos em SVG das análises da IA. Cada gráfico tem texto alternativo completo
   (aria-label + legenda), e formas/rótulos além da cor, para não depender só de cor. */
import { h, fmtEscore } from '../lib.js';

const NS = 'http://www.w3.org/2000/svg';
function s(tag, attrs, ...filhos) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v != null && v !== false) el.setAttribute(k, v);
  for (const f of filhos.flat()) if (f != null) el.append(f.nodeType ? f : document.createTextNode(String(f)));
  return el;
}

let contador = 0;

/* régua do escore (0 a 1; 0,5 = neutro): posição da variante sem e com o filtro brasileiro (ABraOM).
   O escore não é probabilidade, então não há zonas de classe: só o ponto neutro. */
export function reguaPontuacao(a) {
  if (a.sem == null && a.com == null) return null;
  const id = 'regua-' + contador++;
  const X0 = 30, W = 580, Y = 44, H = 30;
  const x = v => X0 + Math.min(1, Math.max(0, v)) * W;
  const alt = 'Régua do escore de evidências de 0 a 1, onde 0,5 é neutro: mais perto de 0, mais benigna; mais perto de 1, mais patogênica. ' +
    (a.sem != null ? `Sem ABraOM: ${fmtEscore(a.sem)}. ` : '') + (a.com != null ? `Com ABraOM: ${fmtEscore(a.com)}.` : '');
  const marcadores = [];
  if (a.sem != null) marcadores.push(s('circle', { class: 'marca-sem', cx: x(a.sem), cy: Y + H / 2, r: 11 }));
  if (a.com != null) {
    const cx = x(a.com), cy = Y + H / 2;
    marcadores.push(s('path', { class: 'marca-com', d: `M${cx} ${cy - 11}L${cx + 11} ${cy}L${cx} ${cy + 11}L${cx - 11} ${cy}Z` }));
  }
  const svg = s('svg', { class: 'grafico-svg', viewBox: '0 0 640 128', role: 'img', 'aria-labelledby': id + '-t', focusable: 'false' },
    s('title', { id: id + '-t' }, alt),
    s('circle', { class: 'marca-sem', cx: 40, cy: 16, r: 8 }),
    s('text', { class: 'g-texto', x: 56, y: 21 }, `Sem ABraOM${a.sem != null ? ': ' + fmtEscore(a.sem) : ''}`),
    s('path', { class: 'marca-com', d: 'M320 8L328 16L320 24L312 16Z' }),
    s('text', { class: 'g-texto', x: 336, y: 21 }, `Com ABraOM${a.com != null ? ': ' + fmtEscore(a.com) : ''}`),
    s('rect', { class: 'regua-fundo', x: x(0), y: Y, width: W, height: H }),
    s('line', { class: 'g-neutro', x1: x(0.5), x2: x(0.5), y1: Y - 6, y2: Y + H + 6 }),
    s('text', { class: 'g-zona', x: x(0), y: Y + H + 24, 'text-anchor': 'start' }, '← mais benigna'),
    s('text', { class: 'g-zona', x: x(1), y: Y + H + 24, 'text-anchor': 'end' }, 'mais patogênica →'),
    [0, 0.5, 1].map(t => s('g', {},
      s('line', { class: 'g-eixo', x1: x(t), x2: x(t), y1: Y + H, y2: Y + H + 6 }),
      s('text', { class: 'g-texto-peq', x: x(t), y: Y + H + 42, 'text-anchor': t === 0 ? 'start' : t === 1 ? 'end' : 'middle' },
        t === 0.5 ? '0,5 (neutro)' : fmtEscore(t)))),
    marcadores);
  return h('figure', { class: 'grafico' }, svg,
    h('figcaption', {}, 'Régua do escore da IA, sem e com o filtro brasileiro (ABraOM).' + (a.escala ? ` Escala: ${a.escala}.` : '')));
}

/* fila de VUS: barras de prioridade de reanálise (até 10), marcando as que mudam com o ABraOM */
export function graficoFila(itens) {
  const lista = itens.filter(i => i.prioridade != null).slice(0, 10);
  if (!lista.length) return null;
  const id = 'fila-' + contador++;
  const maxP = Math.max(...lista.map(i => i.prioridade)) || 1;
  const LINHA = 28, ROT = 190, W = 640, topo = 8;
  const alt = 'Gráfico de barras da prioridade de reanálise. ' + lista.map(i =>
    `${i.gene} ${i.mudanca}: ${i.prioridade.toLocaleString('pt-BR', { maximumFractionDigits: 2 })}${i.mudou ? ', muda com o ABraOM' : ''}`).join('; ') + '.';
  const svg = s('svg', { class: 'grafico-svg', viewBox: `0 0 ${W} ${topo * 2 + lista.length * LINHA}`, role: 'img', 'aria-labelledby': id + '-t', focusable: 'false' },
    s('title', { id: id + '-t' }, alt),
    lista.map((i, n) => {
      const y = topo + n * LINHA;
      const larg = Math.max(3, (i.prioridade / maxP) * (W - ROT - 215));
      return s('g', {},
        s('text', { class: 'g-texto-peq', x: ROT - 8, y: y + 17, 'text-anchor': 'end' }, `${i.gene} ${i.mudanca}`),
        s('rect', { class: i.mudou ? 'barra-muda' : 'barra-normal', x: ROT, y: y + 3, width: larg, height: LINHA - 8, rx: 3 }),
        s('text', { class: 'g-texto-peq', x: ROT + larg + 8, y: y + 17 },
          i.prioridade.toLocaleString('pt-BR', { maximumFractionDigits: 2 }) + (i.mudou ? ' ⚑ muda com ABraOM' : '')));
    }));
  return h('figure', { class: 'grafico' }, svg,
    h('figcaption', {}, `Prioridade de reanálise das ${lista.length} primeiras variantes. ⚑ marca as que mudam com o ABraOM.`));
}
