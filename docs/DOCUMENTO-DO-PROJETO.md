# Documento do Projeto — GenDIA

Texto de apoio para o formulário de submissão do Hack IA Brasil 2026.
Os detalhes, o passo a passo para testar e as referências (R1 a R12) estão no
[README](../README.md); a parte técnica, na [referência técnica](REFERENCIA-TECNICA.md).

## Identificação

- **Projeto:** GenDIA — triagem de variantes genéticas com filtro brasileiro (para qualquer doença genética; exemplo implementado: diabetes MODY)
- **Track:** Saúde
- **Repositório:** https://github.com/deeadly137/GenDIA
- **Versão online:** https://gendia-ochre.vercel.app (laboratorio@gendia.demo ou clinica@gendia.demo, senha gendia-demo-2026)
- **Equipe:** Alane, Gustavo, João e Laura

## Resumo (para o campo "Descrição do projeto")

Em qualquer doença genética, quando o exame de um paciente volta com uma
**variante de significado incerto (VUS)**, o diagnóstico não fecha e o
tratamento e o aconselhamento da família ficam em suspenso. No diabetes
genético (MODY), exemplo que implementamos, o paciente pode seguir com o
tratamento errado. Interpretar uma VUS à mão leva cerca de 30 minutos [R1], o
Brasil tem 376 médicos com título em Genética Médica [R2], e as bases de
referência quase não têm brasileiros [R4]. O GenDIA é uma ferramenta para o
geneticista do laboratório ou do serviço de referência em doenças raras: ele
recebe a fila de VUS já ordenada por prioridade, vê para cada variante os
critérios ACMG/AMP aplicados, com o AlphaMissense (IA de proteína) e a
frequência no gnomAD e no **ABraOM** (genomas de brasileiros), e um resumo em
português claro para o médico. **A IA sugere; o geneticista decide e assina.**
No exemplo com os 7 genes de MODY, a fila inteira de 2.441 VUS é organizada em
menos de 0,1 s.

## Problema, causa, solução e impacto

- **Problema (o dano):** pacientes com variante incerta ficam sem diagnóstico
  por meses ou anos. VUS que chegam a ser reclassificadas levam em média
  30,7 meses até virarem benignas e 22,4 até virarem patogênicas [R3]. No
  MODY, isso pode significar tratamento com insulina quando um comprimido
  bastaria.
- **Causa que atacamos:** a interpretação manual é lenta, há poucos
  geneticistas e as referências populacionais têm poucos brasileiros (78% dos
  participantes de grandes estudos genéticos eram de ascendência europeia até
  2019 [R4]).
- **Solução:** um motor de evidências sem treino (regras ACMG/AMP) que usa o
  AlphaMissense com os cortes calibrados pelo ClinGen [R5] e a frequência no gnomAD
  e no ABraOM [R6][R8]; uma fila de reanálise por prioridade; e o resumo para o médico
  escrito pela DIA (Devin ou Gemini), com texto pronto se a API falhar.
- **Impacto esperado (medido no problema):** menos tempo até a decisão sobre
  cada VUS. Estimativa: 2.441 VUS × ~30 min ≈ 1.200 horas de trabalho manual,
  organizadas em segundos para revisão humana. *Estimativa, não medição em
  serviço real; o tempo por VUS vem de estudo em genes de câncer [R1], não de
  MODY.*

## Para quem

- **Usa:** geneticista ou analista do laboratório ou do Serviço de Referência
  em Doenças Raras (SRDR).
- **Recebe:** o médico do serviço de referência que acompanha o paciente, pelo
  resumo anexado ao laudo. No SUS, o laudo do exoma vai do laboratório nacional
  para o SRDR, não para a UBS (Nota Informativa 3/2026 do MS [R10]).

## O que tem de inovador

- **Filtro brasileiro:** a frequência no ABraOM entra no cálculo. Exemplo real
  da demo: **HNF1B p.Ala531Pro** é VUS sem o ABraOM e passa a provavelmente
  benigna com ele, porque aparece em 4 de 2.342 alelos brasileiros [R6].
- **IA explicável e conservadora:** cada sugestão mostra os critérios e os
  pontos; o motor nunca confirma "patogênica" sozinho.
- **Serve a qualquer doença genética:** o método (critérios ACMG/AMP, predição
  de dano e frequência populacional) não depende do MODY; ligar outra doença
  exige incluir a base de variantes e revisar os limiares do motor.
- **Sem treino:** usa modelos e calibrações já publicados, então não depende de
  dados de pacientes para treinar.

## Aplicação real

- Encaixa no fluxo que já existe: o SRDR anexa o resumo ao laudo e à
  contrarreferência. **Não há integração com e-SUS, PEC ou RNDS**; uma saída em
  FHIR é proposta para o próximo passo.
- Escala possível: desde fevereiro de 2026 o SUS oferece o exoma completo, com
  laboratório nacional e rede de serviços de referência em doenças raras em
  expansão pelos estados (Nota Informativa 3/2026 do MS; Agência Brasil,
  26/02/2026). Referências [R10][R11] no README.

## O que funciona hoje (demo)

- Análise de uma variante com comparação sem × com ABraOM, critérios, escore
  (não é probabilidade) e conduta segura (nunca orienta parar ou ajustar a
  insulina).
- Fila de VUS ordenada por prioridade de reanálise.
- Laudo assinado pelo geneticista e enviado à clínica, que vê a decisão dele.
- Validação sem treino em 976 variantes já classificadas no ClinVar [R12] (é só
  gabarito): 7 patogênicas (0,8%) sugeridas como benignas. Detalhes e
  limites no README.
- Testes automáticos e execução em um comando (`./run.sh`).

## Limitações

- Desenhada para qualquer doença genética, mas só o MODY (7 genes) está
  implementado e validado; as demais exigem base de variantes e revisão dos
  limiares (hoje do ClinGen Monogenic Diabetes VCEP).
- Só variantes missense; stop-gain e start-loss ficam fora.
- Poucas benignas no gabarito (75), o que limita as métricas de especificidade.
- O escore é pontuação normalizada, não probabilidade; é apoio à triagem, não
  laudo.
- Os laudos da demo ficam no navegador e as contas são de demonstração; sem
  integração com e-SUS, PEC ou RNDS.

## IAs, modelos e APIs usados

- **No produto:** AlphaMissense (Google DeepMind, escores pré-calculados) na Gen,
  e Devin (Cognition) ou Gemini (`gemini-3.6-flash`, Google) na DIA. O ESM-2 não é usado.
- **No desenvolvimento:** agentes do OpenBot (GLM-5.3, Kimi K2.7 Code,
  DeepSeek V4.1 Flash, Claude), Claude Code e Devin.
- **Dados:** ClinVar [R12] (gabarito), gnomAD v4 [R8] e ABraOM [R6].
- **Variáveis de ambiente:** nenhuma é obrigatória; `DEVIN_API_KEY` ou
  `GEMINI_API_KEY` ligam a DIA (README, seção 6).

## Checklist da submissão (prazo: 28/11, 16h00)

- [ ] Nome do projeto e track
- [ ] Link do GitHub com README e passo a passo para rodar
- [ ] Vídeo da demo (link)
- [ ] Descrição do projeto (resumo acima)
- [ ] Slides (opcional)
