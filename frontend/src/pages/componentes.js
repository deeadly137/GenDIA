import { h, announce, copiar } from '../lib.js';
import { ptNum } from '../textos.js';

/* usado só se a API não enviar o texto; segue a mesma regra de segurança do back-end */
const CONDUTA_PADRAO = 'Não interrompa, reduza nem ajuste a insulina por causa deste resultado. ' +
  'converse com o médico que acompanha o paciente sobre os próximos passos. Este resultado é uma triagem de apoio e não define diagnóstico por si só.';

/* quadro "Conduta segura": sempre visível junto de qualquer análise ou laudo */
export function blocoConduta(texto) {
  return h('section', { class: 'conduta-segura', 'aria-labelledby': 'h-conduta-' + blocoConduta.n },
    h('h3', { id: 'h-conduta-' + blocoConduta.n++, class: 'text-up-01 m-0' }, h('i', { class: 'fas fa-shield-alt mr-1', 'aria-hidden': 'true' }), 'Conduta segura'),
    h('p', { class: 'mb-0' }, texto || CONDUTA_PADRAO));
}
blocoConduta.n = 0;

/* resumo para o médico, com botão Copiar e etiqueta "gerado por IA" quando veio da DIA (Gemini ou Devin) */
export function blocoResumo(analise) {
  const geradoPorIA = ['gemini', 'devin'].includes(analise.fonteResumo);
  const texto = ptNum(analise.resumoMedico) || 'Resumo indisponível para esta análise.';
  const status = h('span', { class: 'sr-only', role: 'status', 'aria-live': 'polite' });
  const botao = h('button', {
    class: 'br-button secondary small', type: 'button',
    onclick: async () => {
      const ok = await copiar(texto);
      status.textContent = ok ? 'Resumo copiado.' : 'Não foi possível copiar. Selecione o texto e copie manualmente.';
      announce(status.textContent);
    }
  }, h('i', { class: 'fas fa-copy mr-1', 'aria-hidden': 'true' }), 'Copiar resumo');
  return h('section', { class: 'resumo-medico', 'aria-label': 'Resumo para o médico' },
    h('div', { class: 'resumo-topo' },
      h('h3', { class: 'text-up-01 m-0' }, 'Resumo para o médico'),
      geradoPorIA
        ? h('span', { class: 'br-tag status info' }, h('i', { class: 'fas fa-robot', 'aria-hidden': 'true' }), ' Gerado por IA')
        : h('span', { class: 'br-tag status info' }, h('i', { class: 'fas fa-file-alt', 'aria-hidden': 'true' }), ' Texto pronto')),
    h('p', { class: 'texto-resumo' }, texto),
    h('div', {}, botao, status));
}
