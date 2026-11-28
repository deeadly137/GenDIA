import { h, $, announce, requireRole, exames, classeTag, fmtEscore, fmtTempo, CLASSES } from '../lib.js';
import * as api from '../api.js';
import { blocoConduta, blocoResumo } from './componentes.js';
import { reguaPontuacao, graficoFila } from './graficos.js';
import { DOENCAS, doencaAtual, doencaPorId, selecionarDoenca } from '../doencas.js';

export function paginaGeneticista() {
  const s = requireRole(['laboratorio']); if (!s) return;
  const raiz = $('#gen-conteudo');
  let aba = location.hash === '#fila' ? 'fila' : 'analisar';
  let analiseAtual = null; // { gene, mudanca, varianteId, ex, analise, ms }
  let exemplosCache = null;
  let filaCache = null;
  let doenca = doencaAtual();

  raiz.append(
    h('h1', {}, 'Análise de variantes'),
    h('p', {}, 'Triagem de variantes em doenças genéticas raras com filtro populacional brasileiro (ABraOM). A decisão e o laudo são sempre do geneticista.'),
    seletorDoencas(),
    h('div', { class: 'abas', role: 'tablist', 'aria-label': 'Seções da análise' },
      aba_botao('analisar', 'Analisar variante', 'fa-dna'),
      aba_botao('fila', 'Fila de VUS', 'fa-list-ol')),
    h('div', { id: 'painel-analisar', role: 'tabpanel', 'aria-labelledby': 'aba-analisar' }),
    h('div', { id: 'painel-fila', role: 'tabpanel', 'aria-labelledby': 'aba-fila', hidden: true }));

  /* seletor de doença: lista rolável (radiogroup) com setas do teclado */
  function seletorDoencas() {
    const grupo = h('div', { class: 'lista-doencas', role: 'radiogroup', 'aria-labelledby': 'h-doenca', tabindex: '-1' });
    const opcoes = DOENCAS.map(d => h('button', {
      type: 'button', class: 'opcao-doenca', role: 'radio', 'data-id': d.id, 'aria-checked': 'false', tabindex: '-1',
      onclick: () => escolher(d.id),
      onkeydown: ev => {
        const i = DOENCAS.findIndex(x => x.id === d.id);
        const prox = ev.key === 'ArrowDown' || ev.key === 'ArrowRight' ? i + 1 : ev.key === 'ArrowUp' || ev.key === 'ArrowLeft' ? i - 1 : null;
        if (prox == null) return;
        ev.preventDefault();
        const alvo = DOENCAS[(prox + DOENCAS.length) % DOENCAS.length];
        escolher(alvo.id); $('[data-id="' + alvo.id + '"]', grupo).focus();
      }
    },
      h('span', { class: 'od-nome' }, d.nome),
      h('span', { class: 'od-meta' }, `${d.area} · ${d.genes.join(', ')}`),
      d.disponivel
        ? h('span', { class: 'br-tag status success' }, h('i', { class: 'fas fa-check-circle', 'aria-hidden': 'true' }), ' Disponível')
        : h('span', { class: 'br-tag status info' }, h('i', { class: 'fas fa-clock', 'aria-hidden': 'true' }), ' Em breve')));
    grupo.append(...opcoes);
    return h('section', { class: 'seletor-doenca', 'aria-labelledby': 'h-doenca' },
      h('h2', { id: 'h-doenca', class: 'text-up-02' }, 'Doença em análise'),
      h('p', { class: 'text-down-01' }, `${DOENCAS.length} doenças. Role a lista para escolher.`),
      grupo);
  }

  function marcarSeletor() {
    document.querySelectorAll('.opcao-doenca').forEach(b => {
      const sel = b.dataset.id === doenca.id;
      b.setAttribute('aria-checked', String(sel));
      b.tabIndex = sel ? 0 : -1;
      if (sel) { const g = b.parentElement; g.scrollTop = Math.max(0, b.offsetTop - g.clientHeight / 2 + b.offsetHeight / 2); }
    });
  }

  function escolher(id) {
    if (id === doenca.id) return;
    selecionarDoenca(id);
    doenca = doencaPorId(id);
    marcarSeletor();
    analiseAtual = null; filaCache = null;
    resultado.textContent = ''; erro.textContent = ''; status.textContent = '';
    aplicarDoenca();
    announce(`Doença selecionada: ${doenca.nome}.` + (doenca.disponivel ? '' : ' Ainda não disponível.'));
  }

  function aba_botao(id, texto, icone) {
    return h('button', {
      id: 'aba-' + id, class: 'aba', type: 'button', role: 'tab', 'aria-controls': 'painel-' + id,
      onclick: () => mostrarAba(id),
      onkeydown: ev => {
        if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') { mostrarAba(id === 'analisar' ? 'fila' : 'analisar'); $('#aba-' + (id === 'analisar' ? 'fila' : 'analisar')).focus(); }
      }
    }, h('i', { class: `fas ${icone} mr-1`, 'aria-hidden': 'true' }), texto);
  }

  function mostrarAba(id) {
    aba = id;
    history.replaceState(null, '', id === 'fila' ? '#fila' : location.pathname);
    for (const a of ['analisar', 'fila']) {
      const sel = a === id;
      $('#aba-' + a).setAttribute('aria-selected', String(sel));
      $('#aba-' + a).tabIndex = sel ? 0 : -1;
      $('#painel-' + a).hidden = !sel;
    }
    if (id === 'fila') { if (!doenca.disponivel) filaIndisponivel(); else if (!filaCache) carregarFila(); }
  }

  /* ======================= P1: análise ======================= */
  const painel = $('#painel-analisar');
  const status = h('p', { id: 'status-analise', class: 'status-analise', role: 'status', 'aria-live': 'polite' });
  const erro = h('p', { id: 'erro-analise', class: 'erro', role: 'alert' });
  const resultado = h('div', { id: 'resultado', tabindex: '-1' });
  const listaExemplos = h('div', { class: 'exemplos', role: 'group', 'aria-label': 'Exemplos de variantes' }, h('span', { class: 'text-down-01' }, 'Carregando exemplos…'));

  const form = h('form', { class: 'form-analise', novalidate: true, 'aria-labelledby': 'h-form' },
    h('h2', { id: 'h-form', class: 'text-up-02' }, 'Escolha um exemplo ou digite a variante'),
    h('p', { id: 'genes-doenca', class: 'text-down-01' }),
    listaExemplos,
    h('div', { class: 'linha-campos' },
      h('div', { class: 'campo' },
        h('label', { for: 'gene' }, 'Gene'),
        h('input', { id: 'gene', name: 'gene', list: 'lista-genes', autocomplete: 'off', required: true }),
        h('datalist', { id: 'lista-genes' })),
      h('div', { class: 'campo' },
        h('label', { for: 'mudanca' }, 'Mudança na proteína'),
        h('input', { id: 'mudanca', name: 'mudanca', autocomplete: 'off', required: true, placeholder: 'p.Ala454Glu', 'aria-describedby': 'ajuda-mudanca' }),
        h('small', { id: 'ajuda-mudanca', class: 'text-down-01' }, 'Formato p.Arg43His (troca de um aminoácido).')),
      h('button', { class: 'br-button primary', type: 'submit', id: 'btn-analisar' }, h('i', { class: 'fas fa-search mr-1', 'aria-hidden': 'true' }), 'Analisar')),
    erro, status);
  const avisoIndisp = h('div', { class: 'br-message info indisponivel', role: 'status' },
    h('div', { class: 'icon' }, h('i', { class: 'fas fa-clock fa-lg', 'aria-hidden': 'true' })),
    h('div', { class: 'content' }, h('strong', { id: 'indisp-titulo' }), h('p', { id: 'indisp-texto', class: 'mb-0' })));
  painel.append(avisoIndisp, form, resultado);

  form.addEventListener('submit', ev => {
    ev.preventDefault();
    const gene = form.elements.gene.value.trim().toUpperCase();
    const mudanca = form.elements.mudanca.value.trim();
    if (!gene || !mudanca) { erro.textContent = 'Informe o gene e a mudança na proteína.'; (gene ? form.elements.mudanca : form.elements.gene).focus(); return; }
    executar(gene, mudanca);
  });

  async function executar(gene, mudanca, varianteId) {
    form.elements.gene.value = gene; form.elements.mudanca.value = mudanca;
    erro.textContent = ''; resultado.textContent = ''; analiseAtual = null;
    status.textContent = 'Analisando a variante…';
    $('#btn-analisar').disabled = true;
    try {
      const { analise, ms } = await api.analisar(gene, mudanca, varianteId);
      const ex = exames.registrar(gene, mudanca, analise, doenca.id);
      analiseAtual = { gene, mudanca, varianteId, ex, analise, ms };
      status.textContent = '';
      renderResultado();
      announce(`Análise concluída em ${fmtTempo(ms)}.`);
      resultado.focus();
    } catch (e) {
      status.textContent = '';
      erro.textContent = api.mensagemErro(e);
    } finally {
      $('#btn-analisar').disabled = false;
    }
  }

  function renderResultado() {
    const { gene, mudanca, ex, analise: a, ms } = analiseAtual;
    resultado.textContent = '';
    const classeIA = CLASSES[a.classe] ? CLASSES[a.classe].texto.toLowerCase() : 'sem classe';
    resultado.append(
      h('section', { class: 'cartao-resultado', 'aria-labelledby': 'h-resultado' },
        h('div', { class: 'resumo-topo' },
          h('h2', { id: 'h-resultado', class: 'text-up-02 m-0' }, `${gene} `, h('em', {}, mudanca)),
          classeTag(a.classe)),
        h('p', { class: 'text-down-01' }, `Exame ${ex.id} · analisado em ${fmtTempo(ms)}.`),
        comparacao(a),
        a.pontos != null && h('p', {}, h('strong', {}, 'Pontos de evidência (ACMG/AMP): '), (a.pontos > 0 ? '+' : '') + a.pontos, '. ', h('strong', {}, 'Prioridade de reanálise: '), a.prioridade != null ? String(a.prioridade) : '—', '.'),
        h('p', { class: 'text-down-01' }, `A IA classificou como ${classeIA}. É uma sugestão: o laudo é do geneticista.`),
        fatores(a),
        criterios(a)),
      blocoConduta(a.condutaSegura),
      blocoResumo(a),
      a.relatorioGeneticista && h('details', { class: 'relatorio-gen' }, h('summary', {}, 'Relatório técnico para o geneticista'), h('p', {}, a.relatorioGeneticista)),
      ex.status === 'concluido' ? laudoEnviado(ex) : formLaudo(ex));
  }

  /* comparação sem × com ABraOM; destaque quando o filtro brasileiro muda o resultado */
  function comparacao(a) {
    const dif = a.sem != null && a.com != null ? a.com - a.sem : null;
    const deAte = `de ${fmtEscore(a.sem)} para ${fmtEscore(a.com)}`;
    return h('div', { class: 'comparacao' },
      h('h3', { class: 'text-up-01' }, 'Sem × com ABraOM'),
      reguaPontuacao(a),
      a.mudou
        ? h('div', { class: 'br-message warning destaque-muda', role: 'status' },
            h('div', { class: 'icon' }, h('i', { class: 'fas fa-flag fa-lg', 'aria-hidden': 'true' })),
            h('div', { class: 'content' }, h('strong', {}, 'O filtro brasileiro mudou o resultado. '),
              dif != null ? `O escore passou ${deAte} ao considerar a frequência no ABraOM.` : 'Veja o escore com e sem o ABraOM.'))
        : h('p', { class: 'sem-mudanca' }, h('i', { class: 'fas fa-equals mr-1', 'aria-hidden': 'true' },),
            dif != null && Math.abs(dif) >= 0.005
              ? `O escore passou ${deAte} com o ABraOM, mas o resultado não mudou.`
              : 'O ABraOM não mudou o resultado desta variante.'));
  }

  function fatores(a) {
    if (!a.fatores.length) return null;
    return h('div', {},
      h('h3', { class: 'text-up-01' }, 'Fatores considerados'),
      h('ul', { class: 'lista-fatores' }, a.fatores.map(f => h('li', {}, h('strong', {}, f.nome), ': ', String(f.efeito)))));
  }

  function criterios(a) {
    if (!a.criterios.length) return null;
    return h('div', {},
      h('h3', { class: 'text-up-01' }, 'Critérios aplicados'),
      h('ul', { class: 'lista-fatores' }, a.criterios.map(c => h('li', {},
        typeof c === 'string' ? c : [c.codigo || c.criterio || c.nome, c.descricao || c.motivo || c.efeito].filter(Boolean).join(': ')))));
  }

  /* laudo formal do geneticista */
  function formLaudo(ex) {
    const f = h('form', { class: 'form-laudo mt-4', novalidate: true, 'aria-labelledby': 'h-laudo' },
      h('h3', { id: 'h-laudo', class: 'text-up-02' }, 'Laudo formal'),
      h('fieldset', { class: 'mb-3' },
        h('legend', {}, 'Sua decisão sobre a sugestão da IA'),
        [['concordo', 'Concordo com a sugestão da IA'], ['discordo', 'Discordo e vou corrigir a conclusão'], ['inconclusivo', 'Inconclusivo, solicitar exame complementar']]
          .map(([v, t]) => h('div', { class: 'br-radio' }, h('input', { id: 'dec-' + v, type: 'radio', name: 'decisao', value: v }), h('label', { for: 'dec-' + v }, t)))),
      h('div', { class: 'br-textarea mb-3' },
        h('label', { for: 'conclusao' }, 'Conclusão do laudo'),
        h('textarea', { id: 'conclusao', name: 'conclusao', rows: '3' }, `${ex.gene} ${ex.mudanca}: ${CLASSES[ex.classe] ? CLASSES[ex.classe].texto.toLowerCase() : ''}.`)),
      h('div', { class: 'br-textarea mb-3' },
        h('label', { for: 'recomendacao' }, 'Recomendação ao médico assistente'),
        h('textarea', { id: 'recomendacao', name: 'recomendacao', rows: '3' })),
      h('p', { class: 'erro', id: 'erro-laudo', role: 'alert' }),
      h('button', { class: 'br-button primary', type: 'submit' }, h('i', { class: 'fas fa-paper-plane mr-1', 'aria-hidden': 'true' }), 'Assinar e enviar à clínica'));
    f.addEventListener('submit', ev => {
      ev.preventDefault();
      const fd = new FormData(f);
      const e = $('#erro-laudo', f);
      if (!fd.get('decisao')) { e.textContent = 'Selecione sua decisão sobre a sugestão da IA.'; return; }
      if (!String(fd.get('conclusao')).trim() || !String(fd.get('recomendacao')).trim()) { e.textContent = 'Preencha a conclusão e a recomendação.'; return; }
      analiseAtual.ex = exames.assinar(ex.id, {
        decisao: fd.get('decisao'), conclusao: String(fd.get('conclusao')).trim(), recomendacao: String(fd.get('recomendacao')).trim(),
        geneticista: `Geneticista responsável (${s.email})`
      });
      renderResultado();
      announce(`Laudo do exame ${ex.id} enviado à clínica.`);
    });
    return f;
  }

  function laudoEnviado(ex) {
    return h('div', { class: 'br-message success mt-3', role: 'status' },
      h('div', { class: 'icon' }, h('i', { class: 'fas fa-check-circle fa-lg', 'aria-hidden': 'true' })),
      h('div', { class: 'content' }, h('strong', {}, `Laudo ${ex.id} enviado à clínica. `), ex.laudo.conclusao));
  }

  function carregarExemplos() {
    listaExemplos.textContent = '';
    if (!doenca.disponivel) return;
    listaExemplos.append(h('span', { class: 'text-down-01' }, 'Carregando exemplos…'));
    api.exemplos().then(casos => {
      if (!doenca.disponivel) return;
      exemplosCache = casos;
      listaExemplos.textContent = '';
      if (!casos.length) { listaExemplos.append(h('span', { class: 'text-down-01' }, 'Sem exemplos disponíveis. Digite a variante.')); return; }
      casos.forEach(c => listaExemplos.append(h('button', {
        type: 'button', class: 'br-button secondary small mr-2 mb-2', title: c.descricao || null,
        onclick: () => executar(c.gene, c.mudanca, c.varianteId)
      }, `${c.gene} ${c.mudanca}`)));
    }).catch(e => {
      listaExemplos.textContent = '';
      listaExemplos.append(h('span', { class: 'text-down-01' }, 'Não foi possível carregar os exemplos. Digite a variante abaixo.'));
      if (e.status === 0) erro.textContent = api.mensagemErro(e);
    });
  }

  function filaIndisponivel() {
    painelFila.textContent = '';
    painelFila.append(h('div', { class: 'br-message info indisponivel', role: 'status' },
      h('div', { class: 'icon' }, h('i', { class: 'fas fa-clock fa-lg', 'aria-hidden': 'true' })),
      h('div', { class: 'content' }, h('strong', {}, `${doenca.nome}: em breve`), h('p', { class: 'mb-0' }, 'A fila de VUS dessa doença ainda não está disponível. Escolha outra doença na lista.'))));
  }

  /* ajusta a tela inteira à doença escolhida */
  function aplicarDoenca() {
    const ok = doenca.disponivel;
    form.hidden = !ok;
    avisoIndisp.hidden = ok;
    $('#indisp-titulo').textContent = `${doenca.nome}: em breve`;
    $('#indisp-texto').textContent = `A análise de ${doenca.nome} (genes ${doenca.genes.join(', ')}) ainda não está disponível: a API hoje analisa apenas diabetes MODY. Escolha outra doença na lista para continuar.`;
    $('#lista-genes').replaceChildren(...doenca.genes.map(g => h('option', { value: g })));
    $('#gene').placeholder = doenca.genes[0];
    $('#mudanca').placeholder = doenca.exemploMudanca || 'p.Arg43His';
    $('#genes-doenca').textContent = `Genes de ${doenca.nome}: ${doenca.genes.join(', ')}.`;
    form.elements.gene.value = ''; form.elements.mudanca.value = '';
    carregarExemplos();
    if (aba === 'fila') {
      if (ok) carregarFila();
      else filaIndisponivel();
    }
  }

  /* ======================= P3: fila de VUS ======================= */
  const painelFila = $('#painel-fila');
  async function carregarFila() {
    painelFila.textContent = '';
    painelFila.append(h('p', { role: 'status' }, 'Analisando a fila de VUS…'));
    try {
      filaCache = await api.fila();
      renderFila();
      announce(`Analisadas ${filaCache.n} variantes em ${fmtTempo(filaCache.ms)}.`);
    } catch (e) {
      painelFila.textContent = '';
      painelFila.append(
        h('p', { class: 'erro', role: 'alert' }, api.mensagemErro(e, 'fila')),
        h('button', { class: 'br-button secondary small', type: 'button', onclick: carregarFila }, 'Tentar de novo'));
    }
  }

  function renderFila() {
    painelFila.textContent = '';
    const { itens, n, ms, mostradas } = filaCache;
    const muda = itens.filter(i => i.mudou).length;
    painelFila.append(
      h('h2', { class: 'text-up-02' }, 'Fila de VUS para reanálise'),
      h('p', { class: 'prova-escala' }, h('i', { class: 'fas fa-bolt mr-1', 'aria-hidden': 'true' }), `Analisadas ${n.toLocaleString('pt-BR')} variantes em ${fmtTempo(ms)}.`,
        muda ? ` ${muda} das ${mostradas} primeiras mudam com o ABraOM.` : ''),
      mostradas < n && h('p', { class: 'text-down-01' }, `Mostrando as ${mostradas} de maior prioridade de reanálise.`),
      graficoFila(itens),
      itens.length
        ? h('div', { class: 'br-table' }, h('table', {},
            h('caption', { class: 'sr-only' }, 'VUS ordenadas por prioridade de reanálise'),
            h('thead', {}, h('tr', {}, ['Prioridade', 'Gene', 'Variante', 'Classe da IA', 'Filtro brasileiro', 'Ação'].map(t => h('th', { scope: 'col' }, t)))),
            h('tbody', {}, itens.map((i, idx) => h('tr', {
              class: 'linha-clicavel' + (i.mudou ? ' linha-muda' : ''),
              onclick: ev => { if (!ev.target.closest('button')) abrirDetalhe(i); }
            },
              h('th', { scope: 'row' }, i.prioridade != null ? i.prioridade.toLocaleString('pt-BR', { maximumFractionDigits: 2 }) : String(idx + 1)),
              h('td', {}, i.gene),
              h('td', {}, h('em', {}, i.mudanca)),
              h('td', {}, classeTag(i.classe)),
              h('td', {}, i.mudou
                ? h('span', { class: 'br-tag status warning' }, h('i', { class: 'fas fa-flag', 'aria-hidden': 'true' }), ' Muda com ABraOM')
                : h('span', { class: 'text-down-01' }, 'Sem mudança')),
              h('td', {}, h('button', { class: 'br-button secondary small', type: 'button', onclick: () => abrirDetalhe(i), 'aria-label': `Abrir análise de ${i.gene} ${i.mudanca}` }, 'Abrir')))))))
        : h('p', { class: 'br-message info-vazio' }, 'Nenhuma VUS na fila.'));
  }

  function abrirDetalhe(i) {
    mostrarAba('analisar');
    executar(i.gene, i.mudanca, i.varianteId);
  }

  marcarSeletor();
  aplicarDoenca();
  mostrarAba(aba);
}
