/* Textos para o usuário: troca jargão técnico da API por frases claras e usa vírgula decimal. */

/* "0.517" vira "0,517" (só quando há dígito dos dois lados do ponto; "p.Ala454Glu" fica como está) */
export const ptNum = texto => String(texto ?? '').replace(/(\d)\.(\d)/g, '$1,$2');

const NOMES = {
  BA1: 'Muito comum na população (BA1)',
  BA1_AbraOM: 'Muito comum em brasileiros (BA1)',
  BS1: 'Mais frequente que o esperado na população (BS1)',
  BS1_AbraOM: 'Mais frequente que o esperado em brasileiros (BS1)',
  PM2_Supporting: 'Rara ou ausente nas populações (PM2)',
  PP3_Moderate: 'Previsão de dano à proteína (PP3)',
  BP4_Moderate: 'Previsão de pouco dano à proteína (BP4)',
  PP3_BP4_indeterminado: 'Previsão de proteína inconclusiva (PP3/BP4)',
  frequencia_intermediaria: 'Frequência populacional intermediária',
  frequencia_nao_avaliada: 'Frequência populacional não avaliada'
};

/* nome legível de um fator/critério; códigos desconhecidos aparecem sem os sublinhados */
export const nomeCriterio = codigo => NOMES[codigo] ?? String(codigo).replace(/_/g, ' ');
