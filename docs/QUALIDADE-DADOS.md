# Qualidade dos dados — escopo missense

## Regras aplicadas

- Aceito apenas `p.XxxNúmeroYyy` com aminoácidos distintos.
- Excluídos stop-gain (`...Ter`), start-loss (`p.Met1...`, somente posição 1) e stop-loss (`p.Ter...`).
- `p.Met1513Ile`, por exemplo, é missense e permanece.
- Aceito `variante_id` somente com nucleotídeos A/C/G/T.
- As 19 variantes `p.Met1` são movidas para `data/quarentena.tsv` com motivo `start_loss_p.Met1`.

## Contagens verificadas

| Conjunto | Linhas |
|---|---:|
| Fonte `features_mody.tsv` | 3.829 |
| Missense | 3.470 |
| Start-loss `p.Met1` em quarentena | 19 |
| Outros não missense em quarentena | 340 |
| ID inválido em quarentena | 1 |
| Parquet final válido | 3.469 |
| Quarentena total | 360 |

No Parquet final: 901 rótulos patogênicos/prováveis, 75 benignos/prováveis e 2.493 sem rótulo. Há 76 registros com ABraOM.

## Contagens alélicas (`ac_gnomad`, `an_gnomad`, `ac_abraom`, `an_abraom`)

Fontes externas não versionadas: `data/raw/` ou os caminhos definidos por `MODY_GNOMAD_TSV` e `MODY_ABRAOM_TSV`.
- gnomAD v4: colunas `variant_id`, `ac_total`, `an_total`.
- ABraOM: colunas `Chr`, `Start`, `Ref`, `Alt`, `Allele_ALT_count`, `Allele_number`; `variant_id` construído como `Chr-Start-Ref-Alt`.

Join realizado por `variante_id` (left join). Valores permanecem nulos quando não há correspondência. Sem as fontes, o enriquecimento é opcional: o Parquet versionado continua utilizável e os testes não regravam os dados.

| Fonte | Registros com match no Parquet final | Total no Parquet final |
|---|---|---:|
| gnomAD | 1.758 | 3.469 |
| ABraOM | 76 | 3.469 |

Validação: `ac <= an` e `an > 0` linha a linha para todos os registros preenchidos.

Citação ABraOM: Naslavsky et al. 2022.

## Duplicatas

Há 51 pares `(gene, mudanca_proteina)` com mais de um registro nucleotídico no Parquet final, totalizando 102 linhas; 9 pares têm rótulos divergentes. A API não escolhe ao acaso: retorna HTTP 409 até receber `variante_id`.

## Riscos para o modelo de Alane

- Separar treino/validação por data e por posição genômica para evitar leakage entre mudanças nucleotídicas da mesma proteína.
- Não imputar `esm_delta`, ausente em toda a base.
- `am_score` está ausente em apenas 3 registros após o filtro missense; não reutilizar as contagens da base com truncantes.
- Reportar AUC-PR com baseline de 901/(901+75) no conjunto rotulado, calibração e percentual de VUS mantidas; não usar acurácia isolada.
- Presença no ABraOM está desbalanceada entre rótulos e não deve ser interpretada como evidência clínica isolada.

O primeiro relatório read-only superestimou start-loss ao tratar qualquer prefixo `p.Met1` como posição 1. As contagens acima usam a posição completa e foram cobertas por testes.
