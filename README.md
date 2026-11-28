# GenDIA — triagem de variantes genéticas com filtro brasileiro

Ferramenta web para o **geneticista** organizar e interpretar **variantes de
significado incerto (VUS)**, com a frequência da **população brasileira (ABraOM)**
no cálculo, e para enviar à clínica um laudo com um resumo em linguagem clara.
Piloto com os 7 genes do diabetes MODY (**GCK, HNF1A, HNF4A, HNF1B, INS, ABCC8,
KCNJ11**). Duas IAs: a **Gen** analisa a variante e a **DIA** explica o resultado.
**A IA sugere; o geneticista decide.** Hack IA Brasil 2026, track Saúde.

**Versão online: https://gendia-ochre.vercel.app**

### Contas de demonstração

Valem na versão online e ao rodar localmente (`./run.sh`, http://localhost:8000).
São contas só para teste; os dados não são de pacientes reais.

| Conta | E-mail | Senha | O que faz |
|---|---|---|---|
| **Laboratório** (geneticista) | `laboratorio@gendia.demo` | `gendia-demo-2026` | analisa variantes, vê a fila de VUS, assina e envia o laudo |
| **Clínica** | `clinica@gendia.demo` | `gendia-demo-2026` | recebe os laudos enviados ao seu e-mail e vê a decisão do geneticista |

As duas podem ficar logadas ao mesmo tempo no mesmo navegador. Após 5 erros de
senha em 5 minutos o login é bloqueado temporariamente.

### Teste em 2 minutos

1. Entre como **laboratório** e abra **Análise de variantes**.
2. Clique no 1º exemplo, **HNF1B p.Ala531Pro**: sem o ABraOM ela é VUS (escore
   0,50); com o ABraOM vira **provavelmente benigna** (0,10), porque aparece em
   4 de 2.342 alelos brasileiros.
3. Leia os fatores, a **conduta segura** e o **resumo para o médico** (DIA).
4. Abra a aba **Fila de VUS**: 2.441 variantes ordenadas por prioridade.
5. Marque sua decisão, assine e envie o laudo; entre como **clínica** e veja o
   laudo com a decisão do geneticista.

## Por que existe

Quando o exame genético de um jovem com suspeita de diabetes genético (MODY)
volta com uma **variante de significado incerto (VUS)**, o diagnóstico não fecha.
Interpretar uma VUS à mão leva **cerca de 30 minutos** (mediana; 60 min para a
primeira do gene)¹, e o Brasil tem **376 médicos com título em Genética
Médica**². VUS que chegam a ser reclassificadas levam em média **30,7 meses**³.
As referências usadas na interpretação quase não têm brasileiros: até 2019, 78%
dos participantes de grandes estudos genéticos eram europeus⁴.

## Para quem

- **Quem usa a ferramenta:** o geneticista ou analista do laboratório ou do
  serviço de referência. Ele processa a fila de VUS, revisa as sugestões e
  **decide e assina**.
- **Quem recebe:** o médico do serviço de referência que acompanha o paciente,
  por meio de um resumo simples anexado ao laudo. No SUS, o laudo do exoma vai do
  laboratório nacional para o **Serviço de Referência em Doenças Raras (SRDR)**,
  não para a UBS (Nota Informativa 3/2026 do MS). A integração com prontuário,
  e-SUS ou RNDS **não foi feita**: é o próximo passo.

## O que tem de inovador

- **Filtro brasileiro no cálculo:** a frequência no ABraOM (1.171 genomas de
  brasileiros) entra como evidência ACMG; o caso HNF1B p.Ala531Pro mostra uma
  VUS que deixa de ser suspeita só por causa do dado brasileiro.
- **IA explicável e conservadora:** cada sugestão mostra critérios e pontos; o
  motor nunca confirma "patogênica" sozinho e a conduta nunca orienta mexer na
  insulina.
- **Sem treino:** usa modelos e calibrações publicados (AlphaMissense com os cortes
  do ClinGen), então não depende de dados de pacientes para treinar.

## Aplicação real

- Encaixa no fluxo que já existe no SUS: o geneticista do laboratório ou do SRDR
  revisa a fila, decide e o resumo segue anexado ao laudo e à contrarreferência.
- Escala possível (fontes oficiais): 2 laboratórios nacionais do exoma no SUS e
  50 serviços habilitados em doenças raras em 17 UFs, 2 deles na Paraíba.
- Para outras doenças, basta montar a base de variantes dos genes delas; a tela
  já tem o seletor de doença.

## Como a IA entra (sem treinar modelo)

- **AlphaMissense** (modelo pré-treinado da Google DeepMind) estima o dano da
  mutação na proteína.
- Um **motor de evidências** em regras aplica os critérios ACMG/AMP que o
  geneticista já usa: PP3/BP4 com os cortes calibrados pelo ClinGen para o
  AlphaMissense (Bergquist et al., Genet Med 2025) e frequência populacional
  com gnomAD e **ABraOM** (população brasileira), em `src/modelo/`.
- **Gen** é a IA que analisa (o motor acima); **DIA** é a IA que explica: escreve o
  resumo para o médico em linguagem clara (Devin por padrão, ou Gemini), com texto
  pronto se a API falhar.
- **A ferramenta sugere; o geneticista decide.** Sozinha, ela nunca confirma
  "patogênica".

**Validação do motor** (sem treino; o ClinVar serve só de gabarito e não entra
na avaliação), valores de `src/modelo/metricas.json`, também em `GET /api/metricas`:

| Conjunto | Variantes | Concordância de direção | Sensibilidade (tende a patogênica) | Especificidade (benigna) | Mantidas como VUS | Erros graves (patogênica → benigna) |
|---|---|---|---|---|---|---|
| Todas as rotuladas | 976 (901 P/LP, 75 B/LB) | 92,6% | 47,2% | 65,3% | 94,3% | 7 (0,8%) |
| Avaliadas a partir de 2025 | 373 | 93,0% | 45,8% | 81,1% | 90,9% | 4 (1,2%) |

**Como ler:** como 92% do gabarito é patogênico, dizer "patogênica" para tudo
daria 92,3% de concordância. Por isso, os números que importam são os erros
graves (só 7 patogênicas chamadas de benignas) e a especificidade. Há só 75
benignas no gabarito, o que deixa a especificidade pouco precisa.

Modo conservador: o motor nunca confirma "patogênica" sozinho e só sugere
benigna com pontos ≤ −2 ou BA1. O ABraOM muda a classe de 2 variantes
(HNF1B p.Ala531Pro e HNF1A p.Thr82Met). Métricas reproduzidas de forma idêntica
com a base atual (com AC/AN), em 28/11/2026.

**Tempo medido** (notebook Intel i7-1255U, CPU, Python 3.13; varia por máquina):
uma variante em `POST /api/analisar` leva cerca de **2 ms** de ida e volta; a
fila inteira de **2.441 VUS** em `GET /api/fila` leva **66–88 ms**
(cerca de 0,03 ms por variante).

**Tempo — estimativa:** 2.441 VUS × ~30 min ≈ 1.200 horas de trabalho manual. A
ferramenta organiza a fila em segundos e destaca as prioritárias para revisão
humana. O tempo por VUS vem de genes de câncer, não de MODY.

¹ Genome Med 2018, doi:10.1186/s13073-018-0607-5 · ² Demografia Médica no Brasil
2025, p. 205 · ³ JAMA Netw Open 2023, doi:10.1001/jamanetworkopen.2023.39571 ·
⁴ Sirugo et al., Cell 2019, doi:10.1016/j.cell.2019.02.048

## Versão online

**https://gendia-ochre.vercel.app** (contas de demonstração no topo). Publicada pela
Vercel a cada push na `main`; cada PR ganha um link de prévia. Na versão online, a
fila completa leva cerca de 1 s.

## Subir em um comando

```bash
./run.sh          # cria .venv local, instala dependências e sobe a API em http://localhost:8000
./run.sh teste    # alternativa: só roda os testes automáticos
```

Abra http://localhost:8000 e entre com uma conta de demonstração (senha
`gendia-demo-2026`): **`laboratorio@gendia.demo`** para analisar variantes e a
fila de VUS, ou **`clinica@gendia.demo`** para ver os laudos recebidos. Caso da
demo: **HNF1B p.Ala531Pro**, o 1º botão de exemplo.

Requisitos: Python 3.13+ (testado no 3.13); **não precisa de Node** (a tela já vem
compilada em `web/dist`) nem de chave de IA (sem chave, a DIA usa texto pronto).
Acesso à internet só na primeira execução (instalação das dependências em ambiente isolado `.venv/` dentro do
projeto). Nenhuma base externa é baixada: os dados já estão em `data/`.

### Rodar no Windows

O `run.sh` é para Linux e macOS. No Windows, na pasta do projeto, pelo PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest tests -q                          # testes (opcional)
$env:GENDIA_AUTH = "1"                                             # liga o login das contas de demonstração, como o run.sh
.venv\Scripts\python -m uvicorn src.api.app:app --port 8000      # abre em http://localhost:8000
```

Para o resumo pela DIA, defina antes `$env:DEVIN_API_KEY = "<sua chave>"` (ou
`$env:GEMINI_API_KEY`); sem chave, a API usa o texto pronto.

## Publicar na Vercel

O projeto inteiro (API + telas) roda como uma função Python da Vercel:
`api/index.py` expõe o app e `vercel.json` manda todas as rotas para ele.

- **Deploy automático:** o projeto da Vercel fica ligado ao GitHub. Cada push na
  `main` publica em produção, e cada PR ganha um link de prévia.
- **Variáveis de ambiente** (Project Settings > Environment Variables):
  - `GENDIA_AUTH=1`: liga o login, como o `run.sh`;
  - `GENDIA_SEGREDO`: texto aleatório longo e fixo. **Obrigatório**: sem ele, cada
    instância da função cria um segredo diferente e o login cai;
  - `DEVIN_API_KEY`: chave da DIA (opcional; sem ela, texto pronto).
- **Dados:** sem o pyarrow, que não cabe no limite da função, a API lê
  `data/features.json.gz`. Depois de mudar o Parquet, rode
  `python -m src.dados.exportar_json`; um teste confere se as duas cópias batem.
- **Limites:** a memória da DIA, o bloqueio de login e o aquecimento valem por
  instância da função; os laudos da demo continuam no navegador.

## Endpoints

### `POST /api/analisar`

Envio:

```json
{"gene": "HNF1B", "mudanca": "p.Ala531Pro"}
```

Exemplo do contrato baseado no fallback, com listas e textos abreviados:

```json
{
  "classe": "provavelmente_benigna",
  "criterios": [
    {"codigo": "BA1_AbraOM", "forca": -8, "motivo": "Frequente no genoma brasileiro: evidência forte de benignidade."}
  ],
  "pontos": -8,
  "escore": 0.1,
  "escala": "pontos normalizados (0,5 = neutro); não é probabilidade calibrada",
  "sem_abraom": 0.5,
  "com_abraom": 0.1,
  "prioridade_reanalise": 0,
  "mudou_com_abraom": true,
  "relatorio_geneticista": "Triagem ACMG/AMP de apoio (não é laudo) — ...",
  "relatorio_medico": "Variante HNF1B p.Ala531Pro: ...",
  "fonte_relatorio": "texto_pronto",
  "prob_patogenica": null,
  "fatores": [],
  "resumo_medico": "Variante HNF1B p.Ala531Pro: ...",
  "conduta_segura": "Não interrompa, reduza nem ajuste a insulina por causa deste resultado. ...",
  "fonte_resumo": "texto_pronto"
}
```

- `classe`: `provavelmente_patogenica` | `vus_mantida` | `provavelmente_benigna`.
- `escore` é a normalização dos pontos de evidência, **não uma probabilidade**.
  `sem_abraom` e `com_abraom` comparam o resultado sem e com o filtro brasileiro.
- `criterios`, `pontos`, `prioridade_reanalise` e `mudou_com_abraom` tornam a
  triagem auditável; os relatórios servem ao geneticista e ao médico assistente.
- `prob_patogenica` permanece opcional e nulo por compatibilidade com a tela;
  `fatores`, `resumo_medico` e `fonte_resumo` são aliases de compatibilidade.
- `fonte_relatorio`: `devin` | `gemini` | `texto_pronto`.
- Cabeçalho `X-Mody-Modelo`: `src.modelo.prever` ou `fallback_interno`.
- Variante não encontrada -> `404`; mudança inválida/fora do escopo -> `422`.
  Em duplicatas nucleotídicas, envie `variante_id` para evitar `409`.

Exemplos reais:
- `GCK p.Ala454Glu` — forte suspeita computacional, mas permanece VUS sem evidência clínica.
- `ABCC8 p.Ala1369Ser` — 64,7% no gnomAD, provavelmente benigna.
- `HNF1B p.Ala531Pro` — VUS sem ABraOM e provavelmente benigna com ABraOM.

```bash
curl -s localhost:8000/api/analisar -H 'content-type: application/json' \
  -d '{"gene":"HNF1B","mudanca":"p.Ala531Pro"}'
```

### `GET /api/exemplos`

Lê `exemplos/casos.json` quando existir; sem o arquivo (ou com erro de leitura)
devolve exemplos internos **reais** da base, marcados com
`"fonte": "fallback_interno"`. Nunca falha.

### `GET /api/metricas`

Lê métricas reais do modelo (`src/modelo/metricas.json`, `data/metricas.json`
ou `metricas.json` na raiz, nessa ordem). Sem arquivo, responde
`{"disponivel": false, "mensagem": "..."}` — **nunca inventa valores**.

### `GET /api/fila`

Fila de VUS/conflitantes ordenada por `prioridade_reanalise`. Parâmetro
opcional `limite` (inteiro >= 1); sem ele, devolve a fila inteira.

Resposta real com o motor, em uma execução local (o tempo varia por máquina):

```json
{
  "fonte_modelo": "src.modelo.motor",
  "escopo": "VUS/conflitantes sem rótulo: rotulo vazio e classe ClinVar 'Uncertain significance*' ou 'Conflicting*'",
  "n_variantes": 2441,
  "itens_retornados": 1,
  "ordenacao": "prioridade_reanalise decrescente; empates por am_score decrescente (nulos por último); depois gene, mudanca e variante_id (ordem determinística)",
  "tempo_total_ms": 58.436,
  "tempo_medio_por_variante_ms": 0.023939,
  "fila": [
    {
      "posicao": 1,
      "variante_id": "12-120994256-C-A",
      "gene": "HNF1A",
      "mudanca": "p.Ala269Asp",
      "classe": "vus_mantida",
      "pontos": 5,
      "escore": 0.75,
      "am_score": 1.0,
      "prioridade_reanalise": 100,
      "mudou_com_abraom": false
    }
  ]
}
```

- Com o motor de Alane, a rota usa `avaliar_lote`; sem ele, usa o fallback.
- `fonte_modelo` e `X-Mody-Modelo` identificam `src.modelo.motor` ou
  `fallback_interno`; a migração é automática, sem reiniciar a aplicação.
- `n_variantes` é o total analisado; `itens_retornados` respeita `limite`.
- `tempo_total_ms` mede avaliação e ordenação; a tabela fica em cache.
- `limite` inválido -> `422`; fila vazia -> `200` com `n_variantes: 0`.

## Arquitetura e contratos

```
run.sh              -> um comando: ambiente local (.venv) + API na porta 8000
requirements.txt    -> dependências da API em produção (Vercel)
requirements-dev.txt -> + pyarrow, pytest e google-genai (uso local e testes)
api/index.py        -> entrada da Vercel (mesmo app FastAPI)
vercel.json         -> rotas e limites da função na Vercel
src/api/            -> API (Gustavo)
  app.py            -> rotas /api/analisar, /api/exemplos, /api/metricas, /api/fila;
                       serve web/dist (documentado) ou frontend/dist
  dados.py          -> localiza variante por gene+mudanca_proteina em data/features.parquet,
                       ou data/features.json.gz sem pyarrow (Vercel); índice em memória
  auth.py           -> login por conta (laboratório e clínica), sessão assinada
  adaptador.py      -> consome src/modelo/prever.py quando existir; senão fallback interno
  modelo_fallback.py-> heurística identificada (AlphaMissense + frequência gnomAD/ABraOM)
  fila.py           -> escopo VUS, pontuação em lote, prioridade e tempo medido
  resumo.py         -> DIA: resumo médico pelo Devin ou Gemini, com fallback texto_pronto
src/modelo/         -> motor real (Alane): prever(), avaliar() e avaliar_lote();
                       escore normalizado, critérios e prioridade de reanálise
src/dados/          -> pipeline, validação e enriquecimento AC/AN (Gustavo)
exemplos/           -> casos.json (a API só lê)
frontend/           -> código da interface (Laura); o Vite gera o build em web/dist
web/dist/           -> build versionado; a API o serve sem exigir Node nos jurados
tests/              -> 70 testes automáticos: API, dados, login e motor (sem chave de IA)
data/features_mody.tsv -> fonte original com 3.829 linhas
data/features.parquet  -> 3.469 missense válidas, com AC/AN e sem imputação
data/features.json.gz  -> a mesma tabela em JSON (lida sem pyarrow)
data/quarentena.tsv    -> 340 não missense + 19 p.Met1 + 1 ID inválido, com motivo
```

**Fallback do modelo:** se `src/modelo/` não estiver disponível, a API usa
a heurística interna `src/api/modelo_fallback.py` (AlphaMissense como base,
penalidade por frequência gnomAD total/latina e ABraOM). Ela **não é modelo
treinado** e fica identificada no cabeçalço `X-Mody-Modelo: fallback_interno`.

## DIA (resumo para o médico)

- **Provedor:** `MODY_DIA_PROVEDOR=devin` (padrão) ou `gemini`. Se só uma chave
  existir, a DIA usa essa.
  - **Devin:** `DEVIN_API_KEY` (API v1, chave `apk_`). Cada resumo abre uma sessão
    curta com saída estruturada, limitada a 1 ACU, que é encerrada logo depois.
    Tempo máximo: 30 s (`MODY_DEVIN_TIMEOUT_MS`).
  - **Gemini:** `GEMINI_API_KEY`, modelo `gemini-3.6-flash` (`MODY_GEMINI_MODELO`),
    raciocínio mínimo (`MODY_GEMINI_RACIOCINIO`) e tempo máximo de 20 s
    (`MODY_GEMINI_TIMEOUT_MS`).
- **Rapidez na demo:** o resumo de cada variante fica guardado na memória do
  servidor, e ao subir a API a DIA prepara em segundo plano os 3 primeiros
  exemplos (`MODY_DIA_AQUECER_CASOS`; `MODY_GEMINI_AQUECER=0` desliga). Medido
  com o Devin: caso aquecido em 0,02 s; caso novo em cerca de 17 s.
- Sem chave, com erro/cota/tempo esgotado, ou com `MODY_GEMINI_DESATIVADO=1`:
  resumo de **texto pronto** determinístico (`fonte_relatorio: "texto_pronto"`).
- A resposta vem em texto simples: a formatação Markdown é removida.
- Os testes automáticos **nunca exigem chave**.
- O pedido proíbe afirmar diagnóstico, usar siglas de critérios e recomendar
  qualquer mudança de medicação (inclusive insulina).

## Segurança clínica

`conduta_segura` é fixa: **não interrompa nem ajuste insulina**; sugere
peptídeo C, autoanticorpos pancreáticos (anti-GAD, IA-2) e teste genético dos
pais (segregação familiar), sem afirmar diagnóstico. Ferramenta de triagem de
apoio, não laudo.

## Dados e citação

Features: `data/features.parquet` (GRCh38, 3.469 variantes missense válidas dos
7 genes: 901 patogênicas/prováveis, 75 benignas/prováveis e 2.493 sem rótulo).
A fonte original tem 3.829 linhas; 340 não missense, 19 perdas do códon
inicial (`p.Met1`) e um ID inválido ficam em `data/quarentena.tsv`. Pares gene/mudança duplicados exigem `variante_id` na API.
ABraOM: uso acadêmico não comercial; citar **Naslavsky et al. 2022**. Não colocar
arquivos brutos em repositório público.

## Licenças

- **Código deste repositório:** MIT (arquivo [`LICENSE`](LICENSE)). A licença vale só
  para o código; os dados de terceiros seguem as licenças abaixo.
- **AlphaMissense:** as predições atuais estão sob **CC BY 4.0** (Zenodo, versão
  v3 de 13/03/2024; o código do AlphaMissense é Apache 2.0). A primeira versão
  (v1, 2023) era CC BY-NC-SA 4.0. Citar Cheng et al., Science 2023.
- **ABraOM:** a página inicial do ABraOM diz "For Academic use only" (uso
  comercial só com acordo), e a página de termos cita a licença ODbL. Por
  segurança, tratamos como **uso acadêmico, não comercial**. Citar
  **Naslavsky et al. 2022** (Nature Communications, WGS de 1.171 brasileiros).
  Os arquivos brutos não ficam no repositório.
- **gnomAD:** dados abertos do Broad Institute; citar a versão usada (v4).
- **ClinVar:** dados públicos do NCBI/NIH; usado só como gabarito.

## Estado atual / pendências

- [x] FastAPI na porta 8000: `/api/analisar`, `/api/exemplos`, `/api/metricas` e `/api/fila`.
- [x] Motor de evidências sem treino em `src/modelo/` (ACMG + AlphaMissense + gnomAD/ABraOM),
  com métricas em `GET /api/metricas`; fallback interno identificado se ele faltar.
- [x] Dados com `ac_gnomad`, `an_gnomad`, `ac_abraom` e `an_abraom`;
  19 variantes `p.Met1` na quarentena. Bases brutas fora do repositório.
- [x] `GET /api/fila` — 2.441 VUS/conflitantes ordenadas por prioridade, com tempo medido.
- [x] Interface GenDIA em `frontend/`, build versionado em `web/dist` e servido pela API.
- [x] 70 testes automáticos (`./run.sh teste`): 69 passam e 1 é pulado sem as bases brutas opcionais.
- [x] Login por conta, DIA (Devin ou Gemini, com texto pronto) e versão online na Vercel.
- [x] `exemplos/casos.json` — 11 casos reais: 9 VUS/conflitantes com ABraOM e 2 de contraste.
- [x] Ferramentas de IA declaradas: produto × desenvolvimento (ver abaixo).
- [ ] Outras doenças além de MODY: a API analisa só os 7 genes de MODY.
- [ ] Integração com prontuário/e-SUS/RNDS: etapa futura, fora do MVP.

## Ferramentas de IA usadas

**No produto** (o que roda para o usuário):

- **AlphaMissense** (Google DeepMind): escores pré-calculados de dano na proteína,
  usados pelo motor nos critérios PP3/BP4 com os cortes calibrados pelo ClinGen.
- **Devin** (Cognition) ou **Gemini** (`gemini-3.6-flash`, Google): a DIA, que escreve o
  resumo para o médico; sem chave ou com falha, a API usa texto pronto.

O motor de evidências é feito de regras (ACMG/AMP) e não é um modelo treinado. O
ESM-2 **não é usado**: a coluna `esm_delta` existe nos dados, mas o motor não a lê.

**No desenvolvimento** (escrever código, testes e documentação):

- Agentes do **OpenBot** com GLM-5.3, Kimi K2.7 Code, DeepSeek V4.1 Flash e
  **Claude** (Opus 5.5 e Haiku 5.5).
- **Claude Code**.
- **Devin**.

## Interface (GenDIA)

O front fica em `frontend/` (Vite, JavaScript puro, tokens de cor alinhados ao Design System gov.br e VLibras) e o build vai para `web/dist`, que a API serve em http://localhost:8000.

```bash
./run.sh                      # sobe a API e o front já compilado em :8000
cd frontend && npm install    # só para desenvolver o front
npm run dev                   # http://localhost:5173, com /api apontando para a API local
npm run build                 # gera ../web/dist (rodar antes de cada commit de entrega)
npm run lint                  # ESLint + verificação de tokens (nenhuma cor literal fora de variables.css)
```

- `geneticista.html` (conta de laboratório): seletor de doença com pesquisa (botão com seta que abre a lista) (catálogo em `frontend/src/doencas.js`; só MODY está disponível na API, as demais aparecem como "Em breve"); P1 análise de variante (exemplos de `/api/exemplos` ou gene + mudança) com comparação sem × com ABraOM, quadro "Conduta segura" e resumo para o médico com botão Copiar; P3 fila de VUS (`/api/fila`); laudo formal.
- `clinica.html` (conta de clínica): laudos recebidos com a conduta segura e o resumo para o médico.
- `home.html`: tela inicial comum às duas contas.
- Estilos em duas camadas: `frontend/src/styles/variables.css` (cores primitivas e tokens semânticos; o alto contraste só redefine tokens) e `style.css` (componentes, sem cores literais; mobile-first; inclui `@media print`).
- Acessibilidade: skip links (Alt+1/2/4), alto contraste (Alt+C), zoom do navegador (Ctrl + / Ctrl -), VLibras em todas as telas e impressão do laudo na conta da clínica.
- Os laudos enviados pelo laboratório ficam no servidor (`data/laudos.json`, fora do git) e só aparecem na conta da clínica de destino; os exames em análise ficam no navegador do laboratório (`GenDIA.resetDemo()` no console limpa esses).

### Login e senha

A API tem login por conta (clínica e laboratório geneticista), em `src/api/auth.py`:

- Senhas guardadas só como hash PBKDF2-HMAC-SHA256 (com salt) em `data/contas_demo.json`; um cookie de sessão assinado por tipo de conta (`HttpOnly`, `SameSite=Lax`, 8 horas), então clínica e laboratório podem estar logados ao mesmo tempo no mesmo navegador; bloqueio após 5 erros em 5 minutos.
- `./run.sh` liga `GENDIA_AUTH=1`: `/api/analisar`, `/api/fila` e `/api/exemplos` exigem sessão do laboratório (a clínica recebe 403). Sem a variável (testes, desenvolvimento) esses endpoints ficam abertos.
- **Contas de demonstração** (só para testar; troque antes de qualquer uso real): `laboratorio@gendia.demo` e `clinica@gendia.demo`, senha `gendia-demo-2026`.
- Nova conta: `.venv/bin/python -m src.api.auth adicionar clinica nome@exemplo.gov.br` (pede a senha sem eco). Em produção use `GENDIA_CONTAS` (arquivo próprio) e `GENDIA_SEGREDO` (segredo fixo das sessões).
- Limite atual: os laudos ficam num arquivo JSON local (`data/laudos.json`), sem banco de dados nem criptografia em repouso, e o e-mail de destino só vale para clínicas cadastradas em `data/contas_demo.json`. Serve para a demonstração; para uso real é preciso um banco com controle de acesso.
