import { h, $, announce, requireRole, exames, normalizarEmail, classeTag, fmtEscore, fmtTempo, CLASSES } from '../lib.js';
import * as api from '../api.js';
import { blocoConduta, blocoResumo } from './componentes.js';
import { reguaPontuacao, graficoFila } from './graficos.js';
import { nomeCriterio, ptNum } from '../textos.js';
import { DOENCAS, doencaAtual, doencaPorId, selecionarDoenca } from '../doencas.js';

export function paginaGeneticista() {
  const s = requireRole(['laboratorio']); if (!s) return;
  const raiz = $('#gen-conteudo');
  let aba = location.hash === '#fila' ? 'fila' : 'analisar';
  let analiseAtual = null; // { gene, mudanca, varianteId, ex, analise, ms }
  let filaCache = null;
  let doenca = doencaAtual();
  const semAcento = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  let sincronizarSeletor = () => {};

  raiz.append(
    h('h1', {}, 'Análise de variantes'),
    h('p', {}, 'Triagem de variantes em doenças genéticas raras com filtro populacional brasileiro (ABraOM). A decisão e o laudo são sempre do geneticista.'),
    seletorDoencas(),
    h('div', { class: 'abas', role: 'tablist', 'aria-label': 'Seções da análise' },
      aba_botao('analisar', 'Analisar variante', 'fa-dna'),
      aba_botao('fila', 'Fila de VUS', 'fa-list-ol')),
    h('div', { id: 'painel-analisar', role: 'tabpanel', 'aria-labelledby': 'aba-analisar' }),
    h('div', { id: 'painel-fila', role: 'tabpanel', 'aria-labelledby': 'aba-fila', hidden: true }));

  /* seletor de doença: botão com seta que abre uma caixa com pesquisa (combobox acessível) */
  function seletorDoencas() {
    let aberto = false, ativo = -1, visiveis = DOENCAS.slice();

    const valor = h('span', { id: 'gatilho-valor', class: 'gatilho-valor' });
    const gatilho = h('button', {
      type: 'button', id: 'gatilho-doenca', class: 'gatilho-doenca', 'aria-haspopup': 'listbox', 'aria-expanded': 'false',
      'aria-controls': 'caixa-doenca', 'aria-labelledby': 'h-doenca gatilho-valor',
      onclick: () => (aberto ? fechar(true) : abrir()),
      onkeydown: ev => { if (ev.key === 'ArrowDown' && !aberto) { ev.preventDefault(); abrir(); } }
    }, valor, h('i', { class: 'fas fa-chevron-down gatilho-seta', 'aria-hidden': 'true' }));

    const lista = h('ul', { id: 'lista-doencas', class: 'lista-doencas', role: 'listbox', 'aria-label': 'Doenças' });
    const contagem = h('p', { class: 'sr-only', role: 'status', 'aria-live': 'polite' });
    const busca = h('input', {
      type: 'search', id: 'busca-doenca', class: 'busca-doenca', role: 'combobox', 'aria-expanded': 'true', 'aria-controls': 'lista-doencas',
      'aria-autocomplete': 'list', 'aria-label': 'Pesquisar doença, gene ou área', placeholder: 'Pesquisar doença, gene ou área', autocomplete: 'off',
      oninput: () => {
        const q = semAcento(busca.value.trim());
        visiveis = DOENCAS.filter(d => semAcento([d.nome, d.area, ...d.genes].join(' ')).includes(q));
        ativo = visiveis.length ? 0 : -1;
        desenhar();
      },
      onkeydown: ev => {
        const n = visiveis.length;
        if (ev.key === 'ArrowDown' && n) { ev.preventDefault(); ativo = (ativo + 1) % n; marcarAtivo(); }
        else if (ev.key === 'ArrowUp' && n) { ev.preventDefault(); ativo = (ativo - 1 + n) % n; marcarAtivo(); }
        else if (ev.key === 'Home' && n) { ev.preventDefault(); ativo = 0; marcarAtivo(); }
        else if (ev.key === 'End' && n) { ev.preventDefault(); ativo = n - 1; marcarAtivo(); }
        else if (ev.key === 'Enter') { ev.preventDefault(); if (ativo >= 0) escolherEFechar(visiveis[ativo].id); }
        else if (ev.key === 'Escape') { ev.preventDefault(); fechar(true); }
        else if (ev.key === 'Tab') fechar(false);
      }
    });
    const caixa = h('div', { id: 'caixa-doenca', class: 'caixa-doenca', hidden: true }, busca, lista, contagem);
    const raizSel = h('section', { class: 'seletor-doenca', 'aria-labelledby': 'h-doenca' },
      h('h2', { id: 'h-doenca', class: 'text-up-02' }, 'Doença em análise'),
      h('p', { class: 'text-down-01' }, `Clique na seta para escolher ou pesquisar entre ${DOENCAS.length} doenças.`),
      gatilho, caixa);

    function tagStatus(d) {
      return d.disponivel
        ? h('span', { class: 'br-tag status success' }, h('i', { class: 'fas fa-check-circle', 'aria-hidden': 'true' }), ' Disponível')
        : h('span', { class: 'br-tag status info' }, h('i', { class: 'fas fa-clock', 'aria-hidden': 'true' }), ' Em breve');
    }

    function desenhar() {
      lista.replaceChildren(...(visiveis.length
        ? visiveis.map((d, i) => h('li', {
            id: 'opc-' + d.id, role: 'option', class: 'opcao-doenca' + (i === ativo ? ' ativa' : ''), 'aria-selected': String(d.id === doenca.id),
            onmousedown: ev => ev.preventDefault(), // mantém o foco no campo de pesquisa
            onclick: () => escolherEFechar(d.id)
          }, h('span', { class: 'od-nome' }, d.nome), h('span', { class: 'od-meta' }, `${d.area} · ${d.genes.join(', ')}`), tagStatus(d)))
        : [h('li', { class: 'opcao-vazia', role: 'presentation' }, `Nenhuma doença encontrada para “${busca.value.trim()}”.`)]));
      contagem.textContent = visiveis.length === 1 ? '1 doença encontrada.' : `${visiveis.length} doenças encontradas.`;
      marcarAtivo();
    }

    function marcarAtivo() {
      lista.querySelectorAll('.opcao-doenca').forEach((el, i) => el.classList.toggle('ativa', i === ativo));
      if (ativo >= 0 && visiveis[ativo]) {
        busca.setAttribute('aria-activedescendant', 'opc-' + visiveis[ativo].id);
        const el = lista.children[ativo];
        if (el) {
          if (el.offsetTop < lista.scrollTop) lista.scrollTop = el.offsetTop;
          else if (el.offsetTop + el.offsetHeight > lista.scrollTop + lista.clientHeight) lista.scrollTop = el.offsetTop + el.offsetHeight - lista.clientHeight;
        }
      } else busca.removeAttribute('aria-activedescendant');
    }

    function abrir() {
      aberto = true;
      busca.value = ''; visiveis = DOENCAS.slice(); ativo = Math.max(0, visiveis.findIndex(d => d.id === doenca.id));
      caixa.hidden = false; gatilho.setAttribute('aria-expanded', 'true');
      lista.style.position = 'relative'; desenhar();
      busca.focus();
    }
    function fechar(devolverFoco) {
      if (!aberto) return;
      aberto = false; caixa.hidden = true; gatilho.setAttribute('aria-expanded', 'false');
      if (devolverFoco) gatilho.focus();
    }
    function escolherEFechar(id) { escolher(id); fechar(true); }

    document.addEventListener('mousedown', ev => { if (aberto && !raizSel.contains(ev.target)) fechar(false); });

    sincronizarSeletor = () => {
      valor.replaceChildren(h('span', { class: 'od-nome' }, doenca.nome), ' ', tagStatus(doenca));
      if (aberto) desenhar();
    };
    return raizSel;
  }

  function marcarSeletor() { sincronizarSeletor(); }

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
    const cls = CLASSES[a.classe] || { texto: 'sem classe', icone: 'fa-question-circle', cls: 'info' };
    resultado.append(
      h('section', { class: 'cartao-resultado', 'aria-labelledby': 'h-resultado' },
        h('div', { class: 'resumo-topo' },
          h('h2', { id: 'h-resultado', class: 'text-up-02 m-0' }, `${gene} `, h('em', {}, mudanca))),
        h('p', { class: 'text-down-01' }, `Exame ${ex.id} · analisado em ${fmtTempo(ms)}.`),
        h('p', { class: `sugestao-ia sugestao-${cls.cls}` }, h('i', { class: `fas ${cls.icone} mr-1`, 'aria-hidden': 'true' }), 'Sugestão da IA: ', h('strong', {}, cls.texto)),
        h('p', { class: 'frase-decisao' }, 'A IA sugere, o geneticista decide.'),
        comparacao(a),
        a.pontos != null && h('p', {}, h('strong', {}, 'Pontos de evidência (ACMG/AMP): '), (a.pontos > 0 ? '+' : '') + a.pontos, '. ', h('strong', {}, 'Prioridade de reanálise: '), a.prioridade != null ? String(a.prioridade) : '—', '.'),
        fatores(a)),
      blocoConduta(a.condutaSegura),
      blocoResumo(a),
      a.relatorioGeneticista && h('details', { class: 'relatorio-gen' }, h('summary', {}, 'Relatório técnico para o geneticista'), h('p', {}, ptNum(a.relatorioGeneticista))),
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
      h('ul', { class: 'lista-fatores' }, a.fatores.map(f => h('li', {}, h('strong', {}, nomeCriterio(f.nome)), ': ', ptNum(f.efeito)))));
  }

  /* laudo formal do geneticista */
  function formLaudo(ex) {
    const f = h('form', { class: 'form-laudo mt-4', novalidate: true, 'aria-labelledby': 'h-laudo' },
      h('h3', { id: 'h-laudo', class: 'text-up-02' }, 'Laudo formal'),
      h('fieldset', { class: 'mb-3' },
        h('legend', {}, 'Sua decisão sobre a sugestão da IA'),
        [['concordo', 'Concordo com a sugestão da IA'], ['discordo', 'Discordo e vou corrigir a conclusão'], ['inconclusivo', 'Inconclusivo, solicitar exame complementar']]
          .map(([v, t]) => h('div', { class: 'br-radio' }, h('input', { id: 'dec-' + v, type: 'radio', name: 'decisao', value: v }), h('label', { for: 'dec-' + v }, t)))),
      h('div', { class: 'campo', id: 'bloco-classe-final', hidden: true },
        h('label', { for: 'classe-final' }, 'Qual é a sua classificação?'),
        h('select', { id: 'classe-final', name: 'classeFinal' },
          h('option', { value: '' }, 'Escolha…'),
          ['provavelmente_patogenica', 'vus_mantida', 'provavelmente_benigna'].map(k => h('option', { value: k }, CLASSES[k].texto)))),
      h('div', { class: 'br-textarea mb-3' },
        h('label', { for: 'conclusao' }, 'Conclusão do laudo'),
        h('textarea', { id: 'conclusao', name: 'conclusao', rows: '3' }, `${ex.gene} ${ex.mudanca}: ${CLASSES[ex.classe] ? CLASSES[ex.classe].texto.toLowerCase() : ''}.`)),
      h('div', { class: 'br-textarea mb-3' },
        h('label', { for: 'recomendacao' }, 'Recomendação ao médico que acompanha o paciente'),
        h('textarea', { id: 'recomendacao', name: 'recomendacao', rows: '3' })),
      h('div', { class: 'campo' },
        h('label', { for: 'clinica-email' }, 'E-mail da clínica que receberá o laudo'),
        h('input', { id: 'clinica-email', name: 'clinicaEmail', type: 'email', autocomplete: 'off', list: 'clinicas-conhecidas', required: true }),
        h('datalist', { id: 'clinicas-conhecidas' })),
      h('p', { class: 'erro', id: 'erro-laudo', role: 'alert' }),
      h('button', { class: 'br-button primary', type: 'submit' }, h('i', { class: 'fas fa-paper-plane mr-1', 'aria-hidden': 'true' }), 'Assinar e enviar à clínica'));
    api.clinicas().then(lista => $('#clinicas-conhecidas', f).append(...lista.map(v => h('option', { value: v })))).catch(() => null);
    /* a conclusão pré-preenchida acompanha a decisão (e só muda enquanto o texto não foi editado à mão) */
    const textoAuto = () => {
      const d = f.elements.decisao.value;
      const k = d === 'discordo' ? f.elements.classeFinal.value : d === 'inconclusivo' ? 'inconclusivo' : ex.classe;
      return `${ex.gene} ${ex.mudanca}: ${CLASSES[k] ? CLASSES[k].texto.toLowerCase() : 'classificação a definir'}.`;
    };
    let ultimoAuto = f.elements.conclusao.value;
    f.addEventListener('change', () => {
      $('#bloco-classe-final', f).hidden = f.elements.decisao.value !== 'discordo';
      if (f.elements.conclusao.value === ultimoAuto) { ultimoAuto = textoAuto(); f.elements.conclusao.value = ultimoAuto; }
    });
    f.addEventListener('submit', async ev => {
      ev.preventDefault();
      const fd = new FormData(f);
      const e = $('#erro-laudo', f);
      e.textContent = '';
      if (!fd.get('decisao')) { e.textContent = 'Selecione sua decisão sobre a sugestão da IA.'; return; }
      if (fd.get('decisao') === 'discordo' && !fd.get('classeFinal')) { e.textContent = 'Escolha a sua classificação para a variante.'; $('#classe-final', f).focus(); return; }
      if (!String(fd.get('conclusao')).trim() || !String(fd.get('recomendacao')).trim()) { e.textContent = 'Preencha a conclusão e a recomendação.'; return; }
      const clinicaEmail = normalizarEmail(fd.get('clinicaEmail'));
      if (!/^\S+@\S+\.\S+$/.test(clinicaEmail)) { e.textContent = 'Informe o e-mail da clínica que receberá o laudo, por exemplo nome@clinica.com.br.'; $('#clinica-email', f).focus(); return; }
      const laudo = {
        decisao: fd.get('decisao'),
        classeFinal: fd.get('decisao') === 'concordo' ? ex.classe : fd.get('decisao') === 'inconclusivo' ? 'inconclusivo' : fd.get('classeFinal'),
        conclusao: String(fd.get('conclusao')).trim(), recomendacao: String(fd.get('recomendacao')).trim(),
        geneticista: `Geneticista responsável (${s.email})`
      };
      const botao = f.querySelector('button[type="submit"]');
      botao.disabled = true;
      try {
        await api.enviarLaudo({
          exame_id: ex.id, doenca: ex.doenca, gene: ex.gene, mudanca: ex.mudanca, classe_ia: ex.classe || '',
          decisao: laudo.decisao, classe_final: laudo.classeFinal || '', conclusao: laudo.conclusao,
          recomendacao: laudo.recomendacao, geneticista: laudo.geneticista, clinica_email: clinicaEmail, analise: ex.analise || null
        });
      } catch (erro) {
        botao.disabled = false;
        e.textContent = erro.status === 404 ? 'Nenhuma clínica cadastrada com esse e-mail. Confira o endereço.'
          : erro.status === 0 ? 'Não foi possível falar com o servidor. Tente de novo.'
          : 'Não foi possível enviar o laudo agora. Tente de novo.';
        if (erro.status === 404) $('#clinica-email', f).focus();
        return;
      }
      analiseAtual.ex = exames.assinar(ex.id, laudo, clinicaEmail);
      renderResultado();
      announce(`Laudo do exame ${ex.id} enviado à clínica ${clinicaEmail}.`);
    });
    return f;
  }

  function laudoEnviado(ex) {
    return h('div', { class: 'br-message success mt-3', role: 'status' },
      h('div', { class: 'icon' }, h('i', { class: 'fas fa-check-circle fa-lg', 'aria-hidden': 'true' })),
      h('div', { class: 'content' }, h('strong', {}, `Laudo ${ex.id} enviado à clínica${ex.clinicaEmail ? ' ' + ex.clinicaEmail : ''}. `), ex.laudo.conclusao));
  }

  function carregarExemplos() {
    listaExemplos.textContent = '';
    if (!doenca.disponivel) return;
    listaExemplos.append(h('span', { class: 'text-down-01' }, 'Carregando exemplos…'));
    api.exemplos().then(casos => {
      if (!doenca.disponivel) return;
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
