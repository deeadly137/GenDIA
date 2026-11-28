# LEIA PRIMEIRO — Projeto MODY (status de 28/11, 11h05)

**A ideia atual é MODY.** A ideia de calçadas foi abandonada: ignore as pastas antigas.
O plano completo (escopo, contratos, divisão, etapas, riscos) está no Google Docs da equipe:
https://docs.google.com/document/d/1SM7_wfxYBBhm0v3s5EHwjoAba4b25q8n2_gU3kJxs50/edit

## Para agentes de IA (o Tech Lead do Gustavo e outros)
- Siga o plano do Google Docs. **Não baixe os dados de novo:** já estão prontos nesta pasta, em `dados/`.
- Não mude os contratos (colunas, API, pastas) sem combinar com a equipe.
- Use só números marcados "confirmado" em `pesquisa/verificacao-numeros.md`.

## Dados prontos (`dados/`, todos em GRCh38)
| Arquivo | O que é | Linhas |
| :--- | :--- | :--- |
| `features_mody.tsv` | **Tabela do modelo** nas colunas do contrato (`variante_id` = chr-pos-ref-alt), 7 genes de MODY, só missense. `esm_delta` vazio por enquanto (o cálculo sai por volta de 11h45 e entra aqui) | 3.829 |
| `clinvar_genes.tsv` | ClinVar filtrado (12 genes) | 32.048 |
| `alphamissense_genes.tsv` | AlphaMissense dos genes, incluindo HNF1A e KCNJ11 | 66.802 |
| `gnomad_genes.tsv` | gnomAD v4: af_total, af_amr (latino), af_afr, af_nfe, homozigotos | 26.595 |
| `abraom_genes.tsv` | ABraOM (WGS-1171), frequência brasileira por variante | 13.983 |

**Contagens importantes (7 genes de MODY, missense):**
- 1.316 variantes com rótulo: **1.239 patogênicas/prováveis e só 77 benignas/prováveis** → desequilíbrio forte.
- 2.513 sem rótulo: 2.056 VUS e 364 conflitantes.
- 76 variantes no ABraOM, das quais 51 são VUS ou conflitantes. É o material real para a demo do "filtro brasileiro".

**Uso do ABraOM:** uso acadêmico e não comercial; citar Naslavsky et al. 2022. **Não colocar os arquivos brutos no repositório público.**

## Pesquisa (`pesquisa/`)
- `causa-raiz.md` — onde a jornada trava. No MODY, a trava principal é **a suspeita clínica e o acesso ao teste**; a interpretação da variante é a segunda trava.
- `verificacao-numeros.md` — números conferidos, errados e sem fonte.
- `desenho-modelo.md` — desenho do modelo, validação honesta e riscos (o AlphaMissense sozinho já tem AUC ~0,95).
- `viabilidade.md` — como os dados foram obtidos, tempos, comandos de instalação e plano B.

## Ambiente testado
- Python 3.13, torch 2.15 (CPU), transformers 5.24, shap 0.54, lightgbm 4.7, fastapi, google-genai.
- ESM-2 `facebook/esm2_t6_8M_UR50D`: 0,55 s por mutação, mais ~50 s para carregar.
- Gemini: `gemini-3.6-flash` funciona, com tempo de 11 a 30 s. Use `gemini-3.5-flash-lite` nos testes. Os modelos "flash" aceitam só 20 pedidos por dia no plano gratuito, então **cada pessoa deve usar a própria chave**.
- Armadilha: não rodar Python com `-I` neste computador.

## Próxima ação de cada pessoa (etapa 1, 11h00–12h00)
- **Alane:** contar os rótulos reais, decidir como tratar as 77 benignas (benignas fracas do gnomAD + pesos de classe + AUC-PR) e definir o corte por data; criar uma versão falsa de `prever()`.
- **Gustavo:** repositório + pastas; copiar `dados/features_mody.tsv` para `data/`; esqueleto do FastAPI com `/api/analisar` usando a versão falsa.
- **Laura:** Vite + React; tela única com um exemplo fixo no formato da resposta da API (está no Google Docs, seção 5).
- **João:** mentoria (pergunta-chave: "a trava é a suspeita clínica ou a interpretação?"); frase do problema; escolher com o Gustavo 5–8 casos entre as 51 VUS do ABraOM.
