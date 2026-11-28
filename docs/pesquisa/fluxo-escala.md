# Fluxo e escala: como o laudo genético do SUS chega ao médico (MODY/VUS)

Pesquisa de 28/11/2026. **Confirmado** = li na fonte oficial. **Hipótese** = falta fonte.

## 1. Como o laudo chega hoje
```
UBS/médico ─(regulação)→ SRDR (centro de referência) ─(REDCap + amostra pelos Correios)→ Laboratório nacional
Laboratório ─(laudo estruturado em "plataforma digital validada", 60 dias)→ SRDR ─(devolutiva + aconselhamento + prontuário do SRDR)→ paciente
SRDR ─ ? → UBS / e-SUS APS / RNDS   ← sem regra escrita (hipótese)
```
- **O exoma do SUS** (Portaria GM/MS 10.276/2026) **só pode ser pedido por um Serviço de Referência em Doenças Raras (SRDR)** cadastrado. O caso é registrado no **REDCap**, um sistema de formulários de pesquisa. O sequenciamento e o laudo ficam no **LBM do Instituto Nacional de Cardiologia (LN1)**, com o **IFF/Fiocruz (LN2)** de reserva, que também faz "interpretação de variantes" e "reanálise clínica". O prazo é de **60 dias** depois da extração do DNA. O laudo vai **para o SRDR**, e cabe ao SRDR "a incorporação ao prontuário do paciente" e o aconselhamento. A análise e o laudo são "federados, compartilhados entre o laboratório e os serviços de referência" ([MS, Nota Informativa 3/2026](https://www.gov.br/saude/pt-br/composicao/saes/doencas-raras/exoma/nota-informativa-no-3-2026-cgrar-daet-saes-ms)). **Confirmado.**
- **Como a VUS aparece no laudo:** cada VUS recebe uma nota de 0 a 5. As notas 4 e 5 vão para a 1ª página e dão direito a testar os pais (duo ou trio) ([NT 121/2026](https://www.gov.br/saude/pt-br/centrais-de-conteudo/publicacoes/notas-tecnicas/2026/nota-tecnica-no-121-2026-cgrar-daet-saes-ms)). Os critérios ACMG/ClinGen vêm da [NT 140/2026](https://www.gov.br/saude/pt-br/centrais-de-conteudo/publicacoes/notas-tecnicas/2026/nota-tecnica-no-140-2026-cgrar-daet-saes-ms). **Confirmado.**
- **Chegada à UBS:** nenhuma das notas manda o laudo para a atenção primária. A RNDS (rede nacional de dados de saúde) tem um modelo padrão para resultado de exame laboratorial (REL), em FHIR ([guia RNDS](https://kyriosdata.github.io/rnds-ig/StructureDefinition-BRResultadoExameLaboratorial-1.0.html)). Mas a lista de exames aceitos é de exames comuns, como hemograma e creatinina ([MS 2025](https://www.gov.br/saude/pt-br/centrais-de-conteudo/apresentacoes/2025/modelos-informacionais-do-rel-rac-e-teleinterconculta.pdf)). Só UBS com o PEC e-SUS APS acessam a RNDS ([Boletim Conecte SUS](https://www.gov.br/saude/pt-br/composicao/seidigi/boletins-conecte-sus/boletim-conecte-sus-vol-27.pdf)). "O laudo genético não chega à UBS pelo sistema; vai em papel ou PDF com o paciente ou pela contrarreferência": **hipótese.**
- **MODY:** não achei painel de MODY no SUS. Se um caso de MODY pode entrar no exoma pelo SRDR é **hipótese** (é preciso perguntar ao CRMDR).

**Correção para o pitch:** pelas regras oficiais, o laboratório **não manda o laudo para a UBS**. Ele manda para o SRDR, e o SRDR conversa com o paciente e com a rede.

## 2. Por onde a ferramenta entraria (sem prometer integração)
1. **Hoje, sem integração:** o analista ou geneticista do laboratório ou do SRDR cola a variante (gene + mudança). A ferramenta devolve a **nota de VUS 0–5 sugerida**, com motivos e frequência no ABraOM, e um **resumo em PDF em português claro**. O SRDR anexa esse PDF ao laudo, que já é estruturado, e à contrarreferência. É o caminho que já existe.
2. **Próximo passo, se o MS quiser:** a mesma saída em **FHIR**, nos recursos Observation e DiagnosticReport, que é o padrão da RNDS. Isso daria um caminho até o PEC. **Não existe hoje** um perfil RNDS para laudo genético, então isso é proposta, não integração.
3. **O que não fazer:** não dizer que "o médico da UBS recebe automaticamente" nem que "está integrado ao e-SUS".

## 3. Números de escala
| Número | Valor | Fonte | Status |
|---|---|---|---|
| Serviços habilitados em doenças raras | **50** (37 de referência + 13 de atenção especializada) em **17 UFs** | [planilha oficial do MS por UF](https://www.gov.br/saude/pt-br/composicao/saes/doencas-raras/habilitacao/servicos-habilitados-uf.xlsx/view), atualizada em 17/09/2026; contei as linhas | confirmado |
| Na Paraíba | **2**: o CRMDR em João Pessoa (Portaria 5.037/2024) e o HUAC-Ebserh em Campina Grande (Portaria 10.292/2026) | mesma planilha | confirmado |
| Laboratórios do exoma no SUS | **2** nacionais: INC (principal) e IFF/Fiocruz (apoio) | Nota Informativa 3/2026 | confirmado |
| Meta de exames | **~20 mil pacientes/ano**, R$ 26 mi/ano | [Agência Brasil, fev/2026](https://agenciabrasil.ebc.com.br/saude/noticia/2026-02/doencas-raras-nova-tecnologia-do-sus-reduz-tempo-de-diagnostico) | confirmado (meta anunciada, não volume real) |
| Uso inicial | **412** sequenciamentos e **175** laudos em 90 dias | [CNN, 27/02/2026](https://www.cnnbrasil.com.br/saude/nova-tecnologia-do-sus-reduz-tempo-de-diagnostico-para-doencas-raras/) | confirmado (notícia) |
| Exomas que terminam sem diagnóstico | **~68%** (31,6% de diagnóstico em 500 brasileiros) | [Sci Rep 2022](https://www.nature.com/articles/s41598-022-11932-z.pdf) | confirmado (estudo, não dado do SUS) |
| VUS por ano no SUS | — | não achei | sem fonte |

Quantos SRDRs já estão ativados no exoma: não achei a lista. A meta era todas as UFs até abril/2026, sem confirmação.

## 4. Frase de escala para o pitch
> "Hoje, todo exoma do SUS passa por 2 laboratórios nacionais e volta para 50 centros de referência em 17 estados, 2 deles na Paraíba. A meta é de 20 mil exames por ano, e a regra do Ministério já manda dar a cada VUS uma nota de 0 a 5. Nossa ferramenta entra exatamente nessa nota e no resumo que o centro anexa ao laudo, sem trocar nenhum sistema."

Não usar: "integrado ao e-SUS/RNDS", "chega a qualquer UBS" e "número de VUS por ano".
