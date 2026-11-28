# src/modelo — motor de evidências sem treino

Sem treino de modelo. A IA é o **AlphaMissense** (pré-treinado). O motor transforma a nota dele e a frequência populacional em critérios ACMG/AMP auditáveis.

| Arquivo | O que faz |
| :--- | :--- |
| `motor.py` | `avaliar(linha)` e `avaliar_lote(df) -> (df_resultado, tempo_ms)` |
| `prever.py` | `prever(linha_features)`: contrato consumido por `src/api/adaptador.py` |
| `validar.py` | `python -m src.modelo.validar`: gera `metricas.json` (servido em `GET /api/metricas`) |

## Regras
- **PP3/BP4 (AlphaMissense)**, intervalos calibrados pelo ClinGen (Bergquist et al., Genet Med 2025, Tabela 1):
  - PP3: Supporting ≥ 0,792 (+1) · Moderate ≥ 0,906 (+2) · +3 ≥ 0,972 · Strong ≥ 0,990 (+4).
  - BP4: Supporting ≤ 0,169 (−1) · Moderate ≤ 0,099 (−2) · −3 ≤ 0,070.
  - Os cortes do desenvolvedor (0,34/0,564) não atingem nem o nível Supporting.
- **Frequência**, limiares do ClinGen Monogenic Diabetes VCEP (CSpec GN017/GN085/GN086):
  - BA1: FAF ≥ 0,0001 → benigna sozinha.
  - BS1: ≥ 0,000033 (GCK 0,00004) → −4.
  - PM2_Supporting: ≤ 0,000003 ou ausente → +1.
- Os pontos seguem Tavtigian et al. 2020.
- **Modo conservador:** sugere benigna só com pontos ≤ −2 ou BA1.
- O máximo sem evidência clínica é +5 → **VUS**. O motor nunca confirma "patogênica".
- `prob` = pontos normalizados para 0–1 (0,5 = neutro). **Não é probabilidade calibrada.**
- Mudanças fora do escopo missense (ex.: `p.Met1...`) são marcadas `fora_do_escopo` e não são avaliadas.

## Limitações
- A base não tem AC/AN. Para o gnomAD, a **AF substitui a FAF**: isso é mais agressivo para "benigna" e aumenta os erros graves de 4 para 7 nas rotuladas, em comparação ao protótipo com AC/AN.
  - Para o ABraOM, o motor estima AC = AF × 2.342 e calcula a FAF95.
  - A AF latino-americana do gnomAD fica **desligada** (`USAR_AF_AMR = False`): com AN pequeno, ela dobra os erros graves (ver `metricas.json`).
- O MDEP cobre só GCK, HNF1A e HNF4A. Para HNF1B, INS, ABCC8 e KCNJ11, os limiares são extrapolados (hipótese).
- ABCC8 e KCNJ11 também têm doença recessiva: frequência alta não prova benignidade para MODY.
- O MDEP usa REVEL para PP3/BP4. Usar o AlphaMissense calibrado é escolha da equipe.
