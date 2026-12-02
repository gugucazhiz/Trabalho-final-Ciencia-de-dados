# Metodologia do Ranking dos Docentes da UFRN — versão 1.1.0

> **v1.1.0:** a flag de gestão passou a valer só para **direção e chefia** (coordenação de curso ou de pós-graduação deixou de contar), e quem a tem recebe **+5 pontos** no score, com teto de 100 (§6).

Este documento explica, para qualquer pessoa, **de onde vem cada número** do ranking e **como refazer a conta**. Tudo o que está aqui está implementado em [`etl/ranking_etl/`](../etl/ranking_etl/), e os parâmetros ficam em [`config.py`](../etl/ranking_etl/config.py).

## 1. O que o ranking é — e o que não é

O ranking resume, num número de 0 a 100, a **atividade registrada em dados abertos oficiais** de cada docente do quadro permanente da UFRN em ensino, pesquisa, extensão e transparência pública.

Ele **não** mede o mérito acadêmico de forma completa. Fica de fora tudo o que os dados abertos não registram: publicações (o dataset de produção do portal termina em 2020), orientação de pós-graduação, gestão informal, qualidade científica, impacto social. Também **não** substitui a avaliação de desempenho prevista em lei. As notas são **relativas ao próprio departamento**: 80 pontos em Física e 80 em Enfermagem significam "perto do topo do seu departamento", não "a mesma produção".

## 2. Fontes

Todos os dados vêm do portal [dados.ufrn.br](https://dados.ufrn.br), exceto a dimensão de transparência, que vem da página pública do SIGAA.

| Dimensão | Dataset | Uso |
|---|---|---|
| Cadastro | `docentes`, `pessoas` (servidores) | Universo, lotação, admissão; nomes para detectar homônimos |
| Cadastro | `unidades`, `unidades-academicas` | Hierarquia departamento → centro |
| Ensino | `turmas` (6 semestres) | Turmas e carga horária por docente |
| Ensino | `avaliacoes-de-docencia` | Notas dadas pelos discentes por turma |
| Ensino | `matriculas-componentes` (6 semestres) | Alunos aptos a avaliar → taxa de resposta |
| Pesquisa | `pesquisadores` | Nº de projetos de pesquisa (coordenador / internos / externos) |
| Pesquisa | `bolsistas-de-iniciacao-cientifica` | Orientações de IC |
| Pesquisa | `grupos-de-pesquisa` | Liderança de grupo |
| Extensão | `atividades-de-extensao` | Ações coordenadas, tipo, discentes envolvidos |
| Exceções | `ausencias`, `funcoes` | Afastamentos, licenças, cessões, cargos de gestão |
| Ligação de chaves | `projetos-de-ensino` | Único dataset que traz `siape` e `id_servidor` na mesma linha |
| Transparência | `sigaa.ufrn.br/sigaa/public/docente/portal.jsf?siape=…` | Campos do perfil público e data de atualização do Lattes |

Cada execução grava o **sha256 de cada arquivo baixado** (`data/raw/real/manifesto.json`, copiado para `dim_ciclo_apuracao.hash_insumos`). Com os mesmos arquivos e a mesma versão do código, o resultado é idêntico.

## 3. Universo e janela

- **Quem entra:** docentes do quadro permanente presentes no dataset `docentes`, ou seja, vínculo Ativo Permanente, Exercício Provisório, Excedente de Lotação, Colaborador ou Cedido.
- **Quem fica fora:** substitutos, temporários e visitantes, porque os contratos curtos tornam a comparação injusta.
- **Cedidos** aparecem na base com as notas calculadas, mas **sem posição nem estrelas**, por estarem fora da UFRN.
- **Janela:** os 6 últimos semestres com turmas e matrículas publicadas. No ciclo 2025.2, vai de 2023.1 a 2025.2. Pesquisa e extensão usam os anos civis correspondentes (2023–2025).

## 4. Indicadores

| Dimensão (peso) | Indicador | Peso na dimensão | Valor bruto | Transformação |
|---|---|---|---|---|
| **Ensino (35%)** | `ENS_AVAL` Avaliação discente | 70% | Média das turmas da nota amortecida (§5.1), ponderada pelo tamanho da turma | linear |
| | `ENS_CARGA` Carga didática | 30% | Σ carga horária dedicada ÷ semestres disponíveis | linear |
| **Pesquisa (30%)** | `PESQ_PROJETOS` Projetos | 45% | internos + externos + coordenados (a coordenação conta em dobro) | log(1+x) |
| | `PESQ_IC` Iniciação Científica | 40% | Orientações de IC iniciadas na janela | log(1+x) |
| | `PESQ_GRUPO` Grupo de pesquisa | 15% | 1 se coordena um grupo consolidado | linear |
| **Extensão (20%)** | `EXT_ACOES` Ações coordenadas | 70% | Σ pesos: Programa 3, Projeto 2, demais 1 | log(1+x) |
| | `EXT_DISCENTES` Discentes envolvidos | 30% | Σ discentes nas ações | log(1+x) |
| **Transparência (15%)** | `DIG_PERFIL` Perfil SIGAA | 45% | Fração de 5 campos preenchidos | fração |
| | `DIG_LATTES` Lattes atualizado | 45% | 1 até 6 meses, caindo linearmente até 0 aos 24 meses | fração |
| | `DIG_CANAIS` Canais declarados | 10% | 1 se declara GitHub, YouTube ou página pessoal | linear |

Regras de inclusão:
- **Ensino:** turmas excluídas ou canceladas não contam. A nota bruta da turma é a média de *postura profissional* e *atuação profissional*. A **autoavaliação do aluno** é guardada, mas não entra no score, porque avalia o aluno e não o docente.
- **Extensão:** só contam ações em situação que comprova execução (Concluída, Em execução, Aprovado com/sem recursos, Pendente de relatório). Removidas, canceladas e não aprovadas não contam. "Ação integrada" = tipo **Programa**.
- **Transparência:** mede se o perfil público está preenchido e atualizado, **não popularidade**. Não há contagem de seguidores ou visualizações, e o LinkedIn não é usado.

O `log(1+x)` faz com que a diferença entre 0 e 3 projetos pese mais do que a diferença entre 20 e 23.

## 5. Tratamento estatístico

### 5.1 Amortecimento bayesiano das avaliações (por turma)

Uma turma de 2 alunos com média 10 não pode valer o mesmo que uma turma de 40 alunos. Para cada turma:

```
n_ef   = tamanho da turma
nota   = (n_ef × média_da_turma + k × μ) / (n_ef + k)        com k = 10
```

- **μ (prior)** é a média, ponderada por `n_ef`, da população de referência do docente (§5.3) naquele semestre. Se essa população somar menos de 30 discentes no semestre, usa-se a média institucional.
- **Por que o tamanho da turma, e não o número de respondentes?** O campo `qtd_discentes` do dataset é, segundo o [dicionário oficial](https://dados.ufrn.br/dataset/avaliacoes-de-docencia), a *"quantidade de discentes da turma"*. **O portal não publica quantos alunos responderam.** O tamanho da turma é o teto dos respondentes, então turmas pequenas continuam fortemente amortecidas.
- **Taxa de resposta (preparado, inativo).** O pipeline já sabe calcular a taxa (respondentes ÷ alunos *distintos* aptos a avaliar, vindos de `matriculas-componentes`) e reduzir a evidência quando ela fica abaixo de 50%. Isso entra em vigor automaticamente se o portal passar a publicar o número de respondentes. Até lá, `taxa_resposta` fica nula na base.

*Exemplo:* turma de 2 alunos com média 10, μ = 9,3. A nota fica em (2×10 + 10×9,3)/12 = **9,42**, e a turma move pouco a nota. Uma turma de 40 alunos com a mesma média ficaria em (40×10 + 10×9,3)/50 = **9,86**.

### 5.2 Winsorização e Min-Max (0 a 100)

Para cada indicador, dentro da população de referência:

```
lo = percentil 5    hi = percentil 95
normalizado = 100 × (clip(x, lo, hi) − lo) / (hi − lo)
```

A winsorização (corte em p5/p95) impede que um único outlier comprima todos os colegas. Se um docente tem 22 orientações de IC e o resto do departamento tem de 0 a 4, quem tem 4 fica perto de 100 em vez de 51.

Casos degenerados:

| Situação | Resultado |
|---|---|
| hi = lo = 0, mas alguém do grupo tem valor > 0 | quem tem valor > 0 recebe 100; quem tem 0 recebe 0 |
| **Ninguém** do grupo tem o indicador (máximo = 0) | **não observado**: o indicador é desconsiderado, não vira zero, porque o dado não cobre aquele grupo |
| Todos empatados num valor positivo | 50 |

### 5.3 População de referência (normalização por unidade)

A normalização é feita **dentro do departamento de lotação**, para não comparar áreas com culturas de produção diferentes. Se o departamento tiver menos de 5 docentes elegíveis, a referência passa a ser o **centro** inteiro. Se ainda assim faltar, a **instituição**. As estatísticas usadas (mínimo, máximo, média, p5, p95, n) ficam publicadas em `fato_estatistica_grupo`.

### 5.4 Nota da dimensão e redistribuição de pesos

```
N_dimensão = Σ (peso_indicador × normalizado) / Σ peso_indicador      (só indicadores observados)
Score      = Σ peso_efetivo_d × N_d
peso_efetivo_d = peso_d / Σ pesos das dimensões disponíveis
```

**NULL não é zero.** Uma dimensão sem dado aplicável é retirada, e seu peso é redistribuído proporcionalmente entre as outras. Exemplos: Ensino de quem esteve afastado a janela inteira, ou Transparência de quem não teve o perfil coletado.

*Exemplo:* um docente afastado para doutorado nos 6 semestres tem Ensino = NULL. Os pesos efetivos passam a ser Pesquisa 0,30/0,65 = 46,2%, Extensão 30,8% e Transparência 23,1%.

## 6. Situações funcionais

As situações abaixo aparecem como **etiquetas** nos cartões e no filtro da aplicação, com os mesmos nomes:

- **Direção/chefia:** exercício de cargo de direção ou chefia (reitoria, pró-reitoria, direção, chefia de departamento, setor ou gabinete etc.).
- **Licença:** licença gestante, adotante, paternidade ou saúde.
- **Afastamento p/ capacitação:** mestrado, doutorado, pós-doutorado, licença capacitação, estudo ou missão no exterior.
- **Ingresso recente:** admitido há menos de 2 anos. Só informa que o histórico é curto e não altera a nota.
- **Cedido (fora do ranking):** servidor emprestado a outro órgão público, como a EBSERH (hospitais universitários), ministérios, outras universidades ou governos, por requisição ou mandato eletivo ou classista. Continua no quadro, mas trabalha em outro lugar. Por isso fica fora da ordenação (sem posição e sem estrelas). As notas continuam calculadas e visíveis na busca.

| Situação | Fonte | Efeito |
|---|---|---|
| Afastamento para mestrado, doutorado ou pós-doc; licença capacitação | `ausencias` | Cada semestre com ≥ 50% de afastamento sai da divisão da carga didática. Com 0 semestres disponíveis, Ensino = NULL |
| Licença gestante, adotante, paternidade ou saúde | `ausencias` | Mesmo tratamento |
| **Direção ou chefia** por ≥ 180 dias na janela: designação titular CD, FG ou FC cuja atividade seja reitor/vice, pró-reitor, diretor, chefe (departamento, setor, gabinete), superintendente, secretário, corregedor, ouvidor ou auditor | `funcoes` | `ENS_CARGA` não é cobrado; sem nenhuma turma, Ensino = NULL. **+5 pontos no score** (§7). Coordenação de curso/pós (FUC, FCC, "coordenador"), assessoria e substituição eventual (FSR) não contam |
| Cessão, requisição ou mandato vigente no fim da janela | `ausencias`, `docentes.vinculo` | Inelegível: sem posição e sem estrelas |
| Admissão há menos de 2 anos | `docentes.admissao` | Entra normalmente, com o selo "Ingresso Recente" |

## 7. Bônus de direção/chefia, estrelas, selos e confiança

**Bônus de direção/chefia.** Para quem tem a flag de direção/chefia:

```
score_final = min(100, score_base + 5)
```

`score_base` é a soma das contribuições dos indicadores (§5.4). O bônus fica numa coluna própria (`bonus_gestao`), visível na decomposição de cada nota. As estrelas e as posições usam o `score_final`.

| Estrelas | Faixa | Rótulo |
|---|---|---|
| ★★★★★ | 85,0 – 100 | Excelência |
| ★★★★ | 70,0 – 84,9 | Destaque |
| ★★★ | 50,0 – 69,9 | Ativo / Regular |
| ★★ | 30,0 – 49,9 | Em Desenvolvimento |
| ★ | 0 – 29,9 | Em Desenvolvimento |

**Selos** (não alteram a nota):

| Selo | Critério |
|---|---|
| Destaque em Ensino | Ensino ≥ 90 com ≥ 30 discentes nas turmas avaliadas |
| Destaque em Pesquisa / Extensão | Nota da dimensão ≥ 90 |
| Tripé Universitário | Ensino, Pesquisa e Extensão todas ≥ 60 |
| Formador de Cientistas | ≥ 5 orientações de IC |
| Perfil Transparente | SIGAA 100% preenchido e Lattes com ≤ 6 meses |
| Ingresso Recente / Direção-Chefia | Informativos (o bônus de direção/chefia está na nota, não no selo) |

**Índice de confiança (0–1):** média de (a) cobertura de dimensões (n/4), (b) volume de discentes nas turmas avaliadas (cheio a partir de 60 na janela) e (c) confiança média dos vínculos de extensão. Nota alta com confiança baixa deve ser lida com cautela.

**Posição:** empates dividem a mesma posição.

## 8. Quem é quem: ligação de identidades

Os datasets identificam o docente de quatro formas diferentes. A regra-mãe é: **atribuir produção à pessoa errada é pior do que não atribuir.**

1. `siape` direto (turmas, ausências, funções).
2. `id_docente` (avaliações) → `siape` pela própria turma avaliada, confirmando o nome. Só aceito sem nenhum conflito.
3. `id_servidor` (pesquisadores, IC, grupos) → `siape` por `projetos-de-ensino`, ou por nome exato na mesma unidade ou centro.
4. Extensão, que só traz o nome do coordenador: nome exato na mesma unidade ou centro, ou nome único em toda a UFRN.

5. **Confirmação pelo SIGAA** do que ficou pendente: para cada candidato, a página pública dele no SIGAA é aberta (abas Extensão, Pesquisa ou Disciplinas) e conta-se quantos dos registros pendentes aparecem lá. Isso inclui os títulos das ações, os códigos dos projetos de IC e as turmas (semestre + código da disciplina). Com pelo menos 80% dos registros encontrados, nome parecido (≥ 75% nas avaliações, para não confundir colegas de turma; ≥ 60% nos demais) e um único candidato confirmado, o vínculo é feito automaticamente, com o método `CONFIRMADO_SIGAA`. Candidatos cuja página não tem nenhum dos registros são descartados da revisão.

Os nomes são comparados sem acento e sem pontuação. JR vira JUNIOR, mas **sufixos nunca são removidos**.

**Homônimos**, contados entre todos os servidores (inclusive técnicos e aposentados), nunca são resolvidos só pelo nome. **Semelhanças aproximadas** (erros de digitação) não pontuam: vão para `core.vinculo_pendente` até a confirmação pelo SIGAA ou uma curadoria humana, que grava a correção em `etl/curadoria/vinculos_manuais.csv`. A decisão humana sempre prevalece sobre a automática. A taxa de vínculo de cada dataset é publicada no relatório de qualidade.

## 8.1 Relatos de estudantes (fora da nota)

Estudantes podem relatar, de forma anônima, se foram aprovados ou reprovados numa disciplina que o docente lecionou na janela (a lista de disciplinas vem de `turmas` + `componentes-curriculares`, gerada pelo ETL em `disciplinas.json`). Os relatos ficam num banco Postgres (Supabase) atrás da API.

- **Não entram no score, nas estrelas nem nos selos.** Servem só para consulta e para filtrar ou ordenar a lista pela taxa de aprovação relatada ou pela disciplina lecionada.
- **Anônimos e não verificados.** Não há login. Cada navegador ou app gera um UUID aleatório; o servidor guarda só o hash dele (com sal secreto), para que a pessoa possa trocar ou desfazer o próprio relato. Um relato por dispositivo, docente e disciplina.
- **Limite de envios:** 20 por hora por dispositivo e 30 por hora por IP (o IP também só é guardado como hash).
- A taxa aparece sempre junto do número de relatos que a sustenta.

## 9. Privacidade (LGPD)

- **Dados funcionais.** São usados só dados funcionais de servidores públicos que a própria UFRN já publica.
- **Página do SIGAA.** Ela embute o currículo Lattes inteiro, com endereço e local de nascimento. O coletor extrai **somente** quais campos estão preenchidos, o link e a data de atualização do Lattes e links públicos declarados. O HTML não é armazenado.
- **Coleta.** É feita a 1 requisição por segundo, com cache de 30 dias.
- **Dados de discentes.** Nomes e matrículas de discentes não entram na base curada. Fica só o `id_discente` interno das orientações de IC, que o portal já publica; nas matrículas, o portal já entrega o discente como hash.

## 10. Limitações conhecidas

- **Pesquisa.** O portal só publica a *contagem* de projetos por pesquisador, um retrato sem data. `projetos-de-pesquisa` não identifica o coordenador em 99,7% das linhas e termina em 2019. Produção bibliográfica (`indicadores-de-pesquisa`) e orientações de pós (`orientacoes-docentes`) terminam em 2020, por isso não são usadas.
- **Extensão** só registra o coordenador. Membros de equipe não são creditados.
- **Ensino básico (NEI, Escola Agrícola de Jundiaí, Escola de Música).** Parte da docência pode não estar no dataset `turmas`. Onde ninguém do grupo tem o dado, ele é tratado como não observado. Docentes individuais sem turmas registradas recebem Ensino 0, conforme a regra geral, e aparecem no relatório de qualidade para revisão.
- **Semestres.** São aproximados pelo calendário civil (jan–jun, jul–dez) para cruzar com afastamentos.
- **Normalização por departamento.** Como ela é relativa, a nota de um docente pode mudar quando colegas entram, saem ou mudam de produção.

## 11. Como refazer a nota de um docente

1. Em `fato_score_componente`, filtre o docente. Cada linha traz `valor_bruto`, `valor_tratado`, `grupo_min` (p5), `grupo_max` (p95), `valor_normalizado` e `contribuicao_pontos`.
2. A soma de `contribuicao_pontos` é o `score_base`. Somando `bonus_gestao`, dá o `score_final`.
3. As estatísticas do grupo estão em `fato_estatistica_grupo`. As notas de cada turma, com prior e nota amortecida, estão em `fato_avaliacao_turma`.

```bash
cd etl
pip install -r requirements.txt
python -m ranking_etl.pipeline --fonte real            # baixa os dados e calcula
python -m pytest                                       # 80 testes das regras acima
```
