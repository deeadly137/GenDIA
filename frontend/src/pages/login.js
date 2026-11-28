import { $, session } from '../lib.js';
import { laco, listras } from './decor.js';
import * as api from '../api.js';

export function paginaLogin() {
  $('.login-hero').prepend(laco(), listras());
  const form = $('#form-login');
  const erro = $('#erro-login');
  const aviso = $('#aviso-login');
  const botao = form.querySelector('button[type="submit"]');

  // esta aba já entrou e o servidor ainda reconhece a sessão? vai direto para a Home
  const atual = session.get();
  if (atual) api.sessao(atual.tipo).then(() => location.replace('home.html')).catch(() => session.clear());

  if (new URLSearchParams(location.search).get('expirou')) {
    aviso.textContent = 'Sua sessão terminou. Entre novamente.';
    aviso.hidden = false;
  }

  const ver = $('#ver-senha');
  ver.addEventListener('click', () => {
    const mostrar = form.elements.senha.type === 'password';
    form.elements.senha.type = mostrar ? 'text' : 'password';
    ver.setAttribute('aria-pressed', String(mostrar));
    ver.setAttribute('aria-label', mostrar ? 'Ocultar senha' : 'Mostrar senha');
    ver.firstElementChild.className = mostrar ? 'fas fa-eye-slash' : 'fas fa-eye';
  });

  form.addEventListener('submit', async ev => {
    ev.preventDefault();
    const tipo = form.elements.tipo.value;
    const email = form.elements.email.value.trim();
    const senha = form.elements.senha.value;
    erro.textContent = '';
    if (!tipo) { erro.textContent = 'Escolha o tipo de conta.'; $('#tipo-clinica').focus(); return; }
    if (!/^\S+@\S+\.\S+$/.test(email)) { erro.textContent = 'Informe um e-mail válido, por exemplo nome@instituicao.gov.br.'; form.elements.email.focus(); return; }
    if (!senha) { erro.textContent = 'Informe a senha.'; form.elements.senha.focus(); return; }
    botao.disabled = true; botao.textContent = 'Entrando…';
    try {
      const s = await api.login(tipo, email, senha);
      session.set({ tipo: s.tipo, email: s.email });
      location.href = 'home.html';
    } catch (e) {
      form.elements.senha.value = '';
      erro.textContent = e.status === 401 ? 'E-mail, senha ou tipo de conta incorretos. Confira os dados e tente de novo.'
        : e.status === 429 ? 'Muitas tentativas. Aguarde alguns minutos e tente de novo.'
        : e.status === 0 ? 'Não foi possível falar com o servidor. Confira se a API está rodando (./run.sh).'
        : 'Não foi possível entrar agora. Tente novamente.';
      form.elements.senha.focus();
    } finally {
      botao.disabled = false; botao.textContent = 'Entrar';
    }
  });
}
