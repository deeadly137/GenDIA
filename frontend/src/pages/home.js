import { doencaPorId } from '../doencas.js';
import { laco, listras, seta } from './decor.js';
import { h, $, fmtData, requireRole, exames, ACCOUNTS, classeTag, classeDecidida, statusTag } from '../lib.js';

function cartao(icone, titulo, valor, desc, href, rotuloLink) {
  return h('div', { class: 'col-md-4 mb-3' },
    h('div', { class: 'br-card h-100' },
      h('div', { class: 'card-header' }, h('h2', { class: 'text-up-02 m-0' }, h('i', { class: `fas ${icone} mr-2`, 'aria-hidden': 'true' }), titulo)),
      h('div', { class: 'card-content' }, h('p', { class: 'numero-grande', 'aria-label': `${valor} ${titulo}` }, String(valor)), h('p', {}, desc)),
      href && h('div', { class: 'card-footer' }, h('a', { class: 'br-button secondary small', href }, rotuloLink || 'Ver detalhes'))));
}

/* a clínica só vê a decisão do geneticista; antes do laudo, nada da sugestão da IA */
function resultadoClinica(e) {
  const c = e.status === 'concluido' ? classeDecidida(e) : null;
  return c ? classeTag(c) : h('span', { class: 'text-down-01' }, 'Aguardando laudo');
}

function tabela(titulo, itens, vazio, clinica) {
  const id = 'h-' + titulo.replace(/\W/g, '');
  const sec = h('section', { class: 'mb-5', 'aria-labelledby': id }, h('h2', { id, class: 'text-up-02' }, titulo));
  if (!itens.length) { sec.append(h('p', { class: 'br-message info-vazio' }, vazio)); return sec; }
  sec.append(h('div', { class: 'br-table' },
    h('table', {},
      h('caption', { class: 'sr-only' }, titulo),
      h('thead', {}, h('tr', {}, ['Exame', 'Doença', 'Variante', clinica ? 'Decisão do geneticista' : 'Sugestão da IA', 'Situação', 'Data'].map(t => h('th', { scope: 'col' }, t)))),
      h('tbody', {}, itens.map(e => h('tr', {},
        h('th', { scope: 'row' }, e.id),
        h('td', {}, doencaPorId(e.doenca).nome),
        h('td', {}, e.gene, ' ', h('em', {}, e.mudanca)),
        h('td', {}, clinica ? resultadoClinica(e) : classeTag(e.classe)),
        h('td', {}, statusTag(e.status)),
        h('td', {}, fmtData(e.status === 'concluido' ? e.liberado : e.criado))))))));
  return sec;
}

export function paginaHome() {
  const s = requireRole(); if (!s) return;
  const raiz = $('#home-conteudo');
  const clinica = s.tipo === 'clinica';
  const destino = ACCOUNTS[s.tipo].pagina;
  // "Laudos não lidos" (clínica) e "Aguardando sua decisão" (laboratório)
  const rotuloNovos = clinica ? 'Laudos não lidos' : 'Aguardando sua decisão';

  function desenhar() {
    const todos = exames.all();
    const ativos = todos.filter(e => e.status !== 'concluido');
    const concluidos = todos.filter(e => e.status === 'concluido');
    const novos = clinica ? concluidos.filter(e => !e.lido) : ativos;
    raiz.replaceChildren(
      h('section', { class: 'hero', 'aria-labelledby': 'h-hero' },
        laco(), listras(),
        h('div', { class: 'hero-texto' },
          h('p', { class: 'eyebrow' }, 'Hack IA Brasil 2026'),
          h('h1', { id: 'h-hero' }, h('span', { class: 'sr-only' }, 'Início: '),
            (clinica ? ['Receba.', 'Entenda.', 'Acompanhe.'] : ['Analise.', 'Revise.', 'Decida.']).map(t => h('span', { class: 'linha-titulo' }, t))),
          h('div', { class: 'hero-seta' }, seta(), h('p', {}, clinica
            ? 'Acompanhe as variantes enviadas e receba os laudos formais com o resumo para o médico que acompanha o paciente.'
            : 'Analise variantes de doenças genéticas raras com o filtro populacional brasileiro (ABraOM) e emita o laudo para a clínica.')))),
      h('div', { class: 'row mt-4' },
        cartao('fa-vial', 'Exames ativos', ativos.length, clinica ? 'Em análise no laboratório.' : 'Analisados, aguardando o seu laudo.'),
        cartao('fa-check-double', 'Exames concluídos', concluidos.length, 'Com laudo formal enviado.'),
        cartao('fa-bell', rotuloNovos, novos.length,
          clinica ? 'Laudos que você ainda não abriu.' : 'Análises que aguardam a sua decisão.', destino, clinica ? 'Abrir laudos' : 'Abrir análises')),
      tabela('Exames ativos', ativos, clinica ? 'Nenhum exame em análise no momento.' : 'Nenhuma análise pendente. Analise uma variante para começar.', clinica),
      tabela('Exames concluídos', concluidos, 'Nenhum laudo enviado ainda.', clinica),
      tabela(rotuloNovos, novos, clinica ? 'Nenhum laudo não lido.' : 'Nada aguardando a sua decisão.', clinica),
      h('a', { class: 'br-button primary mt-2', href: destino }, clinica ? 'Abrir laudos recebidos' : 'Analisar uma variante'));
  }

  desenhar();
  // atualiza sozinha quando outra aba (o laboratório) enviar um laudo
  window.addEventListener('storage', ev => { if (ev.key === 'gendia.exames' || ev.key === null) desenhar(); });
}
