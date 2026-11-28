# MODY — triagem de variantes com filtro brasileiro (MVP)

API FastAPI que pontua variantes missense em 7 genes de MODY
(**GCK, HNF1A, HNF4A, HNF1B, INS, ABCC8, KCNJ11**), aplica o **filtro
populacional brasileiro (ABraOM)**, gera **resumo médico seguro** (Gemini com
fallback de texto pronto) e sugere **conduta segura** (nunca recomenda parar
insulina). Projeto Hack IA Brasil 2026.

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
- **Quem recebe:** o médico que acompanha o paciente, por meio de um resumo
  simples anexado ao laudo. A integração com prontuário, e-SUS ou RNDS **não foi
  feita**: é o próximo passo.

## Como a IA entra (sem treinar modelo)

- **AlphaMissense** (modelo pré-treinado da Google DeepMind) estima o dano da
  mutação na proteína.
- Um **motor de evidências** em regras aplica os critérios ACMG/AMP que o
  geneticista já usa: PP3/BP4 com os cortes calibrados pelo ClinGen para o
  AlphaMissense (Bergquist et al., Genet Med 2025) e frequência populacional
  com gnomAD e **ABraOM** (população brasileira). *(Em integração; ver
  "Estado atual".)*
- **Gemini** escreve o resumo em linguagem clara, com texto pronto se a API falhar.
- **A ferramenta sugere; o geneticista decide.** Sozinha, ela nunca confirma
  "patogênica".

**Validação do protótipo do motor** (sem treino, nas 993 variantes já
classificadas no ClinVar, sem consultar o ClinVar): 94,2% de concordância de
direção. No modo conservador, 0,4% das patogênicas são chamadas de benignas.
Processa **2.050 VUS em 1,1 s** (0,54 ms por variante, CPU). Números do
protótipo; os valores finais saem em `GET /api/metricas`.

**Tempo — estimativa:** 2.050 VUS × ~30 min ≈ 1.000 horas de trabalho manual. A
ferramenta organiza a fila em segundos e destaca as prioritárias para revisão
humana. O tempo por VUS vem de genes de câncer, não de MODY.

¹ Genome Med 2018, doi:10.1186/s13073-018-0607-5 · ² Demografia Médica no Brasil
2025, p. 205 · ³ JAMA Netw Open 2023, doi:10.1001/jamanetworkopen.2023.39571 ·
⁴ Sirugo et al., Cell 2019, doi:10.1016/j.cell.2019.02.048

## Subir em um comando

```bash
./run.sh          # cria .venv local, instala dependências e sobe a API em http://localhost:8000
./run.sh teste    # alternativa: só roda os testes automáticos
```

Requisitos: Python 3.13+ (testado no 3.13) e acesso à internet só na primeira
execução (instalação das dependências em ambiente isolado `.venv/` dentro do
projeto). Nenhuma base externa é baixada: os dados já estão em `data/`.

## Endpoints

### `POST /api/analisar`

Envio:

```json
{"gene": "GCK", "mudanca": "p.Ala454Glu"}
```

Resposta (campos exatos do contrato):

```json
{
  "prob_patogenica": 0.9929,
  "classe": "provavelmente_patogenica",
  "sem_abraom": 0.9929,
  "com_abraom": 0.9929,
  "fatores": [
    {"nome": "AlphaMissense", "efeito": "0.99 — alta probabilidade de dano na proteína (aumenta a suspeita)"}
  ],
  "resumo_medico": "...",
  "conduta_segura": "Não interrompa, reduza nem ajuste a insulina por causa deste resultado. ...",
  "fonte_resumo": "texto_pronto"
}
```

- `classe`: `provavelmente_patogenica` | `vus_mantida` | `provavelmente_benigna`.
- `sem_abraom` / `com_abraom`: pontuação sem e com o filtro de frequência
  brasileira (ABraOM); `prob_patogenica` é a final (com ABraOM).
- `fonte_resumo`: `gemini` | `texto_pronto`.
- Cabeçalho `X-Mody-Modelo` da resposta identifica a origem do modelo:
  `src.modelo.prever` (modelo real) ou `fallback_interno` (heurístico).
- Variante não encontrada na base -> `404` com mensagem explícita.
- Mudança malformada ou fora do escopo missense -> `422`.
- Se o mesmo par gene/mudança tiver vários registros nucleotídicos, a API retorna
  `409`; envie o campo opcional `variante_id` para escolher sem ambiguidade.

Exemplos reais para testar (existem em `data/features_mody.tsv`):
- `GCK p.Ala454Glu` — AlphaMissense 0,99, provável patogênica.
- `ABCC8 p.Ala1369Ser` — 64,7% no gnomAD, provável benigna.
- `ABCC8 p.Val1572Ile` — presente no ABraOM (4,5% dos brasileiros), mostra o
  efeito do filtro brasileiro (`com_abraom` < `sem_abraom`).

```bash
curl -s localhost:8000/api/analisar -H 'content-type: application/json' \
  -d '{"gene":"GCK","mudanca":"p.Ala454Glu"}'
```

### `GET /api/exemplos`

Lê `exemplos/casos.json` quando existir; sem o arquivo (ou com erro de leitura)
devolve exemplos internos **reais** da base, marcados com
`"fonte": "fallback_interno"`. Nunca falha.

### `GET /api/metricas`

Lê métricas reais do modelo (`src/modelo/metricas.json`, `data/metricas.json`
ou `metricas.json` na raiz, nessa ordem). Sem arquivo, responde
`{"disponivel": false, "mensagem": "..."}` — **nunca inventa valores**.

## Arquitetura e contratos

```
run.sh              -> um comando: ambiente local (.venv) + API na porta 8000
requirements.txt    -> dependências (instaladas só no .venv do projeto)
src/api/            -> API (Gustavo)
  app.py            -> rotas /api/analisar, /api/exemplos, /api/metricas; serve web/dist
  dados.py          -> localiza variante por gene+mudanca_proteina em data/features.parquet
                       (se houver) ou data/features_mody.tsv; índice em memória
  adaptador.py      -> consome src/modelo/prever.py quando existir; senão fallback interno
  modelo_fallback.py-> heurística identificada (AlphaMissense + frequência gnomAD/ABraOM)
  resumo.py         -> resumo médico: Gemini (gemini-3.6-flash) com fallback texto_pronto
src/modelo/         -> modelo real (Alane) — contrato:
                       prever(linha_features: dict) -> {prob, classe, fatores}
                       (opcionalmente sem_abraom/com_abraom; se não vierem,
                       o adaptador chama prever duas vezes: com e sem af_abraom)
src/dados/          -> pipelines de dados (outro agente)
exemplos/           -> casos.json (outro agente; a API só lê)
web/                -> frontend (Laura); a API serve web/dist se existir
tests/test_api.py   -> 12 testes automáticos da API (sem chave do Gemini)
data/features_mody.tsv -> fonte original com 3.829 linhas
data/features.parquet  -> 3.469 missense com IDs válidos, sem imputação
data/quarentena.tsv    -> 359 não missense + 1 ID inválido, com motivo
```

**Fallback do modelo:** enquanto `src/modelo/prever.py` não existir, a API usa
a heurística interna `src/api/modelo_fallback.py` (AlphaMissense como base,
penalidade por frequência gnomAD total/latina e ABraOM). Ela **não é modelo
treinado** e fica identificada no cabeçalço `X-Mody-Modelo: fallback_interno`.

## Gemini (resumo médico)

- Variável de ambiente `GEMINI_API_KEY` ativa o resumo via `google-genai`,
  modelo `gemini-3.6-flash` (mudar com `MODY_GEMINI_MODELO`).
- Sem chave, com erro/cota/timeout, ou com `MODY_GEMINI_DESATIVADO=1`: resumo de
  **texto pronto** determinístico (`fonte_resumo: "texto_pronto"`). O timeout
  padrão é 45 segundos (`MODY_GEMINI_TIMEOUT_MS`).
- Os testes automáticos **nunca exigem chave**.
- O prompt proíbe afirmar diagnóstico e proíbe recomendar qualquer mudança de
  medicação (inclusive insulina).

## Segurança clínica

`conduta_segura` é fixa: **não interrompa nem ajuste insulina**; sugere
peptídeo C, autoanticorpos pancreáticos (anti-GAD, IA-2) e teste genético dos
pais (segregação familiar), sem afirmar diagnóstico. Ferramenta de triagem de
apoio, não laudo.

## Dados e citação

Features: `data/features.parquet` (GRCh38, 3.469 variantes missense válidas dos
7 genes: 901 patogênicas/prováveis, 75 benignas/prováveis e 2.493 sem rótulo).
A fonte original tem 3.829 linhas; 359 não missense e um ID inválido ficam em
`data/quarentena.tsv`. Pares gene/mudança duplicados exigem `variante_id` na API.
ABraOM: uso acadêmico não comercial; citar **Naslavsky et al. 2022**. Não colocar
arquivos brutos em repositório público.

## Estado atual / pendências

- [x] FastAPI na porta 8000 com os 3 endpoints e contratos fixos.
- [x] Fallback interno identificado + integração pronta para `src/modelo/prever.py`.
- [x] 32 testes automáticos de API e dados (`./run.sh teste`).
- [ ] `src/modelo/prever.py` (Alane) — ao entrar, `X-Mody-Modelo` passa a
  indicar `src.modelo.prever` e as métricas reais podem ser publicadas em
  `GET /api/metricas`.
- [x] `exemplos/casos.json` — 8 casos reais VUS/conflitantes com ABraOM, analisáveis pela API.
- [ ] `web/dist` (Laura) — servido automaticamente quando a pasta existir.
  **Atenção:** a interface está sendo feita em `frontend/`; alinhar a pasta
  (código ou nome) antes da integração.
- [ ] Motor de evidências sem treino (ACMG + AlphaMissense + gnomAD/ABraOM) em
  `src/modelo/` e rota `GET /api/fila` (fila inteira de VUS ordenada por
  prioridade, com tempo medido).

## Ferramentas de IA usadas no desenvolvimento

GLM-5.3, Kimi K2.7 Code, DeepSeek V4.1 Flash, Devin, Claude (agentes do
OpenBot) e Gemini (no produto). *Lista final a confirmar pela equipe.*
