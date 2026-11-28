import './styles/variables.css';
import './styles/style.css';
import { h, $, announce, session, ACCOUNTS, applyPrefs, toggleContraste, exames } from './lib.js';
import * as api from './api.js';
import { paginaLogin } from './pages/login.js';
import { paginaHome } from './pages/home.js';
import { paginaGeneticista } from './pages/geneticista.js';
import { paginaClinica } from './pages/clinica.js';

/* logo: símbolo de infinito com traços de gene atrás dos arcos (decorativo; o nome vem ao lado) */
function logo() {
  const t = document.createElement('template');
  t.innerHTML = '<svg class="logo" viewBox="0 0 64 32" width="52" height="26" aria-hidden="true" focusable="false">' +
    '<g class="logo-genes" stroke-width="2.2" stroke-linecap="butt">' +
    '<path d="M10 6.2V25.8M16 5.6V26.4M22 7.4V24.6M54 6.2V25.8M48 5.6V26.4M42 7.4V24.6"/></g>' +
    '<path class="logo-laco" d="M32 16C22 2 4 2 4 16C4 30 22 30 32 16C42 2 60 2 60 16C60 30 42 30 32 16Z" fill="none" stroke-width="3" stroke-linejoin="round"/></svg>';
  return t.content.firstChild;
}

function barraAcessibilidade() {
  const p = applyPrefs();
  return h('div', { class: 'barra-a11y', role: 'group', 'aria-label': 'Ferramentas de acessibilidade' },
    h('button', {
      class: 'br-button circle small', type: 'button', id: 'btn-contraste', 'aria-pressed': String(!!p.contraste),
      'aria-label': 'Alternar alto contraste (atalho Alt+C)', title: 'Alto contraste (Alt+C)',
      onclick: e => e.currentTarget.setAttribute('aria-pressed', String(toggleContraste()))
    }, h('i', { class: 'fas fa-adjust', 'aria-hidden': 'true' })));
}

function itensMenu(s) {
  const itens = [['home.html', 'Início', 'fa-home']];
  if (s) itens.push([ACCOUNTS[s.tipo].pagina, s.tipo === 'clinica' ? 'Laudos recebidos' : 'Análise de variantes', s.tipo === 'clinica' ? 'fa-file-medical' : 'fa-dna']);
  return itens;
}

function montarCasca(pagina) {
  const s = session.get();
  const main = $('main');
  main.id = 'conteudo';
  main.setAttribute('tabindex', '-1');

  const skip = h('nav', { class: 'br-skiplink', 'aria-label': 'Atalhos de navegação' },
    h('a', { class: 'br-item', href: '#conteudo', accesskey: '1' }, 'Ir para o conteúdo ', h('span', { class: 'br-tag text ml-1' }, '1')),
    s && h('a', { class: 'br-item', href: '#menu-principal', accesskey: '2' }, 'Ir para o menu ', h('span', { class: 'br-tag text ml-1' }, '2')),
    h('a', { class: 'br-item', href: '#rodape', accesskey: '4' }, 'Ir para o rodapé ', h('span', { class: 'br-tag text ml-1' }, '4')));

  const cabecalho = h('header', { class: 'cabecalho' },
    h('div', { class: 'container-lg cab-linha' },
      h('a', { class: 'marca', href: s ? 'home.html' : 'index.html', 'aria-label': 'GenDIA – página inicial' }, logo(), h('span', { class: 'nome-app' }, 'Gen', h('span', { class: 'dia-d' }, 'D'), h('span', { class: 'dia-i' }, 'I'), h('span', { class: 'dia-a' }, 'A'))),
      h('div', { class: 'cab-acoes' },
        barraAcessibilidade(),
        s && h('span', { class: 'conta-atual' }, h('i', { class: 'fas fa-user-circle', 'aria-hidden': 'true' }), ' ', ACCOUNTS[s.tipo].rotulo),
        s && h('button', { class: 'br-button secondary small', type: 'button', onclick: async () => { await api.logout(); session.clear(); location.href = 'index.html'; } },
          h('i', { class: 'fas fa-sign-out-alt mr-1', 'aria-hidden': 'true' }), 'Sair'))),
    s && h('nav', { class: 'menu-principal', id: 'menu-principal', 'aria-label': 'Menu principal' },
      h('ul', { class: 'container-lg' },
        itensMenu(s).map(([href, txt, ic]) => h('li', {},
          h('a', { href, 'aria-current': href === pagina ? 'page' : false }, h('i', { class: `fas ${ic} mr-1`, 'aria-hidden': 'true' }), txt))))));

  const rodape = h('footer', { class: 'rodape', id: 'rodape' },
    h('div', { class: 'container-lg' },
      h('p', { class: 'aviso-decisao' }, h('i', { class: 'fas fa-user-md mr-1', 'aria-hidden': 'true' }), h('strong', {}, 'O geneticista decide. '), 'A IA é apoio à triagem e não define diagnóstico por si só.'),
      h('p', {}, h('strong', {}, 'Protótipo de demonstração.'), ' Não use para decisões clínicas reais. Dados de saúde são dados pessoais sensíveis (LGPD, Lei nº 13.709/2018); esta interface não pede nome nem CPF.'),
      h('p', {}, 'Referências: ',
        h('a', { href: 'https://www.gov.br/ds/', target: '_blank', rel: 'noopener' }, 'Design System gov.br'), ' · ',
        h('a', { href: 'https://www.gov.br/governodigital/pt-br/acessibilidade-e-usuario/acessibilidade-digital', target: '_blank', rel: 'noopener' }, 'Acessibilidade digital (eMAG/WCAG)'), ' · ',
        h('a', { href: 'https://www.gov.br/saude/pt-br/composicao/seidigi/rnds', target: '_blank', rel: 'noopener' }, 'RNDS – Ministério da Saúde'), ' · ',
        h('a', { href: 'https://vlibras.gov.br/', target: '_blank', rel: 'noopener' }, 'VLibras'))));

  const vivo = h('div', { id: 'aviso-vivo', class: 'sr-only', role: 'status', 'aria-live': 'polite' });
  document.body.prepend(vivo, cabecalho, skip);
  document.body.append(rodape);
}

function vlibras() {
  if (document.getElementById('vlibras-script')) return; // evita carregar o widget duas vezes
  document.body.append(h('div', { 'vw': '', class: 'enabled' },
    h('div', { 'vw-access-button': '', class: 'active' }),
    h('div', { 'vw-plugin-wrapper': '' }, h('div', { class: 'vw-plugin-top-wrapper' }))));
  const sc = h('script', { id: 'vlibras-script', src: 'https://vlibras.gov.br/app/vlibras-plugin.js' });
  sc.onload = () => { try { new window.VLibras.Widget('https://vlibras.gov.br/app'); } catch (e) { /* offline */ } };
  document.body.append(sc);
}

const PAGINAS = { login: paginaLogin, home: paginaHome, geneticista: paginaGeneticista, clinica: paginaClinica };

function iniciar() {
  applyPrefs();
  montarCasca(location.pathname.split('/').pop() || 'index.html');
  vlibras();
  const pagina = PAGINAS[document.body.dataset.page];
  if (pagina) pagina();
  // o servidor é quem manda: sem sessão válida (cookie), volta para o login
  if (document.body.dataset.page !== 'login' && session.get()) {
    api.sessao().then(srv => { if (srv.tipo !== session.get()?.tipo) { session.clear(); location.replace('index.html'); } }).catch(e => { if (e.status === 401) { session.clear(); location.replace('index.html?expirou=1'); } });
  }
  document.addEventListener('keydown', ev => {
    if (ev.altKey && ev.key.toLowerCase() === 'c') { ev.preventDefault(); const b = $('#btn-contraste'); if (b) b.click(); }
  });
}
window.GenDIA = { resetDemo() { exames.reset(); location.reload(); }, announce };

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
else iniciar();
