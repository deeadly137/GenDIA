import { doencaPorId } from '../doencas.js';
import { h, $, fmtData, requireRole, exames, classeTag, classeDecidida } from '../lib.js';
import { blocoConduta, blocoResumo } from './componentes.js';
import { reguaPontuacao } from './graficos.js';

export function paginaClinica() {
  const s = requireRole(['clinica']); if (!s) return;
  const raiz = $('#cli-conteudo');

  function render() {
    raiz.textContent = '';
    const laudos = exames.daClinica(s.email).filter(e => e.status === 'concluido').sort((a, b) => (b.liberado || '').localeCompare(a.liberado || ''));
    raiz.append(h('h1', {}, 'Laudos recebidos'),
      h('p', {}, 'Laudos formais assinados por geneticistas, com o resumo para o médico que acompanha o paciente. A IA apoia a triagem e não substitui o laudo nem a avaliação médica.'));
    if (!laudos.length) { raiz.append(h('p', { class: 'br-message info-vazio' }, 'Nenhum laudo liberado ainda.')); return; }
    laudos.forEach(e => raiz.append(cartao(e)));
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
    const corpo = h('div', { id: 'corpo-' + e.id, class: 'content', hidden: true },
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
      class: 'header', type: 'button', 'aria-expanded': 'false', 'aria-controls': 'corpo-' + e.id,
      onclick: ev => {
        const b = ev.currentTarget;
        const aberto = b.getAttribute('aria-expanded') === 'true';
        b.setAttribute('aria-expanded', String(!aberto));
        corpo.hidden = aberto;
        if (!aberto) { exames.marcarLido(e.id); novo.hidden = true; }
      }
    }, h('span', { class: 'icon' }, h('i', { class: 'fas fa-chevron-down', 'aria-hidden': 'true' })),
      h('span', { class: 'title' }, `${e.id} – ${doencaPorId(e.doenca).nome}: ${e.gene} ${e.mudanca} `), decisaoTag(e));
    const secao = h('section', { class: 'mb-3', 'aria-label': 'Laudo ' + e.id }, novo, h('div', { class: 'acordeao' }, h('div', { class: 'item' }, cab, corpo)));
    return secao;
  }

  render();
  window.addEventListener('storage', ev => { if (ev.key === 'gendia.exames' || ev.key === null) render(); });
}
