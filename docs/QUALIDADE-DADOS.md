# Qualidade dos dados — escopo missense

## Regras aplicadas

- Aceito apenas `p.XxxNúmeroYyy` com aminoácidos distintos.
- Excluídos stop-gain (`...Ter`), start-loss (`p.Met1...`, somente posição 1) e stop-loss (`p.Ter...`).
- `p.Met1513Ile`, por exemplo, é missense e permanece.
- Aceito `variante_id` somente com nucleotídeos A/C/G/T.

## Contagens verificadas

| Conjunto | Linhas |
|---|---:|
| Fonte `features_mody.tsv` | 3.829 |
| Missense | 3.470 |
| Não missense em quarentena | 359 |
| ID inválido em quarentena | 1 |
| Parquet final válido | 3.469 |
| Quarentena total | 360 |

No Parquet final: 901 rótulos patogênicos/prováveis, 75 benignos/prováveis e 2.493 sem rótulo. Há 76 registros com ABraOM.

## Duplicatas

Há 51 pares `(gene, mudanca_proteina)` com mais de um registro nucleotídico no Parquet final, totalizando 102 linhas; 9 pares têm rótulos divergentes. A API não escolhe ao acaso: retorna HTTP 409 até receber `variante_id`.

## Riscos para o modelo de Alane

- Separar treino/validação por data e por posição genômica para evitar leakage entre mudanças nucleotídicas da mesma proteína.
- Não imputar `esm_delta`, ausente em toda a base.
- `am_score` está ausente em apenas 3 registros após o filtro missense; não reutilizar as contagens da base com truncantes.
- Reportar AUC-PR com baseline de 901/(901+75) no conjunto rotulado, calibração e percentual de VUS mantidas; não usar acurácia isolada.
- Presença no ABraOM está desbalanceada entre rótulos e não deve ser interpretada como evidência clínica isolada.

O primeiro relatório read-only superestimou start-loss ao tratar qualquer prefixo `p.Met1` como posição 1. As contagens acima usam a posição completa e foram cobertas por testes.
