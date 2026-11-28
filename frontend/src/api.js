/* Cliente da API MODY (src/api/app.py). Mesma origem em produção; proxy em `npm run dev`.
   O contrato está mudando (issue #3): aceitamos os nomes antigos e os novos e nunca
   dependemos de `prob_patogenica`. */

const TIMEOUT_MS = 60000; // o resumo da DIA (Devin ou Gemini) leva até ~30 s no servidor

export class ApiError extends Error {
  constructor(status, detail) { super(detail || 'Erro na API'); this.status = status; this.detail = detail; }
}

async function pedir(caminho, opcoes) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  let resp;
  try {
    resp = await fetch(caminho, { ...opcoes, signal: ctrl.signal });
  } catch (e) {
    throw new ApiError(0, e.name === 'AbortError' ? 'timeout' : 'rede');
  } finally {
    clearTimeout(timer);
  }
  if (resp.status === 401 && !/\/api\/(login|sessao)(\?|$)/.test(caminho)) {
    // sessão expirada ou ausente: volta para o login
    sessionStorage.removeItem('gendia.session');
    location.replace('index.html?expirou=1');
    throw new ApiError(401, 'Sessão expirada.');
  }
  if (!resp.ok) {
    let detail = '';
    try { const j = await resp.json(); detail = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail || ''); } catch (e) { /* sem corpo */ }
    throw new ApiError(resp.status, detail);
  }
  return resp.json();
}

/* mensagens amigáveis para o usuário (a mensagem técnica da API vai como complemento) */
export function mensagemErro(err, contexto) {
  // remove caminhos de arquivo do servidor que a API possa incluir na mensagem
  const limpo = (err.detail || '').replace(/\s*\([^)]*[/\\][^)]*\)/g, '');
  const extra = limpo && err.status ? ` Detalhe: ${limpo}` : '';
  switch (err.status) {
    case 403: return 'Sua conta não tem acesso a este recurso.';
    case 404: return contexto === 'fila'
      ? 'A fila de VUS ainda não está disponível nesta versão da API.'
      : `Não encontramos essa variante na base local. Confira o gene e a mudança e tente de novo.${extra}`;
    case 422: return `Use uma troca de aminoácido no formato p.Arg43His (por exemplo, p.Ala454Glu). Variantes de parada (stop) e de início estão fora do escopo.${extra}`;
    case 409: return `Há mais de uma variante com essa descrição. Informe a variante com mais detalhes ou escolha outra.${extra}`;
    case 0: return err.detail === 'timeout'
      ? 'A análise demorou mais que o esperado. Tente novamente em instantes.'
      : 'Não foi possível falar com a API. Confira se ela está rodando (./run.sh) e tente de novo.';
    default: return `Algo deu errado na análise (erro ${err.status}). Tente novamente.${extra}`;
  }
}

const num = v => (typeof v === 'number' && isFinite(v) ? v : null);
export function normalizarAnalise(r) {
  const com = num(r.com_abraom) ?? num(r.prob_patogenica);
  const sem = num(r.sem_abraom);
  return {
    classe: r.classe,
    prob: num(r.prob_patogenica),
    sem, com,
    // `escore` não é probabilidade calibrada: a escala vem descrita em `escala`
    escore: num(r.escore) ?? com,
    escala: r.escala ?? '',
    pontos: num(r.pontos),
    mudou: r.mudou_com_abraom === true,
    prioridade: num(r.prioridade_reanalise),
    fatores: Array.isArray(r.fatores) ? r.fatores : [],
    criterios: Array.isArray(r.criterios) ? r.criterios : [],
    resumoMedico: r.relatorio_medico ?? r.resumo_medico ?? '',
    relatorioGeneticista: r.relatorio_geneticista ?? '',
    fonteResumo: r.fonte_relatorio ?? r.fonte_resumo ?? '',
    condutaSegura: r.conduta_segura ?? ''
  };
}

export async function analisar(gene, mudanca, varianteId) {
  const corpo = { gene, mudanca };
  if (varianteId) corpo.variante_id = varianteId;
  const t0 = performance.now();
  const r = await pedir('/api/analisar', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo)
  });
  return { analise: normalizarAnalise(r), ms: performance.now() - t0 };
}

export async function exemplos() {
  const r = await pedir('/api/exemplos');
  const casos = Array.isArray(r) ? r : (r.casos || []);
  return casos.map(c => ({
    gene: c.gene,
    mudanca: c.mudanca ?? c.mudanca_proteina,
    varianteId: c.variante_id,
    descricao: c.descricao ?? c.motivo_selecao ?? c.contexto ?? ''
  })).filter(c => c.gene && c.mudanca);
}

const LIMITE_FILA = 50; // a fila inteira tem milhares de VUS; a tabela mostra as de maior prioridade

export async function fila() {
  const t0 = performance.now();
  const r = await pedir('/api/fila?limite=' + LIMITE_FILA);
  const lista = Array.isArray(r) ? r : (r.itens ?? r.fila ?? r.variantes ?? r.resultados ?? Object.values(r).find(Array.isArray) ?? []);
  const itens = lista.map(it => ({
    gene: it.gene,
    mudanca: it.mudanca ?? it.mudanca_proteina,
    varianteId: it.variante_id,
    classe: it.classe,
    prioridade: num(it.prioridade_reanalise),
    mudou: it.mudou_com_abraom === true,
    escore: num(it.escore)
  }));
  return {
    itens,
    n: num(r.n_variantes) ?? itens.length,       // total analisado
    mostradas: itens.length,
    ms: num(r.tempo_total_ms) ?? (performance.now() - t0)
  };
}

/* ---------- conta e sessão (o servidor guarda a sessão em cookie HttpOnly) ---------- */
export const login = (tipo, email, senha) => pedir('/api/login', {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tipo, email, senha })
});
export const logout = tipo => pedir('/api/logout?tipo=' + encodeURIComponent(tipo), { method: 'POST' }).catch(() => null);
export const sessao = tipo => pedir('/api/sessao?tipo=' + encodeURIComponent(tipo));

/* ---------- laudos guardados no servidor: o laboratório envia ao e-mail da clínica, a clínica lê os dela ---------- */
const JSON_POST = corpo => ({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) });
export const clinicas = () => pedir('/api/clinicas').then(r => r.clinicas || []);
export const enviarLaudo = corpo => pedir('/api/laudos', JSON_POST(corpo));
export const marcarLaudoLido = id => pedir('/api/laudos/' + encodeURIComponent(id) + '/lido', { method: 'POST' });

/* laudo do servidor no mesmo formato dos exames locais, para as telas da clínica reaproveitarem os componentes */
export async function laudos() {
  const r = await pedir('/api/laudos');
  return (r.laudos || []).map(l => ({
    id: l.exame_id, laudoId: l.id, doenca: l.doenca, gene: l.gene, mudanca: l.mudanca, status: 'concluido',
    classe: l.classe_ia, classeFinal: l.classe_final || undefined, liberado: l.liberado, lido: l.lido, analise: l.analise || undefined,
    laudo: { decisao: l.decisao, classeFinal: l.classe_final, conclusao: l.conclusao, recomendacao: l.recomendacao, geneticista: l.geneticista }
  }));
}
