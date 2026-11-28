/* Utilitários comuns: DOM, armazenamento, sessão, exames locais e preferências. */

export const store = {
  get(area, key, fallback) {
    try { const v = window[area].getItem(key); return v ? JSON.parse(v) : fallback; } catch (e) { return fallback; }
  },
  set(area, key, value) {
    try { window[area].setItem(key, JSON.stringify(value)); } catch (e) { /* modo privado */ }
  },
  del(area, key) { try { window[area].removeItem(key); } catch (e) { /* ignora */ } }
};

export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    el.append(c.nodeType ? c : document.createTextNode(String(c)));
  }
  return el;
}
export const $ = (sel, root) => (root || document).querySelector(sel);
export const fmtData = iso => iso ? new Date(iso + 'T12:00:00').toLocaleDateString('pt-BR') : '—';
export const fmtPct = v => (v == null ? '—' : (v * 100).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '%');
export const fmtEscore = v => (v == null ? '—' : v.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
export const fmtTempo = ms => (ms < 1000 ? `${Math.max(1, Math.round(ms))} ms` : `${(ms / 1000).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`);

export function announce(msg) {
  const live = $('#aviso-vivo');
  if (live) { live.textContent = ''; setTimeout(() => { live.textContent = msg; }, 50); }
}

/* ---------- classes devolvidas pela API (sempre texto + ícone, nunca só cor) ---------- */
export const CLASSES = {
  provavelmente_patogenica: { texto: 'Provavelmente patogênica', icone: 'fa-exclamation-triangle', cls: 'danger' },
  vus_mantida: { texto: 'VUS mantida', icone: 'fa-question-circle', cls: 'warning' },
  provavelmente_benigna: { texto: 'Provavelmente benigna', icone: 'fa-check-circle', cls: 'success' },
  inconclusivo: { texto: 'Inconclusivo', icone: 'fa-question-circle', cls: 'warning' }
};
export function classeTag(classe) {
  const c = CLASSES[classe] || { texto: classe || 'Sem classe', icone: 'fa-question-circle', cls: 'info' };
  return h('span', { class: `br-tag status ${c.cls}` }, h('i', { class: `fas ${c.icone}`, 'aria-hidden': 'true' }), ' ', c.texto);
}
export function statusTag(status) {
  return status === 'concluido'
    ? h('span', { class: 'br-tag status success' }, h('i', { class: 'fas fa-check-circle', 'aria-hidden': 'true' }), ' Laudo enviado')
    : h('span', { class: 'br-tag status warning' }, h('i', { class: 'fas fa-hourglass-half', 'aria-hidden': 'true' }), ' Aguardando laudo');
}

/* decisão do geneticista (o que a clínica vê), nunca a sugestão da IA; laudos antigos caem na decisão registrada */
export function classeDecidida(ex) {
  if (ex.classeFinal) return ex.classeFinal;
  const d = ex.laudo && ex.laudo.decisao;
  return d === 'concordo' ? ex.classe : d === 'inconclusivo' ? 'inconclusivo' : null;
}

/* ---------- conta e sessão (demonstração, sem autenticação real) ---------- */
export const ACCOUNTS = {
  clinica: { rotulo: 'Clínica', pagina: 'clinica.html' },
  laboratorio: { rotulo: 'Laboratório geneticista', pagina: 'geneticista.html' }
};
export const session = {
  get() { return store.get('sessionStorage', 'gendia.session', null); },
  set(s) { store.set('sessionStorage', 'gendia.session', s); },
  clear() { store.del('sessionStorage', 'gendia.session'); }
};
export function requireRole(roles) {
  const s = session.get();
  if (!s) { location.replace('index.html'); return null; }
  if (roles && !roles.includes(s.tipo)) { location.replace('home.html'); return null; }
  return s;
}

/* ---------- exames: criados a partir de análises reais da API, guardados no navegador ---------- */
const KEY_EXAMES = 'gendia.exames';
export const normalizarEmail = e => String(e || '').trim().toLowerCase();
export const exames = {
  all() { return store.get('localStorage', KEY_EXAMES, []); },
  save(list) { store.set('localStorage', KEY_EXAMES, list); },
  reset() { store.del('localStorage', KEY_EXAMES); },
  /* registra a análise como exame "aguardando laudo"; reaproveita um exame aberto da mesma variante */
  registrar(gene, mudanca, analise, doenca = 'mody') {
    const list = this.all();
    let ex = list.find(e => e.status === 'aguardando' && e.gene === gene && e.mudanca === mudanca);
    if (!ex) {
      ex = { id: 'EX-' + String(list.length + 1).padStart(4, '0'), doenca, gene, mudanca, status: 'aguardando', criado: hoje(), lido: false };
      list.push(ex);
    }
    ex.classe = analise.classe;
    ex.analise = analise;
    this.save(list);
    return ex;
  },
  /* laudos concluídos que uma clínica pode ver: os enviados ao e-mail dela (laudos antigos, sem destino, aparecem para todas) */
  daClinica(email) {
    const eu = normalizarEmail(email);
    return this.all().filter(e => e.status !== 'concluido' || !e.clinicaEmail || e.clinicaEmail === eu);
  },
  assinar(id, laudo, clinicaEmail) {
    const list = this.all();
    const ex = list.find(e => e.id === id);
    if (!ex) return null;
    ex.status = 'concluido'; ex.liberado = hoje(); ex.lido = false; ex.laudo = laudo;
    ex.clinicaEmail = normalizarEmail(clinicaEmail);
    ex.classeFinal = laudo.classeFinal;
    this.save(list);
    return ex;
  },
  marcarLido(id) {
    const list = this.all();
    const ex = list.find(e => e.id === id);
    if (ex && !ex.lido) { ex.lido = true; this.save(list); }
  }
};
function hoje() { return new Date().toISOString().slice(0, 10); }

/* ---------- copiar para a área de transferência ---------- */
export async function copiar(texto) {
  try {
    await navigator.clipboard.writeText(texto);
    return true;
  } catch (e) {
    const ta = h('textarea', { class: 'sr-only', 'aria-hidden': 'true' }, texto);
    document.body.append(ta); ta.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch (e2) { /* sem suporte */ }
    ta.remove();
    return ok;
  }
}

/* ---------- preferências (alto contraste; o zoom do texto é Ctrl + / Ctrl -) ---------- */
const KEY_PREFS = 'gendia.prefs';
export function applyPrefs() {
  const p = store.get('localStorage', KEY_PREFS, { contraste: false });
  document.documentElement.classList.toggle('alto-contraste', !!p.contraste);
  return p;
}
export function toggleContraste() {
  const p = store.get('localStorage', KEY_PREFS, { contraste: false });
  p.contraste = !p.contraste;
  store.set('localStorage', KEY_PREFS, p);
  applyPrefs();
  return p.contraste;
}
