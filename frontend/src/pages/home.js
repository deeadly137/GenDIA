import { doencaPorId } from '../doencas.js';
import { h, $, fmtData, requireRole, exames, ACCOUNTS, classeTag, statusTag } from '../lib.js';

function cartao(icone, titulo, valor, desc, href, rotuloLink) {
  return h('div', { class: 'col-md-4 mb-3' },
    h('div', { class: 'br-card h-100' },
      h('div', { class: 'card-header' }, h('h2', { class: 'text-up-02 m-0' }, h('i', { class: `fas ${icone} mr-2`, 'aria-hidden': 'true' }), titulo)),
      h('div', { class: 'card-content' }, h('p', { class: 'numero-grande', 'aria-label': `${valor} ${titulo}` }, String(valor)), h('p', {}, desc)),
      href && h('div', { class: 'card-footer' }, h('a', { class: 'br-button secondary small', href }, rotuloLink || 'Ver detalhes'))));
}

function tabela(titulo, itens, vazio) {
  const id = 'h-' + titulo.replace(/\W/g, '');
  const sec = h('section', { class: 'mb-5', 'aria-labelledby': id }, h('h2', { id, class: 'text-up-02' }, titulo));
  if (!itens.length) { sec.append(h('p', { class: 'br-message info-vazio' }, vazio)); return sec; }
  sec.append(h('div', { class: 'br-table' },
    h('table', {},
      h('caption', { class: 'sr-only' }, titulo),
      h('thead', {}, h('tr', {}, ['Exame', 'Doença', 'Variante', 'Classe da IA', 'Situação', 'Data'].map(t => h('th', { scope: 'col' }, t)))),
      h('tbody', {}, itens.map(e => h('tr', {},
        h('th', { scope: 'row' }, e.id),
        h('td', {}, doencaPorId(e.doenca).nome),
        h('td', {}, e.gene, ' ', h('em', {}, e.mudanca)),
        h('td', {}, classeTag(e.classe)),
        h('td', {}, statusTag(e.status)),
        h('td', {}, fmtData(e.status === 'concluido' ? e.liberado : e.criado))))))));
  return sec;
}

export function paginaHome() {
  const s = requireRole(); if (!s) return;
  const todos = exames.all();
  const ativos = todos.filter(e => e.status !== 'concluido');
  const concluidos = todos.filter(e => e.status === 'concluido');
  const clinica = s.tipo === 'clinica';
  const novos = clinica ? concluidos.filter(e => !e.lido) : ativos;
  const destino = ACCOUNTS[s.tipo].pagina;
  const raiz = $('#home-conteudo');

  raiz.append(
    h('h1', {}, 'Início'),
    h('p', { class: 'text-up-01' }, clinica
      ? 'Acompanhe as variantes enviadas e receba os laudos formais com o resumo para o médico.'
      : 'Analise variantes de doenças genéticas raras com o filtro populacional brasileiro (ABraOM) e emita o laudo para a clínica.'),
    h('div', { class: 'row mt-4' },
      cartao('fa-vial', 'Exames ativos', ativos.length, clinica ? 'Em análise no laboratório.' : 'Analisados, aguardando o seu laudo.'),
      cartao('fa-check-double', 'Exames concluídos', concluidos.length, 'Com laudo formal enviado.'),
      cartao('fa-bell', 'Novos diagnósticos', novos.length,
        clinica ? 'Laudos que você ainda não abriu.' : 'Análises que aguardam a sua decisão.', destino, clinica ? 'Abrir laudos' : 'Abrir análises')),
    tabela('Exames ativos', ativos, clinica ? 'Nenhum exame em análise no momento.' : 'Nenhuma análise pendente. Analise uma variante para começar.'),
    tabela('Exames concluídos', concluidos, 'Nenhum laudo enviado ainda.'),
    tabela('Novos diagnósticos', novos, 'Nenhum novo diagnóstico.'),
    h('a', { class: 'br-button primary mt-2', href: destino }, clinica ? 'Abrir laudos recebidos' : 'Analisar uma variante'));
}
