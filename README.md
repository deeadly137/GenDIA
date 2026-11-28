# GenDIA — triagem de variantes genéticas com filtro brasileiro

> **Para qualquer doença genética; o diabetes MODY é o exemplo implementado** · Track Saúde · Hack IA Brasil 2026
> **A IA sugere; o geneticista decide e assina.**

![Capa do GenDIA](docs/capa/capa.png)

|   |   |
|---|---|
| **Versão online** | https://gendia-ochre.vercel.app |
| **Contas de demonstração** | `laboratorio@gendia.demo` (analisa) e `clinica@gendia.demo` (recebe laudos) · senha `gendia-demo-2026` |
| **Caso da demo** | **HNF1B p.Ala531Pro**, o 1º botão de exemplo |
| **Equipe** | Alane, Gustavo, João e Laura |
| **Licença** | MIT (código); dados de terceiros seguem as licenças em [`docs/REFERENCIA-TECNICA.md`](docs/REFERENCIA-TECNICA.md#licenças) |

## Sumário

1. [O que é](#1-o-que-é)
2. [Impacto](#2-impacto)
3. [Inovação](#3-inovação)
4. [Aplicação real](#4-aplicação-real)
5. [Execução técnica](#5-execução-técnica)
6. [Passo a passo para testar](#6-passo-a-passo-para-testar)
7. [Ferramentas, modelos e APIs](#7-ferramentas-modelos-e-apis)
8. [Limitações](#8-limitações)
9. [Documentação](#9-documentação)

---

## 1. O que é

**Problema.** Em qualquer doença genética, quando o exame do paciente volta com
uma **variante de significado incerto (VUS)**, o diagnóstico não fecha e o
tratamento e o aconselhamento da família ficam em suspenso. Exemplo que
implementamos: no diabetes genético (MODY), o paciente pode seguir com o
tratamento errado (insulina quando um comprimido bastaria).

**Dor.** Interpretar uma VUS à mão leva cerca de **30 minutos** (mediana; 60 min para a
primeira do gene) [[R1]](#referências); o Brasil tem **376 médicos com título em
Genética Médica** [[R2]](#referências); as VUS que chegam a ser reclassificadas
levam em média **30,7 meses** até virarem benignas e 22,4 até virarem
patogênicas [[R3]](#referências); e as bases de referência quase não têm
brasileiros: até 2019, **78%** dos participantes de grandes estudos genéticos
eram de ascendência europeia [[R4]](#referências).

**Produto.** O **GenDIA** é uma ferramenta web para o geneticista do laboratório
ou do serviço de referência em doenças raras. O método vale para qualquer
doença genética (critérios ACMG/AMP, predição de dano da proteína e frequência
populacional, com o filtro brasileiro); **MODY é o exemplo que implementamos
de ponta a ponta**, com 7 genes. Ele recebe a **fila de VUS já
ordenada por prioridade de reanálise** e, para cada variante, mostra:

- os **critérios ACMG/AMP** aplicados e os pontos de cada um (auditável);
- a predição de dano do **AlphaMissense** e a frequência no **gnomAD** e no
  **ABraOM** (genomas de brasileiros), com a comparação **sem × com ABraOM**;
- um **resumo em português claro para o médico** que acompanha o paciente;
- uma **conduta segura** fixa (nunca orienta parar ou ajustar insulina).

**Como resolve a dor.** A IA faz a triagem e a redação em segundos; o
geneticista gasta o tempo só onde importa (revisar, decidir, assinar). O filtro
brasileiro corrige o viés das referências europeias.

Duas IAs, dois papéis:

| IA | Papel |
|---|---|
| **Gen** (motor de evidências + AlphaMissense) | analisa a variante e a classifica de forma conservadora |
| **DIA** (Devin ou Gemini) | explica o resultado ao médico em linguagem clara |

## 2. Impacto

- **Quem tem o problema:** pacientes de doenças genéticas com VUS no exame (no exemplo, suspeita de MODY); o
  geneticista sobrecarregado (poucos profissionais para muitas variantes); o
  médico do serviço de referência, que recebe um laudo que não conclui.
- **O quanto muda:** no exemplo MODY, a fila inteira de **2.441 VUS** dos 7 genes é
  organizada e priorizada em **66–88 ms**; uma variante é analisada em
  **cerca de 2 ms**. Estimativa: 2.441 VUS × ~30 min ≈ **1.200 horas** de
  trabalho manual viram uma lista priorizada para revisão humana.
  *Estimativa, não medição em serviço real; o tempo por VUS vem de estudo em
  genes de câncer, não de MODY.*
- **Exemplo (MODY):** um diagnóstico correto pode trocar a insulina por
  comprimido e permitir o rastreio da família.
- **Equidade:** o ABraOM faz a ferramenta enxergar a população brasileira. Na
  demo, **HNF1B p.Ala531Pro** é VUS sem o ABraOM e passa a *provavelmente
  benigna* com ele (aparece em 4 de 2.342 alelos brasileiros do ABraOM [[R6]](#referências)).

## 3. Inovação

- **Filtro populacional brasileiro dentro do motor.** A frequência no ABraOM
  entra no cálculo ACMG (critérios `BA1_AbraOM`/`BS1`), e a tela mostra lado a
  lado o resultado com e sem ele. O ABraOM muda a classe de 2 variantes na base
  atual (HNF1B p.Ala531Pro e HNF1A p.Thr82Met).
- **IA que não seria possível sem IA, e que continua auditável.** O
  AlphaMissense (aprendizado profundo sobre proteínas) vira evidência PP3/BP4
  com os cortes calibrados pelo ClinGen [[R5]](#referências). A
  IA generativa só escreve; a decisão vem de regras que o geneticista já usa.
- **Conservadora por desenho.** O motor nunca confirma "patogênica" sozinho e só
  sugere benigna com pontos ≤ −2 ou BA1. A conduta segura é fixa e nunca mexe
  em insulina.
- **Sem treino, sem dados de pacientes.** Usa modelos e calibrações já
  publicados; nada de dado sensível para treinar.
- **Resiliente.** Se a API de IA falha, cai para um texto pronto determinístico;
  se o motor falta, cai para um fallback identificado no cabeçalho
  `X-Mody-Modelo`. A tela nunca fica vazia.
- **Acessível.** Alto contraste, skip links, VLibras (Libras) em todas as telas
  e impressão do laudo, com tokens de cor do Design System gov.br.

## 4. Aplicação real

- **Quem usa:** geneticista ou analista do laboratório ou do Serviço de
  Referência em Doenças Raras (SRDR). **Quem recebe:** o médico do serviço de
  referência, por um resumo simples anexado ao laudo. No SUS, o laudo do exoma
  vai do laboratório nacional para o SRDR (Nota Informativa 3/2026 do MS [[R10]](#referências)).
- **Fluxo:** laboratório entra → vê a fila priorizada → analisa a variante →
  revisa critérios e resumo → assina o laudo → a clínica recebe com a conduta
  segura.
- **Caminho para crescer:** desde fevereiro de 2026 o SUS oferece o exoma
  completo, com laboratório nacional e rede de serviços de referência em doenças
  raras em expansão pelos estados [[R10]](#referências)[[R11]](#referências). Próximos
  passos: ligar outras doenças genéticas (basta incluir os genes e as frequências na base; o seletor de doenças da tela já lista as demais como "Em breve"),
  incluir variantes não missense, e saída em FHIR para integrar com e-SUS, PEC e
  RNDS. **Essas integrações não foram feitas.**
- **Implantação simples:** roda como uma função Python (Vercel) ou com um
  comando local; os dados já vêm no repositório.

## 5. Execução técnica

```
┌─────────────┐   /api/analisar   ┌────────────────────────┐
│ Frontend    │ ────────────────▶ │ FastAPI (src/api)      │
│ Vite + JS   │   /api/fila       │  ├ dados.py (3.469 var.)│
│ (web/dist)  │ ◀──────────────── │  ├ motor ACMG (src/modelo)│ ← Gen
└─────────────┘                   │  └ resumo.py ───────────┼──▶ DIA (Devin / Gemini)
                                  └────────────────────────┘      └ fallback: texto pronto
```

- **De ponta a ponta:** login → fila → análise → resumo da DIA → laudo →
  clínica. O build do front está versionado em `web/dist`, então **não precisa
  de Node** para rodar.
- **Testes:** 70 automáticos (API, dados, login e motor), que **nunca exigem
  chave de IA** (`./run.sh teste`).
- **Validação do motor** (sem treino; o ClinVar serve só de gabarito), de
  `src/modelo/metricas.json` e `GET /api/metricas`:

| Conjunto | Variantes | Concordância de direção | Sensibilidade (tende a patogênica) | Especificidade (benigna) | Mantidas como VUS | Erros graves (patogênica → benigna) |
|---|---|---|---|---|---|---|
| Todas as rotuladas | 976 (901 P/LP, 75 B/LB) | 92,6% | 47,2% | 65,3% | 94,3% | 7 (0,8%) |
| Avaliadas a partir de 2025 | 373 | 93,0% | 45,8% | 81,1% | 90,9% | 4 (1,2%) |

  A sensibilidade é baixa de propósito: o modo conservador prefere manter VUS a
  arriscar um erro grave. Poucas benignas no gabarito (75) limitam a
  especificidade.
- **Dados:** 3.469 variantes missense válidas de 7 genes (**GCK, HNF1A, HNF4A,
  HNF1B, INS, ABCC8, KCNJ11**), GRCh38, com AC/AN do gnomAD e do ABraOM. O que
  ficou de fora e o motivo está em `data/quarentena.tsv`.
- **Segurança:** senhas só como hash PBKDF2-HMAC-SHA256 com salt, cookie de
  sessão assinado (`HttpOnly`, `SameSite=Lax`), bloqueio após 5 erros em 5 min.
  As contas são de demonstração; os laudos da demo ficam no navegador.

## 6. Passo a passo para testar

### Opção A — versão online (sem instalar nada)

1. Abra https://gendia-ochre.vercel.app
2. Entre com `laboratorio@gendia.demo` e a senha `gendia-demo-2026`.
3. Siga o [roteiro de teste](#roteiro-de-teste-5-minutos) abaixo.

### Opção B — rodar do zero na sua máquina

**Requisitos:** Python 3.13+ (testado no 3.13), `git` e internet só na primeira
execução (para instalar as dependências em um ambiente `.venv/` dentro do
projeto). **Não precisa de Node, banco de dados nem de baixar bases externas:**
os dados já estão em `data/`.

**Linux ou macOS**

```bash
git clone https://github.com/deeadly137/hackai.git
cd hackai
./run.sh            # cria o .venv, instala as dependências e sobe a API em :8000
```

Abra http://localhost:8000. Para só rodar os testes:

```bash
./run.sh teste      # esperado: 70 passed, 1 skipped
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/deeadly137/hackai.git
cd hackai
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest tests -q                          # testes (opcional)
$env:GENDIA_AUTH = "1"                                             # liga o login, como o run.sh
.venv\Scripts\python -m uvicorn src.api.app:app --port 8000      # abre em http://localhost:8000
```

### Variáveis de ambiente

**Nenhuma é obrigatória para testar.** Sem chave de IA, o resumo para o médico
usa o texto pronto (`fonte_relatorio: "texto_pronto"`) e todo o resto funciona.

| Variável | Para quê | Padrão |
|---|---|---|
| `DEVIN_API_KEY` | liga a DIA com o **Devin** (chave `apk_`) | sem chave → texto pronto |
| `GEMINI_API_KEY` | liga a DIA com o **Gemini** (`gemini-3.6-flash`) | sem chave → texto pronto |
| `MODY_DIA_PROVEDOR` | `devin` ou `gemini` | `devin` (se só uma chave existir, usa ela) |
| `GENDIA_AUTH` | `1` liga o login | `./run.sh` já liga; sem ele os endpoints ficam abertos |
| `GENDIA_SEGREDO` | segredo fixo das sessões | **obrigatório só na Vercel** |
| `MODY_GEMINI_DESATIVADO` | `1` força o texto pronto | desligado |

Exemplo para testar a DIA de verdade:

```bash
DEVIN_API_KEY="apk_..." ./run.sh        # ou: GEMINI_API_KEY="..." MODY_DIA_PROVEDOR=gemini ./run.sh
```

Com chave, o primeiro resumo de uma variante nova leva cerca de 17 s (Devin);
os 3 primeiros exemplos são preparados em segundo plano ao subir a API, e o
resultado fica em memória (caso aquecido: ~0,02 s). Demais variáveis e
detalhes: [`docs/REFERENCIA-TECNICA.md`](docs/REFERENCIA-TECNICA.md).

### Roteiro de teste (5 minutos)

1. **Entrar como laboratório** (`laboratorio@gendia.demo`).
2. **Analisar uma variante:** na tela do geneticista, clique no **1º exemplo
   (HNF1B p.Ala531Pro)**. Confira: classe *VUS sem ABraOM* → *provavelmente
   benigna com ABraOM*, lista de critérios com pontos, quadro **Conduta segura**
   e o **resumo para o médico** (botão *Copiar*).
3. **Testar outra variante:** `GCK p.Ala454Glu` (forte suspeita computacional,
   mas permanece VUS) e `ABCC8 p.Ala1369Ser` (64,7% no gnomAD, provavelmente
   benigna). Também dá para digitar gene + mudança.
4. **Abrir a fila de VUS:** 2.441 variantes ordenadas por prioridade de
   reanálise.
5. **Emitir o laudo** e **entrar como clínica** (`clinica@gendia.demo`, em outra
   janela ou após sair): o laudo recebido aparece com a conduta segura.
6. **Acessibilidade:** `Alt+C` alterna o alto contraste; o VLibras aparece em
   todas as telas.
7. **Pela API** (sem login, rode local com `GENDIA_AUTH=0 ./run.sh`):

```bash
curl -s localhost:8000/api/analisar -H 'content-type: application/json' \
  -d '{"gene":"HNF1B","mudanca":"p.Ala531Pro"}'
curl -s "localhost:8000/api/fila?limite=3"
curl -s localhost:8000/api/metricas
```

**Solução de problemas.** Porta 8000 ocupada: encerre o processo que a usa.
`python3.13` ausente: o `run.sh` cai para o `python3`; se der erro de versão,
instale o Python 3.13. Tela do front: para alterar o código, use
`cd frontend && npm install && npm run dev` (opcional; o build já vem pronto).

## 7. Ferramentas, modelos e APIs

**No produto** (o que roda para o usuário):

| Ferramenta | Uso |
|---|---|
| **AlphaMissense** (Google DeepMind) | escores pré-calculados de dano na proteína; entram nos critérios PP3/BP4, calibrados pelo ClinGen |
| **Devin** (Cognition, API v1) ou **Gemini** (`gemini-3.6-flash`, Google GenAI) | a DIA: escreve o resumo para o médico, em texto simples e sem afirmar diagnóstico |
| **gnomAD v4** e **ABraOM** (Naslavsky et al. 2022) | frequência populacional global e brasileira |
| **ClinVar** | só gabarito para validar o motor |
| **FastAPI**, Uvicorn, Pydantic, pandas | API em Python |
| **Vite** + JavaScript puro, VLibras | interface |
| **Vercel** | hospedagem (função Python) |

O motor de evidências é feito de **regras ACMG/AMP**, não é um modelo treinado.
O ESM-2 **não é usado**: a coluna `esm_delta` existe nos dados, mas o motor não
a lê.

**No desenvolvimento** (código, testes e documentação): agentes do **OpenBot**
(GLM-5.3, Kimi K2.7 Code, DeepSeek V4.1 Flash, Claude Opus 5.5 e Haiku 5.5),
**Claude Code** e **Devin**.

## 8. Limitações

- A ferramenta foi desenhada para qualquer doença genética, mas **só MODY (7 genes) está implementado e validado**; as demais exigem incluir a base de variantes e revisar os limiares do motor, que hoje seguem o ClinGen Monogenic Diabetes VCEP.
- **Só variantes missense**; stop-gain e perda do códon inicial ficam fora.
- Poucas benignas no gabarito (75), o que limita a especificidade medida.
- O `escore` é pontuação normalizada, **não é probabilidade**.
- Ferramenta de **apoio à triagem, não laudo**.
- Contas de demonstração. O laboratório envia o laudo ao e-mail de uma clínica cadastrada
  (`POST /api/laudos`) e a clínica lê só os laudos da própria conta (`GET /api/laudos`). Os laudos
  ficam em `data/laudos.json` (fora do git, sem banco de dados); os exames em análise ficam no
  navegador do laboratório. Sem integração com prontuário, e-SUS ou RNDS.
- O tempo manual por VUS (~30 min) vem de genes de câncer.
- ABraOM: **uso acadêmico, não comercial**; os arquivos brutos não ficam no repo.

## 9. Documentação

- [`docs/REFERENCIA-TECNICA.md`](docs/REFERENCIA-TECNICA.md) — endpoints,
  contratos da API, arquitetura, DIA, publicação na Vercel, licenças e login.
- [`docs/DOCUMENTO-DO-PROJETO.md`](docs/DOCUMENTO-DO-PROJETO.md) — texto para o
  formulário de submissão (descrição, problema, dor, produto).
- [`src/modelo/README.md`](src/modelo/README.md) — motor de evidências.
- [`docs/QUALIDADE-DADOS.md`](docs/QUALIDADE-DADOS.md) e
  [`docs/pesquisa/`](docs/pesquisa/) — qualidade dos dados e pesquisa de causa e fluxo.

---

## Referências

Todas verificadas (DOI resolvido ou página acessada em 28/11/2026).

| # | Referência | Usada para |
|---|---|---|
| R1 | Kim YC, et al. *Prevalence of pathogenic/likely pathogenic variants in the 24 cancer genes of the ACMG Secondary Findings v2.0*. Genome Med 2018. [doi:10.1186/s13073-018-0607-5](https://doi.org/10.1186/s13073-018-0607-5) | tempo de interpretação de uma VUS (mediana de 30 min; 60 min para a primeira do gene). Medido em genes de câncer, **não de MODY** |
| R2 | Scheffer M, et al. *Demografia Médica no Brasil 2025*. FMUSP/AMB, 2025. [amb.org.br/publicacoes-amb/demografia-2025](https://amb.org.br/publicacoes-amb/demografia-2025/) | 376 médicos com título em Genética Médica (p. 205 da edição; o número é replicado pela imprensa, confira na íntegra) |
| R3 | Chen E, et al. *Rates and Classification of Variants of Uncertain Significance in Hereditary Disease Genetic Testing*. JAMA Netw Open 2023. [doi:10.1001/jamanetworkopen.2023.39571](https://doi.org/10.1001/jamanetworkopen.2023.39571) | 30,7 meses (benigna) e 22,4 meses (patogênica) até a reclassificação |
| R4 | Sirugo G, Williams SM, Tishkoff SA. *The Missing Diversity in Human Genetic Studies*. Cell 2019. [doi:10.1016/j.cell.2019.02.048](https://doi.org/10.1016/j.cell.2019.02.048) | 78% de participantes de ascendência europeia |
| R5 | Bergquist T, et al. *Calibration of additional computational tools expands ClinGen recommendation options for variant classification with PP3/BP4 criteria*. Genet Med 2025. [doi:10.1016/j.gim.2025.101402](https://doi.org/10.1016/j.gim.2025.101402) | cortes do AlphaMissense nos critérios PP3/BP4 |
| R6 | Naslavsky MS, et al. *Whole-genome sequencing of 1,171 elderly admixed individuals from Brazil*. Nat Commun 2022. [doi:10.1038/s41467-022-28648-3](https://doi.org/10.1038/s41467-022-28648-3) · [ABraOM](https://abraom.ib.usp.br) | frequências na população brasileira |
| R7 | Cheng J, et al. *Accurate proteome-wide missense variant effect prediction with AlphaMissense*. Science 2023. [doi:10.1126/science.adg7492](https://doi.org/10.1126/science.adg7492) · [predições (Zenodo)](https://doi.org/10.5281/zenodo.8208688) | escores de dano na proteína |
| R8 | Chen S, et al. *A genomic mutational constraint map using variation in 76,156 human genomes*. Nature 2024 (gnomAD v4). [doi:10.1038/s41586-023-06045-0](https://doi.org/10.1038/s41586-023-06045-0) · [gnomAD](https://gnomad.broadinstitute.org) | frequências populacionais globais |
| R9 | Richards S, et al. *Standards and guidelines for the interpretation of sequence variants (ACMG/AMP)*. Genet Med 2015. [doi:10.1038/gim.2015.30](https://doi.org/10.1038/gim.2015.30) · [ClinGen Monogenic Diabetes VCEP](https://clinicalgenome.org/affiliation/50016/) | critérios ACMG/AMP e limiares BA1/BS1 do MODY |
| R10 | Ministério da Saúde. *Nota Informativa nº 3/2026 CGRAR/DAET/SAES/MS* (exoma no SUS). [gov.br](https://www.gov.br/saude/pt-br/composicao/saes/doencas-raras/exoma/nota-informativa-no-3-2026-cgrar-daet-saes-ms) | fluxo laboratório nacional → serviço de referência |
| R11 | Agência Brasil, 26/02/2026. [*New tech cuts rare disease diagnosis time in Brazil's public hospitals*](https://agenciabrasil.ebc.com.br/en/saude/noticia/2026-02/new-tech-cuts-rare-disease-diagnosis-time-brazils-public-hospitals) | exoma no SUS e expansão da rede |
| R12 | Landrum MJ, et al. *ClinVar: improving access to variant interpretations and supporting evidence*. Nucleic Acids Res 2018. [doi:10.1093/nar/gkx1153](https://doi.org/10.1093/nar/gkx1153) · [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) | gabarito (só validação) |

Os números **medidos por nós** (2 ms por variante, 66–88 ms para a fila, métricas
do motor) não têm referência externa: vêm de `src/modelo/metricas.json` e de
`GET /api/fila`, e podem ser reproduzidos pelo passo a passo.
