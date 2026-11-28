# Causa raiz: onde a jornada genética trava (MODY e doenças raras no SUS)

Pesquisa rápida de 28/11/2026. **Confirmado** quer dizer que a fonte diz isso. **Hipótese** quer dizer que há indício, mas falta fonte direta.

## 1. Onde a jornada trava: ranking

| # | Trava | Evidência | Status |
|---|---|---|---|
| **1** | **Ninguém suspeita, então ninguém encaminha para o teste.** No MODY, quantos casos são achados depende de quantos médicos encaminham, não de quantos casos existem. | No Reino Unido, onde o teste é gratuito, a prevalência mínima confirmada por região acompanhou o número de encaminhamentos (**r = 0,96**). Os autores concluem que é preciso encaminhar mais para que a maioria receba diagnóstico genético ([Shields et al., Diabetologia 2010](https://www.doi.org/10.1007/S00125-010-1799-4)). Uma carta que cita esse estudo estima que ~90% dos casos de HNF1A-MODY no Reino Unido não foram identificados. No Brasil, uma revisão de 2025 cita a pouca familiaridade dos clínicos com os sinais de alerta ([Afya](https://portal.afya.com.br/endocrinologia/perspectivas-globais-no-diagnostico-de-mody)). Em doenças raras, **80,7%** dos pacientes passaram por vários serviços e **61,3%** receberam diagnóstico errado ([Rede RARAS/UnB, 2026](https://rederaras.unb.br/wp-content/uploads/2026/02/Relatorio-Sintese.pdf), relatório-síntese sem revisão por pares). A jornada média é de **5,4 anos** (Rede RARAS, 12 mil pacientes, 34 serviços públicos, [Orphanet J Rare Dis 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11523578/)). | Confirmado. O peso exato no Brasil é hipótese. |
| **2** | **Mesmo com suspeita, não há teste no SUS para MODY.** O exoma do SUS existe, mas só para centros de doenças raras. | Não achei procedimento de painel MODY no SUS nem avaliação da Conitec para MODY (hipótese: não existe; falta conferir no SIGTAP). Em Minas Gerais, um juiz negou um painel MODY para uma criança de 10 anos ([TJMG](https://bd.tjmg.jus.br/bitstreams/0d9464d7-e124-4e24-971d-ecbaf0e4ad30/download)). A diretriz da SBD manda começar pelos autoanticorpos porque são "mais acessíveis que o teste genético" ([SBD](https://diretriz.diabetes.org.br/classificacao-do-diabetes/)). O exoma no SUS (piloto desde out/2025) **só pode ser pedido por Serviço de Referência em Doenças Raras cadastrado** ([MS, Nota Informativa 3/2026](https://www.gov.br/saude/pt-br/composicao/saes/doencas-raras/exoma/nota-informativa-no-3-2026-cgrar-daet-saes-ms)). | Exoma restrito: confirmado. "Sem teste de MODY no SUS": hipótese forte. |
| **3** | **Quem faz o teste, muitas vezes, recebe resultado inconclusivo, e a reanálise não está organizada.** | Num exoma de 500 pacientes brasileiros com doença rara, o diagnóstico saiu em **31,6%**, ou seja, cerca de 2 em cada 3 ficaram sem resposta ([Sci Rep 2022](https://www.nature.com/articles/s41598-022-11932-z.pdf)). Nas coortes brasileiras de MODY, há muito caso "MODY-X", com suspeita forte e sem variante achada ([SciELO/AE&M](https://scielo.br/j/aem/a/Pt6QcYjFkR5kQK9XpzMHcDj)). Numa tese da USP, reanalisar os casos não resolvidos aumentou o diagnóstico em 9% a 26% ([USP 2024](https://www.teses.usp.br/teses/disponiveis/5/5135/tde-25042024-161527/publico/PedroCamposFrancoVersaoCorrigida.pdf)). A **Nota Técnica 121/2026 do MS** (texto lido) divide as VUS (variantes de significado incerto) do exoma do SUS em **6 categorias, de VUS 0 a VUS 5**. Só as categorias **4 ou 5** dão direito a testar os pais (duo ou trio) para tentar reclassificar a variante, com "maior prioridade para VUS com maior chance de reclassificação" ([NT 121/2026](https://www.gov.br/saude/pt-br/centrais-de-conteudo/publicacoes/notas-tecnicas/2026/nota-tecnica-no-121-2026-cgrar-daet-saes-ms)). Ou seja, **o analista do SUS agora precisa dar uma nota a cada VUS**, e é exatamente essa nota que a IA de variantes poderia propor. | Confirmado. "Não há reanálise no SUS" e "o médico da ponta não entende o laudo": hipótese. |

**Cuidado com 3 números da ideia atual:**
- "80% dos MODY são confundidos com DM1": o estudo de Shields fala em casos **não diagnosticados**, não em "confundidos com DM1".
- "64,4% inconclusivos no Genomas Raros": não achei a fonte.
- "300 a 350 geneticistas": não conferi.

## 2. MODY: o gargalo é a suspeita ou a interpretação?
**Resposta honesta: é a suspeita e o acesso ao teste, não a interpretação da variante.** A interpretação só pesa depois que alguém pediu o teste, e no SUS quase ninguém chega a essa etapa.

Já existe triagem clínica: a **calculadora MODY de Exeter** foi testada no Brasil. Em 391 pacientes de São Paulo, diagnosticados antes dos 35 anos, a acurácia passou de 95% nos cortes de 40% a 60% ([Santomauro, DMS 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC9900997)). Mas em 117 pacientes rotulados como DM1, só ~10% passaram de 30%, o que indica que o ponto de corte para brasileiros não está resolvido ([Peghinelli, Heliyon 2024](https://doaj.org/article/9bf662171e9f426783d2787411823760)).

**O que isso decide:**
- **Para MODY,** a IA certa é a de **triagem**: achar, entre os jovens tratados como DM1, quem tem perfil de MODY, com a calculadora recalibrada para brasileiros mais peptídeo C e autoanticorpos.
- **A IA de variantes com ABraOM** cabe melhor no **exoma de doenças raras do SUS**, onde a interpretação é de fato o gargalo.

Recomendação: **escolher um dos dois focos.** Se ficar com a IA de variantes, a história é a de doenças raras, com o MODY só como exemplo. O gancho é a **Nota Técnica 121/2026**: a IA propõe a categoria de VUS 0 a 5, ajustada ao DNA brasileiro (ABraOM), e o analista decide quem tem direito ao teste dos pais. Isso é "aplicação real" dentro de uma regra que já existe no SUS.

## 3. O que existe na Paraíba
- **CRMDR (Centro de Referência Multiprofissional em Doenças Raras), João Pessoa.** Foi inaugurado em 2022, o primeiro do Nordeste dedicado a doenças raras. Foi habilitado pelo MS (Portaria nº 5.037) e atende pacientes regulados de todo o estado ([Jornal da Paraíba](https://jornaldaparaiba.com.br/_/151351)). Tem médica geneticista na equipe, segundo os anais de um congresso.
- **Exoma no SUS.** A Paraíba estava entre os estados previstos para novas habilitações entre março e abril de 2026 ([Tribuna PR](https://www.tribunapr.com.br/noticias/parana/exame-genetico-no-sus-parana-e-escolhido-para-projeto-piloto/)). **Não confirmei** se a habilitação saiu. Para conferir, use a [planilha oficial por UF](https://www.gov.br/saude/pt-br/composicao/saes/doencas-raras/habilitacao/servicos-habilitados-uf.xlsx/view).
- **HULW/UFPB e Genomas SUS na Paraíba:** **não achei fonte.** É hipótese, então não citar no pitch.

## 4. O problema em 1 frase
> "No SUS, jovens com diabetes de origem genética passam anos tratados como diabetes tipo 1, com insulina diária, porque quase ninguém suspeita do diagnóstico e não há teste genético na rede para quem não está num centro de doenças raras. Pacientes com doença rara levam em média 5,4 anos para ter diagnóstico, e 2 em cada 3 exomas terminam sem resposta."

O teste "E daí?": a frase diz quem sofre, qual é o dano (anos de tratamento errado e de espera) e por que o dano continua.

## 5. Para validar
**Perguntas:**
1. Para o endocrinologista do SUS em João Pessoa: quantos jovens "DM1" com peptídeo C ainda detectável vocês veem, e por que não pedem o teste genético? É falta de suspeita ou falta de onde mandar?
2. Para o CRMDR: o exoma do SUS já chega aqui? Quando volta VUS, alguém reanalisa depois?
3. Para os mentores: o "E daí?" fecha melhor com triagem de MODY (antes do teste) ou com interpretação de VUS (depois do exoma)?

**Contatos públicos (instituições, não contatei nenhum):**
- CRMDR João Pessoa, ligado à Secretaria Municipal de Saúde.
- Ambulatório de Endocrinologia do HULW/UFPB (Ebserh).
- Centro de Ciências Médicas da UFPB, área de genética médica (hipótese: existe o serviço).

## Sem fonte (não usar como fato)
Painel MODY no SIGTAP; habilitação do exoma na Paraíba; HULW no Genomas SUS; reanálise de VUS no SUS; os 64,4% do Genomas Raros; o número de geneticistas.
