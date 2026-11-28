import { $, session } from '../lib.js';

export function paginaLogin() {
  if (session.get()) { location.replace('home.html'); return; }
  const form = $('#form-login');
  const erro = $('#erro-login');
  form.addEventListener('submit', ev => {
    ev.preventDefault();
    const tipo = form.elements.tipo.value;
    const email = form.elements.email.value.trim();
    erro.textContent = '';
    if (!tipo) { erro.textContent = 'Escolha o tipo de conta.'; $('#tipo-clinica').focus(); return; }
    if (!/^\S+@\S+\.\S+$/.test(email)) { erro.textContent = 'Informe um e-mail válido, por exemplo nome@instituicao.gov.br.'; form.elements.email.focus(); return; }
    session.set({ tipo, email });
    location.href = 'home.html';
  });
}
