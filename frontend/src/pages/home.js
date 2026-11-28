import { doencaPorId } from '../doencas.js';
import { laco, seta } from './decor.js';
import * as api from '../api.js';
import { h, $, fmtData, requireRole, exames, ACCOUNTS, classeTag, classeDecidida, statusTag } from '../lib.js';

function cartao(icone, titulo, valor, desc, href, rotuloLink, larga) {
  return h('div', { class: (larga ? 'col-12' : 'col-md-4') + ' mb-3' },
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

/* bloco de destaque só da clínica; a Home do laboratório vai direto aos números */
function heroClinica() {
  return h('section', { class: 'hero', 'aria-labelledby': 'h-hero' },
    laco(),
    h('div', { class: 'hero-texto' },
      h('p', { class: 'eyebrow' }, 'Hack IA Brasil 2026'),
      h('h1', { id: 'h-hero' }, h('span', { class: 'sr-only' }, 'Início: '),
        ['Receba.', 'Entenda.', 'Acompanhe.'].map(t => h('span', { class: 'linha-titulo' }, t))),
      h('div', { class: 'hero-seta' }, seta(), h('p', {},
        'Acompanhe as variantes enviadas e receba os laudos formais com o resumo para o médico que acompanha o paciente.'))));
}

export function paginaHome() {
  const s = requireRole(); if (!s) return;
  const raiz = $('#home-conteudo');
  const clinica = s.tipo === 'clinica';
  const destino = ACCOUNTS[s.tipo].pagina;
  // laboratório: tudo que aguarda decisão está em "Exames ativos para decisão" (exames do navegador);
  // clínica: só os laudos enviados ao e-mail da conta, vindos do servidor
  let laudosClinica = [];

  function desenhar() {
    const todos = clinica ? laudosClinica : exames.all();
    const ativos = clinica ? [] : todos.filter(e => e.status !== 'concluido');
    const concluidos = todos.filter(e => e.status === 'concluido');
    const naoLidos = concluidos.filter(e => !e.lido);
    raiz.replaceChildren(
      clinica ? heroClinica() : h('h1', {}, 'Início'),
      h('div', { class: 'row mt-4' },
        !clinica && cartao('fa-vial', 'Exames ativos para decisão', ativos.length, 'Analisados, aguardando a sua decisão e o seu laudo.', destino, 'Abrir análises', true),
        cartao('fa-check-double', clinica ? 'Laudos recebidos' : 'Exames concluídos', concluidos.length, clinica ? 'Laudos formais enviados à sua clínica.' : 'Com laudo formal enviado.', null, null, !clinica),
        clinica && cartao('fa-bell', 'Laudos não lidos', naoLidos.length, 'Laudos que você ainda não abriu.', destino, 'Abrir laudos')),
      clinica ? '' : tabela('Exames ativos para decisão', ativos, 'Nenhuma análise pendente. Analise uma variante para começar.', clinica),
      tabela(clinica ? 'Laudos recebidos' : 'Exames concluídos', concluidos, clinica ? 'Nenhum laudo recebido ainda.' : 'Nenhum laudo enviado ainda.', clinica),
      clinica ? tabela('Laudos não lidos', naoLidos, 'Nenhum laudo não lido.', clinica) : '',
      h('a', { class: 'br-button primary mt-2', href: destino }, clinica ? 'Abrir laudos recebidos' : 'Analisar uma variante'));
  }

  desenhar();
  if (clinica) {
    const carregar = () => api.laudos().then(l => { laudosClinica = l; desenhar(); }).catch(() => null);
    carregar();
    setInterval(() => { if (!document.hidden) carregar(); }, 15000);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) carregar(); });
  } else {
    // atualiza sozinha quando outra aba do laboratório mudar os exames
    window.addEventListener('storage', ev => { if (ev.key === 'gendia.exames' || ev.key === null) desenhar(); });
  }
}
