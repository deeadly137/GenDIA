/* Decoração das referências visuais: laço orgânico, mancha e seta. Tudo aria-hidden: não carrega informação,
   some no alto contraste e na impressão (os tokens --cor-decor-* viram transparentes). */

function svg(html) {
  const t = document.createElement('template');
  t.innerHTML = html.trim();
  return t.content.firstChild;
}

/* laço grosso (lima) com um arco azul e uma mancha amarela; o CSS posiciona e corta no contêiner */
export function laco() {
  return svg('<svg class="decor" viewBox="0 0 400 520" aria-hidden="true" focusable="false">' +
    '<path class="decor-laco" d="M-60 150C70-10 360-10 380 190C400 380 90 400 120 240C145 110 340 150 310 330C290 450 330 500 345 600" fill="none" stroke-width="74" stroke-linecap="round"/>' +
    '<path class="decor-laco" d="M-60 40C120-70 410-40 400 150C390 330 120 330 150 200C170 110 330 130 345 280C355 380 380 440 400 520" fill="none" stroke-width="30" stroke-linecap="round"/>' +
    '<path class="decor-laco" d="M-60 260C30 170 170 200 160 290C150 380 30 420-60 360" fill="none" stroke-width="40" stroke-linecap="round"/>' +
    '<path class="decor-laco" d="M180 560C200 480 250 450 330 470" fill="none" stroke-width="34" stroke-linecap="round"/>' +
    '<path class="decor-azul" d="M250 -20C270 40 340 40 360 -20" fill="none" stroke-width="26" stroke-linecap="round"/>' +
    '<ellipse class="decor-mancha" cx="285" cy="455" rx="62" ry="38" transform="rotate(-18 285 455)"/></svg>');
}

export function seta() {
  return svg('<svg class="seta" viewBox="0 0 60 20" width="60" height="20" aria-hidden="true" focusable="false">' +
    '<path d="M1 10H57M47 2L57 10L47 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>');
}

/* faixa de listras onduladas na base do bloco de destaque (decorativa, ocupa a largura toda) */
export function listras() {
  const ondas = [8, 22, 36, 50].map((y, i) =>
    `<path class="decor-laco" d="M0 ${y}Q75 ${y - 14} 150 ${y}T300 ${y}T450 ${y}T600 ${y}" fill="none" stroke-width="${i % 2 ? 4 : 7}" vector-effect="non-scaling-stroke"/>`).join('');
  return svg(`<svg class="listras" viewBox="0 0 600 60" preserveAspectRatio="none" aria-hidden="true" focusable="false">${ondas}</svg>`);
}
