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
    '<path class="decor-azul" d="M250 -20C270 40 340 40 360 -20" fill="none" stroke-width="26" stroke-linecap="round"/>' +
    '<ellipse class="decor-mancha" cx="285" cy="455" rx="62" ry="38" transform="rotate(-18 285 455)"/></svg>');
}

export function seta() {
  return svg('<svg class="seta" viewBox="0 0 60 20" width="60" height="20" aria-hidden="true" focusable="false">' +
    '<path d="M1 10H57M47 2L57 10L47 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>');
}

