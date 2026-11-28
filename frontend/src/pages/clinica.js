import { doencaPorId } from '../doencas.js';
import { h, $, fmtData, requireRole, classeTag, classeDecidida } from '../lib.js';
import * as api from '../api.js';
import { blocoConduta, blocoResumo } from './componentes.js';
import { reguaPontuacao } from './graficos.js';

export function paginaClinica() {
  const s = requireRole(['clinica']); if (!s) return;
  const raiz = $('#cli-conteudo');

  let lista = [];
  const abertos = new Set(); // laudos abertos continuam abertos quando a lista é atualizada

  function render() {
    raiz.textContent = '';
    raiz.append(h('h1', {}, 'Laudos recebidos'),
      h('p', {}, 'Laudos formais assinados por geneticistas, com o resumo para o médico que acompanha o paciente. A IA apoia a triagem e não substitui o laudo nem a avaliação médica.'));
    if (!lista.length) { raiz.append(h('p', { class: 'br-message info-vazio' }, 'Nenhum laudo liberado ainda.')); return; }
    lista.forEach(e => raiz.append(cartao(e)));
  }

  async function carregar(silencioso) {
    try {
      const novo = await api.laudos();
      const mudou = JSON.stringify(novo.map(e => [e.laudoId, e.lido])) !== JSON.stringify(lista.map(e => [e.laudoId, e.lido]));
      lista = novo;
      if (mudou || !silencioso) render();
    } catch (e) {
      if (!silencioso) raiz.append(h('p', { class: 'erro', role: 'alert' }, 'Não foi possível carregar os laudos agora. Tente de novo em instantes.'));
    }
  }

  /* o que a clínica vê no cabeçalho: a decisão do geneticista, nunca a classe sugerida pela IA */
  function decisaoTag(e) {
    const c = classeDecidida(e);
    return c ? classeTag(c) : h('span', { class: 'br-tag status info' }, 'Decisão no laudo');
  }

  /* imprime só este laudo: o CSS de impressão esconde o resto da página */
  function imprimir(secao) {
    secao.setAttribute('data-imprimir', '');
    const limpar = () => { secao.removeAttribute('data-imprimir'); window.removeEventListener('afterprint', limpar); };
    window.addEventListener('afterprint', limpar);
    window.print();
  }

  function cartao(e) {
    const l = e.laudo;
    const novo = h('span', { class: 'br-tag status info', hidden: e.lido });
    const corpo = h('div', { id: 'corpo-' + e.laudoId, class: 'content', hidden: !abertos.has(e.laudoId) },
      h('h2', { class: 'text-up-01' }, 'Resposta formal do geneticista'),
      h('p', { class: 'decisao-geneticista' }, h('strong', {}, 'Decisão do geneticista: '), decisaoTag(e)),
      h('p', {}, h('strong', {}, 'Conclusão: '), l.conclusao),
      h('p', {}, h('strong', {}, 'Avaliação e recomendação: '), l.recomendacao),
      h('p', { class: 'text-down-01' }, `Assinado por ${l.geneticista} em ${fmtData(e.liberado)}.`),
      e.analise && h('h3', { class: 'text-up-01' }, 'Apoio da IA (sugestão, não é o laudo)'),
      e.analise && reguaPontuacao(e.analise),
      blocoConduta(e.analise && e.analise.condutaSegura),
      e.analise && blocoResumo(e.analise),
      h('button', { class: 'br-button secondary small nao-imprimir', type: 'button', onclick: () => imprimir(secao) },
        h('i', { class: 'fas fa-print mr-1', 'aria-hidden': 'true' }), 'Imprimir laudo'));
    novo.append('Novo');
    const cab = h('button', {
      class: 'header', type: 'button', 'aria-expanded': String(abertos.has(e.laudoId)), 'aria-controls': 'corpo-' + e.laudoId,
      onclick: ev => {
        const b = ev.currentTarget;
        const aberto = b.getAttribute('aria-expanded') === 'true';
        b.setAttribute('aria-expanded', String(!aberto));
        corpo.hidden = aberto;
        aberto ? abertos.delete(e.laudoId) : abertos.add(e.laudoId);
        if (!aberto && !e.lido) { e.lido = true; novo.hidden = true; api.marcarLaudoLido(e.laudoId).catch(() => { e.lido = false; }); }
      }
    }, h('span', { class: 'icon' }, h('i', { class: 'fas fa-chevron-down', 'aria-hidden': 'true' })),
      h('span', { class: 'title' }, `${e.id} – ${doencaPorId(e.doenca).nome}: ${e.gene} ${e.mudanca} `), decisaoTag(e));
    const secao = h('section', { class: 'mb-3', 'aria-label': 'Laudo ' + e.id }, novo, h('div', { class: 'acordeao' }, h('div', { class: 'item' }, cab, corpo)));
    return secao;
  }

  carregar(false);
  // sem WebSocket: confere novos laudos a cada 15 s e quando a aba volta a ficar visível
  setInterval(() => { if (!document.hidden) carregar(true); }, 15000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) carregar(true); });
}
