# Roadmap

[English](ROADMAP.md) | **Português**

Meta: cobrir os comandos do Stata 14, incluindo gráficos, com a interface o mais próxima possível da original.

**A versão 1.0** sai quando todos os comandos do Stata 14 estiverem cobertos. Os comandos que ainda faltam estão em [Faltam para a 1.0](#faltam-para-a-10); o que vem depois está em [Depois da 1.0](#depois-da-10).

As fases estão em ordem de dependência. Cada uma termina com algo que dá para abrir, testar e comparar com o Stata (ver [docs/testing.pt-BR.md](docs/testing.pt-BR.md)). Os prazos não são estimados de antemão. Cada fase é dividida em pull requests revisáveis.

[![Comandos implementados por área](https://yaskepalhares.github.io/opendta/roadmap-coverage.pt-BR.svg)](https://yaskepalhares.github.io/opendta/?lang=pt)

Um bloco por área de [Faltam para a 1.0](#faltam-para-a-10): o tamanho é o número de comandos e a cor, a parcela já implementada (opções de comandos existentes não entram na conta). Ele é redesenhado a cada merge no `main`. **[Abra a versão interativa](https://yaskepalhares.github.io/opendta/?lang=pt)** para ver os comandos de cada área e procurar um comando.

## Fase 0: fundação ✅

- [x] Lexer de do-files: comentários, `///`, `#delimit`
- [x] Macros locais e globais, expansão aninhada, `=exp`, incremento, funções estendidas básicas
- [x] Expressões: precedência, regras de missing, strings, primeira leva de funções
- [x] `display` com formatos e diretivas
- [x] Controle de fluxo: `forvalues`, `foreach`, `while`, `if`/`else`, `continue`
- [x] Prefixos `quietly`, `noisily` e `capture`; `do`, `run` e `include`
- [x] Códigos de erro `r(#)` e eco de comandos e blocos no padrão do Stata
- [x] Interface: Results, Command, Review, Variables, Properties, menus e barra de ferramentas
- [x] Console, modo batch e ferramenta de comparação com logs do Stata
- [x] Testes automáticos e integração contínua

## Fase 1: dados em memória e arquivos ✅

**1a ✅**
- [x] Conjunto de dados com tipos `byte`, `int`, `long`, `float`, `double`, `str#` e `strL`, com a precisão de `float` reproduzida
- [x] varlists: abreviações, curingas (`*`, `?`, `~`), intervalos (`a-c`), `_all`
- [x] Qualificadores `if` e `in` e o prefixo `by`/`bysort` (pesos são reconhecidos na sintaxe; o uso chega com os comandos estatísticos)
- [x] `_n`, `_N`, `x[_n-1]`, `sum()` e expressões vetorizadas; `replace` sequencial com subscritos
- [x] `clear`, `set obs`, `describe`, `list`, `generate`, `replace`, `drop`, `keep`, `rename`, `order`, `sort`, `gsort`, `label` (variable/define/values/list/dir/drop/data), `format`, `count`, `compress`, `input`
- [x] Janelas Variables e Properties ligadas aos dados

**1b ✅**
- [x] Leitura e gravação próprias de `.dta` nos formatos 117 (13), 118 (14) e 119, com rótulos de valor, notas e características; verificação cruzada com a ReadStat nos testes
- [x] Leitura de `.dta` antigos (até 115, Stata 12 e anteriores) pela ReadStat (`pip install pyreadstat`)
- [x] `use`, `save`, `saveold`, `recast`, `notes`, `char`, `type`, `erase`, `browse`/`edit`
- [x] `insheet`, `outsheet`, `import delimited`, `export delimited`
- [x] File > Open/Save, arrastar e soltar `.dta`, Data Browser somente leitura

**1c ✅**
- [x] Formatos 113–115 (Stata 8–12): leitura própria; gravação 114/115 com `saveold, version(11|12)`
- [x] `import excel`/`export excel` (.xlsx e .xls)
- [x] `infile` (formato livre e com dicionário), `infix`, `file open/write/read/close`
- [x] Data Editor com edição de células (gera `replace`/`set obs`/`generate`) e Variables Manager

## Fase 2: linguagem de programação completa ✅

- [x] `program define`/`end`, `syntax`, `args`, `gettoken`, `marksample`, `markout`
- [x] `return`, `ereturn`, `sreturn`; `tempvar`, `tempname`, `tempfile`; `preserve`/`restore`
- [x] Funções estendidas de macro (`: variable label`, `: type`, `: format`, `: label`, `: char`, `: dir`, `: list`, `: subinstr`, `: permname`, `: r(scalars)`…)
- [x] `matrix` (definição, operadores, funções, submatrizes, `matrix list`, nomes de linhas e colunas)
- [x] Busca de `.ado` no adopath (permite rodar pacotes do SSC); `sysdir`, `adopath`, `which`, `findfile`, `discard`
- [x] `log using`/`log close` (texto e SMCL), `cmdlog`; Viewer com renderizador de SMCL, `help`, `view`, `search`
- [x] `assert`, `set trace`, `creturn list`, `timer`
- [x] Páginas de help para todos os comandos, escritas do zero

## Fase 3: estatística descritiva e manipulação ✅

**3a ✅**
- [x] `summarize` (`detail`, `meanonly`, pesos), `tabstat`, `ci`, `ttest`, `prtest`, `correlate`, `pwcorr`, `centile`, `pctile`, `_pctile`, `xtile`
- [x] `tabulate` (uma e duas vias, `row`/`col`/`cell`/`expected`, `chi2`, `lrchi2`, `V`, `gamma`, `taub`, `exact` por enumeração), `tab1`, `tab2`, `table`

**3b ✅**
- [x] `egen`: funções de grupo (`count`, `mean`, `sd`, `total`, `min`, `max`, `median`, `mode`, `pctile`, `iqr`, `skew`, `kurt`, `mad`, `mdev`, `std`, `rank`), `group`, `tag`, `seq`, `fill`, `cut`, `concat`, `ends`, `diff` e funções de linha (`row*`, `any*`)
- [x] `collapse` (todas as estatísticas, pesos, `cw`), `contract`, `expand`, `fillin`
- [x] `merge` (1:1, m:1, 1:m, m:m, `_n`, `update`/`replace`, `keep()`, `assert()`, `keepusing()`), `append`, `joinby`, `cross`
- [x] `reshape long`/`wide` (com `@`, `string` e repetição da última especificação)

**3c ✅**
- [x] `duplicates` (report/examples/list/tag/drop), `isid`, `levelsof`
- [x] `sample` (percentual ou `count`, `if`/`in`, `by()` e o prefixo by)
- [x] `recode`, `encode`/`decode`, `destring`/`tostring`, `split`, `mvencode`/`mvdecode`
- O `distinct` não é comando oficial: é um pacote do SSC e roda pelo adopath (fase 2).

**3d ✅**
- [x] Gerador Mersenne Twister de 64 bits (mt64), `set seed` (número ou estado), `c(seed)`, `set rng`
- [x] `runiform()`, `runiformint()`, `rnormal()`, `rbinomial()`, `rpoisson()`, `rchi2()`, `rt()`, `rbeta()`, `rgamma()`, `rexponential()`, `rlogistic()`, `rweibull()`, `rnbinomial()`, `rhypergeometric()`. A conversão da semente e os algoritmos de cada distribuição não são documentados: os resultados são estatisticamente equivalentes, mas não idênticos aos do Stata (casos em `compat/do/0307_aleatorios.do`).

**Conferência com o Stata**: os 28 casos de `compat/do/` têm referência gerada no Stata; 25 batem linha a linha. As diferenças conhecidas estão em `compat/known_differences.txt`: o progresso do algoritmo de rede do `tabulate, exact` (tabelas maiores que 2×2) e, nos números aleatórios, `rnormal()`, `runiformint()`, `rpoisson()` e `rt()` (`runiform()`, `rbinomial()`, `rexponential()` e `rchi2(2)` já reproduzem a sequência exata do Stata).

## Fase 4: Mata ✅

**4a–4c ✅**
- [x] Lexer e analisador com a precedência do Mata; tipos real, string, complex, pointer e struct; escalares, vetores e matrizes
- [x] Operadores (aritméticos, com dois-pontos, transposta, Kronecker, junções `,` e `\`, sequências `..` e `::`, relacionais, lógicos, `?:`), subscritos `[i,j]` e `[|...|]`, missing propagados como no Stata
- [x] Controle de fluxo (`if`, `for`, `while`, `do`, `break`, `continue`, `return`), funções do usuário com tipos, argumentos opcionais e passagem por referência, `struct`, ponteiros
- [x] Blocos `mata`/`mata:` ... `end` com o eco do Stata, `mata: instrução`, `mata clear/describe/drop`; erros no formato do Mata (`<istmt>:  3499  x not found`)
- [x] Biblioteca: ~150 funções (matemáticas, matriciais, estatísticas, missing, strings, `printf`/`sprintf`)
- [x] Integração com os dados: `st_data`, `st_sdata`, `st_view` (cópia), `st_store`, `st_addvar`, `st_local`, `st_global`, `st_numscalar`, `st_matrix`, `stata()`

**4d ✅**
- [x] Exibição, mensagens e erros conferidos com o Stata (casos `compat/do/0401`–`0405`): números em `%12.0g`, colunas de largura única, cabeçalho do bloco, erros de compilação e de execução, linhas puladas no `mata:`
- [x] `st_view` que grava nos dados ao atribuir a elementos; arrays associativos (`asarray`); `optimize()` com avaliadores d0/d1/d2 e técnicas nr/bfgs
- [x] Conferir `optimize()`, `st_view` e `asarray` (casos `0406` e `0407`; no `optimize()` d0, só o ruído das derivadas numéricas difere)
- `moptimize()` passou para a fase 5, junto com o `ml`; classes do Mata, para a fase 8

## Fase 5: estimação ✅

- [x] Variáveis fatoriais (`i.`, `c.`, `#`, `##`) e operadores de séries temporais (`L.`, `F.`, `D.`, `S.`); `tsset`, `xtset`
- [x] `regress`, `predict`, `test`, `testparm`, `lincom`, `nlcom`, `margins`, `estimates store/table/restore`
- [x] `logit`, `logistic`, `probit`, `ologit`, `oprobit`, `mlogit`, `poisson`, `nbreg`, `glm`, `tobit`, `ivregress`, `xtreg`, `areg`
- [x] Erros-padrão robustos, por cluster e bootstrap (`vce(bootstrap)` e prefixo `bootstrap`); motor `ml` (máxima verossimilhança)
- [x] `xtlogit` e `xtpoisson` (fe e re), `qreg`, `lrtest`, `hausman`, `xtsum`, `xtdescribe`
- [x] `moptimize()` do Mata (avaliadores lf, d0–d2, lf0–lf2 e gf0–gf2; variância oim, opg e robusta; o caso `0408` conferido com o log do Stata 14)
- Conferência com os logs do Stata: casos `0501`–`0513` conferidos

## Fase 6: amostras complexas ✅

- [x] `svyset` (estratos, UPAs, pesos, FPC), `svydescribe`
- [x] Prefixo `svy:` com `mean`, `proportion`, `ratio`, `total`, `tabulate`, `regress`, `logit`, `logistic`, `poisson`; `subpop()` e `over()`
- [x] Linearização de Taylor; correção de Rao–Scott no `svy: tabulate` de duas vias
- [x] Vários estágios, BRR, jackknife, bootstrap e SDR; `estat effects`; `svy:` também com `ologit`, `oprobit`, `mlogit`, `nbreg`, `glm` e `tobit`
- Conferência com os logs do Stata: casos `0601`, `0602` e `0603` conferidos

## Fase 7: gráficos ✅

- [x] Motor de gráficos com esquemas próprios (`s2color`, `s1mono`… são aceitos e mapeados para eles) e janela Graph
- [x] `twoway` (`scatter`, `line`, `connected`, `lfit`, `qfit`, `lfitci`, `qfitci`, `area`, `bar`, `spike`, `dropline`, `rcap`, `rarea`, `rbar`, `rline`, `function`, `histogram`, `kdensity`, `scatteri`), `tsline`, `graph bar`/`hbar`, `graph box`/`hbox`, `graph pie`, `histogram`, `kdensity`, `graph matrix`
- [x] Opções de título, eixos, legendas e marcadores; `by()`
- [x] `graph combine`, `graph export` (PNG, PDF, SVG, EPS, PS, TIFF, JPEG), `graph save`/`use` (formato próprio), `graph dir`/`drop`/`rename`/`copy`/`display`/`describe`
- [x] `lowess`, `graph dot`, `marginsplot`, gráficos de diagnóstico (`rvfplot`, `rvpplot`, `qnorm`, `pnorm`)
- [x] Graph Editor simples (títulos, legenda, esquema, tamanho, grade, escalas logarítmicas), com desfazer
- Conferência com os logs do Stata: caso `0701` (só as mensagens de texto; o desenho é próprio)

## Fase 8: restante dos comandos do núcleo e ferramentas da interface ✅

- [x] Do-file Editor com abas, realce de sintaxe, localizar/substituir e execução de seleção (`doedit`); menus Data, Graphics e Statistics; impressão
- [x] Testes não paramétricos e de normalidade (`ranksum`, `signrank`, `kwallis`, `spearman`, `swilk`, `sktest`, `sdtest`) e comandos imediatos (`cii`, `ttesti`, `prtesti`, `tabi`)
- [x] `oneway`, `anova`, `tabulate, summarize()`, `estat` (`ic`, `vce`, `summarize`, `hettest`, `ovtest`, `dwatson`, `classification`, `gof`, `bootstrap`)
- [x] `codebook`, `misstable`, `putexcel`
- [x] Classes do Mata (`class`, `extends`, métodos virtuais, `super`, `this`, membros estáticos, construtores; o caso `0409` conferido com o log do Stata 14)
- [x] Análise de sobrevivência: `stset` (com `id()`, `time0()`, `origin()`, `enter()`, `exit()`, `scale()`), `st`, `streset`, `stdescribe`, `stsum`, `sts list`/`generate`/`test`/`graph` (Kaplan-Meier, Nelson-Aalen, log-rank, Wilcoxon, Tarone-Ware, Peto-Peto), `stcox` (empates de Breslow e Efron, estratos, robusto), `estat phtest`, `streg` (exponencial, Weibull, Gompertz, lognormal, loglogística) e as opções de `predict`; os casos `0901`–`0902` conferidos com o log do Stata 14
- [x] Modelos multinível: `mixed` (ML e REML, níveis aninhados, inclinações aleatórias, covariâncias identity/independent/exchangeable/unstructured; `estat icc`, `group`, `recovariance`; `predict`) e `melogit`, `meprobit`, `mepoisson` (quadratura de Gauss-Hermite adaptativa); os casos `1001`–`1002` conferidos com o log do Stata 14
- [x] Séries temporais: `arima` (ML exata com filtro de Kalman, variância OPG), `var`, `varsoc`, `vargranger`, `dfuller` (valores críticos de Fuller, p-valores de MacKinnon), `corrgram`, `newey`; o caso `1101` conferido com o log do Stata 14
- [x] Imputação múltipla: `mi set` (mlong, flong), `register`, `describe`, `impute` (`regress`, `pmm`, `logit`, `ologit`, `mlogit`, `poisson`, `chained`), `estimate` (regras de Rubin, gl de Barnard-Rubin), `passive`, `xeq`, `extract`, `misstable`; caso `1201` (os valores imputados diferem dos do Stata: diferença conhecida)
- [x] `sem` (modelos de caminhos, AFC e variáveis latentes por ML, solução padronizada, `estat gof`, `predict`), `power` (`onemean`, `twomeans`, `pairedmeans`, `oneproportion`, `twoproportions`, `onecorrelation`, `twocorrelations`) e `irf` (`create`, `table`, `graph`, `describe`, `rename`, `drop` depois do `var`); os casos `1301`–`1303` conferidos com o log do Stata 14
- [x] Comandos completados: `anova` (somas de quadrados sequenciais, termos aninhados, termos de erro, medidas repetidas), `xtgee` e o estimador `pa` de `xtreg`/`xtlogit`/`xtpoisson`, `xtreg, be` e `mle`, `tabulate, summarize()` de duas entradas, `misstable tree`/`nested`, `ci`/`cii variances`, `prtest`/`prtesti` de duas amostras, `reshape i/j/xij/error`, a sintaxe antiga do `merge`, `sort ... in`, `list, sepby()`, `display _request()`, `export excel` para `.xls`, `set rng kiss32`; `replace` sequencial com operadores de séries temporais (`replace y = 2*L.y`); o caso `0805` conferido com o log do Stata 14
- [x] Diálogos dos menus (38 comandos de Statistics e Graphics), com prévia do comando e OK, Submit e Copy
- [x] Páginas de ajuda para todos os comandos
- [x] Pacote para macOS (`tools/build_macos.sh`: `OpenDTA.app` e `.dmg`; "Abrir com" para `.do` e `.dta`)
- Conferência com os logs do Stata: casos `0801`–`0804` conferidos

## Fase 9: idioma da interface ✅

- [x] Janela de configurações com barra lateral e busca: tema (claro, escuro ou do sistema), ícone do app, fonte com prévia, idioma, explicações de erro, expoentes sobrescritos, numerics e atualizações, aplicados na hora
- [x] Seletor de idioma em Settings: inglês (padrão) ou português, valendo para menus, janelas, diálogos, explicações de erro e mensagens do OpenDTA
- [x] Com o português ligado, as mensagens no formato do Stata podem continuar em inglês (para quem compara com logs e manuais) ou ser traduzidas, à escolha do usuário (`set language`, `set messages`)

## Fase 10: epidemiologia ✅

- [x] Tabelas para epidemiologistas: `cs`/`csi` (diferença e razão de riscos, frações atribuíveis ou prevenidas), `cc`/`cci` (razão de chances com limites exatos, de Cornfield, de Woolf ou baseados no teste; teste exato de Fisher), `ir`/`iri` (diferença e razão de taxas, limites exatos, mid-p), `mcc`/`mcci` (teste de McNemar e comparações pareadas), com estratificação `by()`: estimativas brutas e de Mantel-Haenszel e testes de homogeneidade
- [x] `tabodds` (chances por nível de exposição, testes de homogeneidade e de tendência, razões de chances ajustadas por Mantel-Haenszel, gráfico) e `mhodds` (razão de chances de Mantel-Haenszel, teste de escore para tendência)
- [x] `symmetry` (Bowker, Stuart-Maxwell, Bickenboller, significância exata), `dstdize` (padronização direta) e `istdize` (padronização indireta, SMR com limites exatos)
- [x] Concordância entre avaliadores: `kap` (kappa de Cohen, kappa ponderado; kappa de Fleiss para vários avaliadores) e `kappa` (formato de frequências)
- [x] Análise ROC: `roctab` (área com erros de DeLong ou de Hanley-McNeil, relatório detalhado, curva), `roccomp` (igualdade de áreas, correlacionadas ou independentes), `rocfit` (modelo binormal), `lroc` e `lsens` depois de `logit`, `logistic` e `probit`
- Conferido com o log do Stata 14: casos `1401` e `1402` (as diferenças que restam, e o motivo, estão em `compat/known_differences.txt`)

## Fase 11: manipulação de dados ✅

- [x] Variáveis e observações: `clonevar`, `insobs`, `range`, `separate`, `ipolate`, `expandcl`, `stack`, `xpose`, `drawnorm`, `corr2data`
- [x] Descrever e comparar dados: `ds`, `lookfor`, `inspect`, `labelbook`, `compare`, `cf`, `datasignature`, `snapshot`
- [x] Arquivos e sistema: `copy`, `mkdir`, `rmdir`, `dir`/`ls`, `shell` (e `!`), `filefilter`, `zipfile`, `unzipfile`, `checksum`, `outfile`, `unicode`
- [x] `statsby`, `putmata`; `sysuse` (dados de exemplo próprios do OpenDTA) e `webuse` (baixa sob demanda)
- [x] `icd9` e `icd10` com as listas de códigos de domínio público ICD-9-CM e ICD-10-CM do CMS americano (check, clean, generate, lookup, search); `icd9p` pelo formato
- [x] `odbc` pelo pacote opcional `pyodbc`; calendários de dias úteis (`bcal`, o formato `%tb`, `bofd()` e `dofb()`)
- Conferido com o log do Stata 14: caso `1501` (bate)

## Fase 12: epidemiologia, conclusão ✅

- [x] `cs`, `cc` e `ir` com `by()`: estimativas combinadas diretamente (`pool`) com o seu teste de homogeneidade, estimativas padronizadas interna e externamente (`istandard`, `estandard`) ou com pesos de uma variável (`standard()`), diferenças de riscos e de taxas padronizadas (`rd`, `ird`), registros de frequências binomiais (`binomial()`) e os testes de Breslow-Day e de Tarone do `cc` (`bd`, `tarone`)
- [x] `mhodds` com `by()`: a razão de chances dentro de cada grupo, a estimativa controlada pelos grupos e um teste de homogeneidade
- [x] `roctab` com o erro padrão de Bamber (`bamber`), limites binomiais exatos (`binomial`) e a curva de Lorenz com os índices de Gini e de Pietra (`lorenz`); `roccomp` com áreas binormais (`binormal`)
- [x] `rocreg`: estimação ROC não paramétrica com controles ajustados por covariáveis (estratificados ou por regressão linear, valores percentis empíricos ou normais) e os seus resumos (AUC, ROC(t), ROC inversa, AUC parcial), e o modelo paramétrico GLM probit com covariáveis da ROC; erros padrão por bootstrap com intervalos normal, percentil e com correção de viés
- Conferido com o log do Stata 14: caso `1601` (as diferenças que restam, e o motivo, estão em `compat/known_differences.txt`)

## Fase 13: manipulação de dados, opções ✅

- [x] `file` com leitura e gravação binária (`%1b`, `%2b`, `%4b`, suas formas com e sem sinal, `%4z`, `%8z`, `%#s`), `file seek`, `file set byteorder`, `file query`, `read write` e a função `byteorder()`
- [x] `infile` com `byvariable()`; `putexcel` para `.xls`
- [x] `import sas` (com `bcat()`), `import spss` e `import sasxport`, e um `export sasxport` básico, pelo pacote opcional `pyreadstat`
- [x] `describe` com `numbers`, `varlist`, `replace` e `using`; `list` com `header()`, `nodotz`, `mean`, `sum`, `N`, `labvar()` e `nocompress`
- Conferido com o log do Stata 14: caso `1701` (bate)

## Fase 14: programação ✅

- [x] `unab`, `tsunab`, `fvunab`, `unabcmd`, `fvexpand`, `fvrevar`, `tsrevar` e `_rmcoll`, com operadores de variáveis fatoriais e de séries temporais (inclusive as formas específicas como `i(2,3)bn.rep78`)
- [x] `mark`, `markin` e `markout` (com `sysmissok`); `marksample` e `syntax varlist(fv ts)` com variáveis fatoriais e operadores de séries temporais
- [x] `postfile`, `post`, `postclose` e `postutil`
- [x] `matlist` (especificações de colunas e linhas, bordas, formatos, títulos) e `tabdisp` (de uma a três variáveis, `by()`, totais, `concise`, `dotz`)
- [x] `program, sortpreserve`; `program nome, plugin` (explica que os plugins do Stata não podem ser carregados)
- [x] `pause`, `sleep`, `window` (no modo lote as caixas de diálogo agem como canceladas) e `viewsource` (mostra o código-fonte do próprio OpenDTA)
- [x] `signestimationsample`, `checkestimationsample`, `makecns` com matriz de restrições e `matcproc`
- Conferido com o log do Stata 14: caso `1801` (as diferenças que restam, e o motivo, estão em `compat/known_differences.txt`)

## Fase 15: análise de sobrevivência ✅

- [x] `strate`, `stptime`, `stci` (percentis, médias restrita e estendida), `stir`, `stmh`, `stmc` e `ltable`
- [x] `stsplit`, `stjoin`, `stfill`, `stgen`, `stvary`, `stbase` e `snapspan`
- [x] Dados de contagem no tempo: `ctset`, `ct`, `cttost`, `sttoct`; amostragem caso-controle com `sttocc`
- [x] `stcrreg` (riscos competitivos de Fine-Gray) e `stcurve` depois de `stcox`, `streg` e `stcrreg`
- [x] `streg, distribution(ggamma)` e `frailty(gamma|invgaussian)`, com `shared()`; os empates `exactm` e `exactp` do `stcox`
- Conferido com o log do Stata: caso `1901`

## Fase 16: modelos multinível ✅

- [x] `meglm` (famílias gaussian, bernoulli, binomial, gamma, nbinomial, ordinal e poisson com suas ligações), `mecloglog`, `menbreg` (dispersão mean e constant), `meologit`, `meoprobit`, `meqrlogit` e `meqrpoisson`; `predict` e `estat icc`/`recovariance`/`group` depois deles
- [x] `mestreg` (exponencial, Weibull, lognormal, loglogística e gama com um efeito aleatório por grupo)
- [x] Efeitos aleatórios cruzados no `mixed` (`|| _all: R.fator`)
- Conferido com o log do Stata 14: caso `1902` (as diferenças que restam, e o motivo, estão em `compat/known_differences.txt`)

## Fase 17: estatística básica ✅

- [x] Prefixos de reamostragem `jackknife` (observações ou conglomerados, `mse`, `dof()`), `permute` e `simulate`
- [x] `ml` com os avaliadores `lf`, `d0`, `d1` e `d2` (`ml model`, `init`, `search`, `maximize`, `display`, `clear`, `score`; variâncias `oim`, `opg`, `robust` e `cluster()`; derivadas numéricas), `mleval`, `mlsum`, `mlvecsum`, `mlmatsum` e `mlexp`
- [x] Construção de modelos: `mkspline` (linear, `pctile`, `cubic`, `marginal`), `xi`, `nestreg`, `stepwise` e `fp`/`mfp`
- [x] Depois da estimação: `testnl`, `predictnl`, `linktest`, `contrast`, `pwcompare`, `pwmean` e `suest`; `margins` depois de `tobit`, `ologit` e `oprobit`
- [x] Transformações: `boxcox` (modelo do lado esquerdo), `ladder`, `gladder` e `lnskew0`
- [x] Testes e correlações: `bitest`/`bitesti`, `ksmirnov`, `median`, `nptrend`, `runtest`, `tetrachoric`, `ktau` e `pcorr`
- [x] Concordância e tamanhos de efeito: `icc`, `loneway`, `esize`/`esizei` e `ameans`
- [x] Exibições e gráficos: `cumul`, `stem`, `lv`, `smooth`, `quantile`, `symplot`, `serrbar`, `dotplot`, `sunflower`, `lpoly`, `cusum`
- Conferido com o log do Stata 14: o caso `1903` confere, exceto pelas diferenças de `compat/known_differences.txt` (passos iniciais de `ml`/`ologit`, a busca do `lnskew0`, o pseudosigma de profundidade 1 do `lv`, os sorteios de `permute`/`simulate` e a tabela de caixas do `sunflower`)

## Fase 18: séries temporais ✅

- [x] Ferramentas de dados: `tsappend`, `tsfill`, `tsreport` e o prefixo `rolling`
- [x] Filtros e suavizadores: `tsfilter` (`hp`, `bk`, `cf`, `bw`) e `tssmooth` (`ma`, `exponential`, `dexponential`, `hwinters`, `shwinters`, `nl`)
- [x] Análise espectral e testes de ruído branco: `pergram`, `cumsp`, `xcorr`, `wntestb`, `wntestq` e `psdensity` depois de `arima` e `arfima`
- [x] Raízes unitárias e regressão com erros AR(1): `dfgls`, `pperron` e `prais` (Prais-Winsten, Cochrane-Orcutt, `rhotype()`, `ssesearch`, `twostep`)
- [x] Pós-estimação de VAR: `varlmar`, `varnorm`, `varstable`, `varwle`, `varbasic` e `fcast` (depois de `var`, `svar` e `vec`)
- [x] Cointegração e VAR estrutural: `vecrank`, `vec` e `svar` (matrizes de curto prazo `aeq()`/`beq()`); `irf` depois de `svar` e `vec`, com erros-padrão bootstrap (`bs`, `bsp`), e `irf ctable`, `cgraph`, `ograph` e `add`
- [x] Variância condicional e memória longa: `arch` (ARCH, GARCH e os demais termos de variância, ARCH-M, erros ARMA, distribuições t e GED, `het()`), `arfima` (ML exata) e `mgarch` (`dvech`, `ccc` e `dcc`)
- [x] `arima` com `sarima()`, `mar()`, `mma()`, `condition` e `diffuse`
- [x] Modelos de espaço de estados pelo filtro de Kalman com estados iniciais difusos: `ucm`, `sspace` e `dfactor`
- Conferido com o log do Stata 14: o caso `1904` confere, exceto pelas diferenças em `compat/known_differences.txt` (os valores críticos do `dfgls` por defasagem, os logs de iteração de `prais, ssesearch` e `svar`, os erros padrão do `fcast` a partir do quarto passo, as tabelas bootstrap do `irf`, e as estimativas do `ucm` com `cycle()` e do `mgarch dcc`, em que o Stata chega a outro ponto)

## Fase 19: dados em painel ✅

- [x] Modelos de efeitos aleatórios por quadratura de Gauss-Hermite (adaptativa `mvaghermite` e `ghermite`, `intpoints()`): `xtprobit`, `xtcloglog`, `xtologit`, `xtoprobit`, `xttobit`, `xtintreg` e `xtnbreg` (efeitos aleatórios, efeitos fixos condicionais e `pa`), com o teste LR do efeito aleatório e `vce(robust)`/`vce(cluster)`; `xtlogit, re` passou ao mesmo motor; `quadchk`
- [x] Estimadores lineares de painel: `xtgls` (`panels()`, `corr()`, `igls`), `xtpcse`, `xtregar` (`fe`, `re`, `rhotype()`, `rhof()`, `twostep`), `xtrc`, `xthtaylor` (`endog()`, `constant()`, `varying()`, `amacurdy`) e `xtivreg` (efeitos aleatórios G2SLS e EC2SLS, `be`, `fe`, `fd`)
- [x] `xtfrontier`: ineficiência invariante no tempo (`ti`) e com decaimento variável (`tvd`), fronteiras de produção e de custo (`cost`)
- [x] `xtunitroot`: `ht`, `breitung`, `hadri` e `fisher`
- [x] Painel dinâmico por GMM: `xtabond`, `xtdpdsys` e `xtdpd` (um e dois passos, erros robustos com a correção de Windmeijer, `pre()`, `endogenous()`, `inst()`, `maxldep()`), com `estat abond` e `estat sargan`
- [x] Descrição: `xtline` (com `overlay`), `xttab` e `xtdata` (`fe`, `be`)
- Conferido com o log do Stata 14: o caso `1905` bate, exceto pelas diferenças de `compat/known_differences.txt` (os caminhos de iteração dos maximizadores numéricos e do `igls`, o `xtgls` com painéis correlacionados e o `igls` com `psar1`, os componentes de variância do `xtregar, re`, o teste F de `u_i` do `xtivreg, fe`, o R² entre do `xtivreg, fd`, a verossimilhança plana do `xtfrontier, tvd` e a estatística de Breitung); `xtunitroot llc` e `ips`, que o Stata 14 executa, ainda não foram implementados

## Fase 20: estatística multivariada ✅

- [x] Componentes principais e análise fatorial: `pca`, `factor` (`pf`, `pcf`, `ipf`, `ml`), `rotate` (`varimax`, `quartimax`, `equamax`, `parsimax`, `promax`, `oblimin`, `quartimin`), `alpha`, `screeplot`, `loadingplot` e `scoreplot`, com `estat` (`kmo`, `smc`, `anti`, `loadings`, `correlation`, `residuals`, `summarize`, `structure`, `common`) e `predict`
- [x] Testes e modelos multivariados: `hotelling`, `mvreg`, `manova` (Wilks, Pillai, Lawley-Hotelling e Roy), `canon` e `mvtest` (`means`, `covariances`, `correlations`, `normality`)
- [x] Análise de agrupamentos: `cluster` (`kmeans`, `kmedians`, as sete ligações hierárquicas, `generate`, `dendrogram`, `stop` com `calinski` e `duda`, `list`, `dir`, `drop`, `rename`, `notes`) e `matrix dissimilarity`
- [x] Análise discriminante: `discrim` (`lda`, `qda`, `knn`, `logistic`) e `candisc`, com `estat` (`classtable`, `errorrate`, `list`, `grdistances`, `covariance`) e `predict`
- [x] Análise de correspondência e escalonamento: `ca`, `mca`, `mds` e `mdsmat` (clássico e moderno), `procrustes` ortogonal e `biplot`, com `estat` e `predict` onde se aplicam
- Conferido com o log do Stata 14: o caso `1906` confere, exceto pelas diferenças em `compat/known_differences.txt` (os caminhos de iteração de `factor, ml`, `discrim logistic` e `mds, method(modern)`, e os números do `factor, ml` que decorrem de onde o `ml` do Stata para)

## Fase 21: modelos, parte 1 (binários e contagem, censurados e seleção, variáveis instrumentais) ✅

- [x] Resposta binária e fracionária: `cloglog`, `scobit`, `hetprobit` (`het()`), `fracreg` (`logit`, `probit`, `cloglog`), `binreg` (`or`, `rr`, `hr`, `rd`) e `glogit`
- [x] Dados de contagem: `zip` e `zinb` (`inflate()`, `probit`, `vuong`, `irr`), `tpoisson`, `tnbreg` e `gnbreg` (`lnalpha()`)
- [x] Modelos censurados, truncados e de seleção: `intreg`, `truncreg` (`ll()`, `ul()`), `heckman` (máxima verossimilhança e `twostep`), `heckprobit`, `heckoprobit` e `biprobit` (lista de variáveis compartilhada e forma `(y1 = x) (y2 = z)`), com a função de distribuição normal bivariada em `core/bvnorm.py` (identidade de Plackett, derivadas exatas)
- [x] Variáveis instrumentais: `ivregress liml` (classe k) e `gmm` (dois passos, `wmatrix()`), `ivprobit` e `ivtobit` (máxima verossimilhança, teste de Wald de exogeneidade), `ivpoisson gmm` (momentos aditivos e `multiplicative`, `onestep`) e `cfunction`
- [x] Um motor de máxima verossimilhança de várias equações (`estimation/mleq.py`) com as verossimilhanças separadas dos comandos (`estimation/likelihoods.py`), reaproveitado pelos modelos de escolha da próxima parte
- Conferido com o log do Stata 14: o caso `1907` confere, exceto pelas diferenças em `compat/known_differences.txt` (os caminhos de iteração e o ponto de parada de cada otimizador; blocos cujos dados levam um parâmetro à fronteira, de modo que as estimativas do Stata dependem do caminho dele: `scobit`, `zinb`, `tnbreg`, `gnbreg`; `binreg, hr`, em que o IRLS do Stata não converge com os dados do caso; `glogit`, rodado com contagens agrupadas diferentes das do Stata; a variância robusta de `ivregress liml` e de `ivpoisson cfunction`). Achados e corrigidos no caminho: `binreg` é IRLS com a variância da informação esperada, `ivpoisson cfunction` usa o resíduo multiplicativo, `ivregress gmm` com matriz de pesos robusta mostra a variância sanduíche, e os modelos só com constante de `tpoisson` e `gnbreg` seguem os pontos de referência do Stata
- Ainda não conferidos com o Stata: `glogit` (dados do caso), `fracreg cloglog`, `heckoprobit` e as opções que o caso `1907` não exercita

## Fase 22: modelos, parte 2 (escolha, exatos, sistemas e efeitos de tratamento) ✅

- [x] Sistemas e restrições: `constraint`, `cnsreg`, `sureg` (com `isure`), `reg3` (`2sls`, `3sls`, `ols`, `sure`), `eivreg`, `vwls` e `rreg` (Huber e depois biquadrado), com a álgebra em `core/syseq.py`
- [x] Modelos de escolha: `clogit` (qualquer número de alternativas escolhidas por grupo), `rologit` (`exactp`, `breslow`, `efron` e `none` para empates), `asclogit`, `slogit`, `mprobit`, `asmprobit` e `asroprobit` (simulador GHK com sorteios de Hammersley), com as verossimilhanças em `core/choice.py`
- [x] Métodos exatos: `exlogistic` e `expoisson` (máxima verossimilhança condicional, estimativas medianas não viesadas, intervalos de confiança e valores de p exatos, a partir da distribuição exata das estatísticas suficientes em `core/exact.py`)
- [x] Modelos não lineares: `nl`, `nlsur` (NLS, FGNLS e IFGNLS), `gmm` (um e dois passos, matrizes de pesos robusta e por conglomerado) com expressões substituíveis, e `frontier` (`hnormal`, `exponential`, `tnormal`)
- [x] Efeitos de tratamento: `teffects ra`, `ipw`, `ipwra`, `aipw`, `nnmatch` e `psmatch` (variância de Abadie-Imbens), `eteffects` (função de controle), `stteffects ra`, `ipw` e `ipwra`, `etregress` (máxima verossimilhança e `twostep`) e `etpoisson` (Gauss-Hermite), com os estimadores em `core/treatfx.py`
- Conferido com o log do Stata 14: caso `1908` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`)
- Ainda não conferidos com o Stata: o layout das tabelas de todos os comandos desta parte (marcados com `VERIFY` no código), a variância de `eivreg`, os pesos de `stteffects` e as opções que o caso não exercita

## Fase 23: outras suítes (sem, gsem, irt, estimação bayesiana, power, mi impute e svy) ✅

- [x] `sem` com `method(mlmv)` (verossimilhança normal por padrão de ausência, valores iniciais por EM em `core/mvnmiss.py`) e `method(adf)`, `group()` e `ginvariant()`, rótulos de caminho (`@nome`) e os subcomandos de `estat` `eqgof`, `eqtest`, `framework`, `ggof`, `ginvariant`, `mindices`, `residuals`, `scoretests`, `stable`, `stdize:`, `summarize` e `teffects`
- [x] `gsem` com as famílias `gaussian`, `bernoulli`, `binomial`, `poisson`, `nbinomial`, `gamma` e `ordinal`, variáveis latentes por observação e por conglomerado (`M[id]`), quadratura de Gauss-Hermite adaptativa e `predict`
- [x] `irt` (`1pl`, `2pl`, `3pl`, `grm`, `nrm`, `pcm`, `gpcm`, `rsm` e `hybrid`) sobre o `gsem`, com `estat report` e `irtgraph` (`icc`, `iif`, `tcc`, `tif`)
- [x] `bayesmh` (Metropolis-Hastings de passeio aleatório adaptativo em `core/mcmc.py`, oito verossimilhanças e dez prioris), o prefixo `bayes` para `regress`, `logit`, `probit` e `poisson`, `bayesstats` (`summary`, `ess`, `ic`), `bayestest` (`interval`, `model`) e `bayesgraph`
- [x] `power` com `onevariance`, `twovariances`, `pairedproportions` e `oneway`, os testes `lrchi2` e `fisher` do `twoproportions` e a opção `graph`
- [x] `mi impute mvn` (aumento de dados), `monotone`, `truncreg`, `intreg` e `nbreg`
- [x] `svy:` com `cloglog`, `intreg`, `truncreg`, `heckman`, `heckprobit`, `zip`, `zinb`, `gnbreg`, `hetprobit`, `scobit`, `biprobit`, `fracreg`, `slogit`, `mprobit`, `clogit` e `ivregress`
- Conferido com o log do Stata 14: caso `1909` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Achados e corrigidos no caminho: a variância do `sem, method(adf)` é a Hessiana numérica da discrepância, não a aproximação de Gauss-Newton; o `ivregress` ignorava os pesos; os intervalos de confiança de `sigma`, `rho`, `alpha` e `lambda` no `svy:` usam os graus de liberdade do desenho; o `irt 3pl` tem um pseudoacerto comum, a menos que se dê `sepguessing`. Os sorteios do `bayesmh` e do `mi impute` vêm do gerador do próprio OpenDTA e não reproduzem os do Stata

## Fase 24: programação, parte 2 ✅

- [x] `makecns` com lista de números de restrições (restrições que não podem ser lidas ficam de fora com uma nota), as opções `displaycns` e `nocnsnotes`, e `matrix dispCns`
- [x] `constraint #` sem a palavra `define`
- [x] `matlist` com nomes de equações: `showcoleq()` (`first`, `each`, `combined`, `lcombined`, `rcombined`), `roweqonly`, `coleqonly`, `keepcoleq`, `colorcoleq()` e `lines(eq)`; `matrix rownames` e `colnames` definem a equação dos nomes escritos `eq:nome`
- [x] `window` na interface gráfica: caixas de diálogo de arquivo `fopen` e `fsave`, caixas de mensagem `stopbox`, `push` para a janela Review, o menu User montado com `window menu`, e `manage` (`minimize`, `restore`, `maintitle`, `forward`, `close`)
- Conferido com o log do Stata 14: caso `1910`. Achados e corrigidos no caminho: o `makecns` pula números sem restrição, mantém as restrições redundantes e não mostra nada com `r`; o `matrix dispCns` exige resultados gravados por um comando de estimação; o `matlist` mostra as equações das colunas como faixas, uma linha de rótulo para cada equação das linhas e, nos painéis seguintes, deixa de fora a metade superior vazia de uma matriz simétrica

## Fase 25: manipulação de dados, parte 2 ✅

- [x] `table` com variável de supercoluna (`table rowvar colvar supercolvar`), a opção `scol` e `by()` com até quatro variáveis
- [x] `list` com `string()` e o formato `display` (escolhido também quando a tabela não cabe na linha)
- [x] `import sasxport` com `describe` e `member()` (leitor próprio do OpenDTA de todos os membros de um arquivo XPORT, `io/xport.py`) e os rótulos de valores do `formats.xpf`; `export sasxport` com `rename` e `vallabfile()` (`xpf`, `sascode`, `both`, `none`)
- Conferido com o log do Stata 14: caso `1911`. Achados e corrigidos no caminho: o `table` mantém todas as linhas e todas as combinações das variáveis do `by()`, com as supercolunas separadas por 4 espaços; o `list, string()` termina com `..` os valores cortados; o `import sasxport, describe` tem o leiaute e os resultados guardados do Stata

## Fase 26: epidemiologia, parte 2 ✅

- [x] `rocreg` com `probit ml`: o modelo ROC binormal por máxima verossimilhança, com covariáveis da ROC (`roccov()`), covariáveis de controle (`ctrlcov()`, linear) e a AUC pelo método delta
- [x] `rocreg` com `cluster()`: erros-padrão robustos a clusters depois de `ml` e reamostragem de clusters inteiros no bootstrap
- Conferido com o log do Stata 14: caso `1912` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Achados e corrigidos no caminho: o `probit ml` ajusta, para cada classificador, o modelo de ajuste por covariáveis dos controles (médias e desvios-padrão de casos e controles) e tira dele os parâmetros da ROC e a AUC pelo método delta; vários classificadores entram num só modelo, com o teste de AUCs iguais

## Fase 27: estatística básica, parte 2 ✅

- [x] `ml` com os métodos `lf0`, `lf1`, `lf2`, `gf0`, `gf1` e `gf2`, `constraints()` (maximização no subespaço restrito, `e(Cns)`) e `svy` (pesos do desenho e variância linearizada)
- [x] `boxcox` com `model(rhsonly)`, `model(lambda)` e `model(theta)` e `notrans()`
- [x] `icc` com `testvalue()` e dados não balanceados no modelo de um fator; `loneway` com `mean`, `median` e `exact`
- [x] `esize` e `esizei` com `unequal` e `welch`; `pwmean` com `unequal` (graus de liberdade de Satterthwaite por comparação); `ameans` com `fweight` e `aweight`
- [x] `lv` com `generate` e `tail()`; `stem` com `width()` (e uma correção para dados decimais guardados como `float`)
- Conferido com o log do Stata 14: caso `1913` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Achados e corrigidos no caminho: o `ml` com restrições grava e(Cns) e os resultados de survey do Stata; o `boxcox` itera por Newton–Raphson a partir de 1 e transforma todas as variáveis da varlist; o `icc` deixa de fora os alvos com avaliações faltantes; o `loneway` guarda o r() do Stata; o `esize, unequal/welch` informa os graus de liberdade

## Fase 28: dados em painel, parte 2 ✅

- [x] `xtivreg` com `first` (regressões de primeiro estágio com o mesmo estimador) e `regress` (todos os regressores exógenos)
- [x] `xtdata` com `re` e `ratio()` (a transformação de MQG de efeitos aleatórios, com uma variável `constant`)
- [x] `xtrc` com `betas` (melhores preditores lineares dos coeficientes de cada painel, `e(beta_ps)` e `e(V_ps)`)
- [x] `xtunitroot fisher` com `drift`, `demean` e `pperron`; `xtunitroot hadri` com `kernel()` (variâncias de longo prazo de Bartlett, Parzen e espectral quadrática com um número dado de defasagens)
- [x] `xtabond`, `xtdpdsys` e `xtdpd` com `artests()`; `xtdpd` com `hascons`
- Conferido com o log do Stata 14: caso `1914` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Achados e corrigidos no caminho: as regressões de primeiro estágio do `xtivreg, first` seguem o estimador (o G2SLS tem cabeçalho próprio); o `xtdata, re` mantém a variável de painel e acrescenta a constante; o `xtunitroot fisher` e o `hadri` seguem o layout e o r() do Stata; o `xtabond` descarta instrumentos duplicados e a constante do `hascons` com uma nota

## Fase 29: séries temporais, parte 2 ✅

- [x] `prais` com `vce(robust)`, `vce(hc2)`, `vce(hc3)` e `vce(cluster)` (variância semirrobusta da regressão transformada)
- [x] `arch` com `constraints()` e `from()`; `arfima` com `vce(robust)`
- [x] `svar` com `aconstraints()` e `bconstraints()`; `sspace` e `dfactor` com `constraints()` nos coeficientes
- [x] `predict` depois de `ucm`, `sspace` e `dfactor` (previsões um passo à frente, resíduos e resíduos padronizados); a subopção `frequency()` do `cycle()` do `ucm`; `psdensity` depois de `ucm`
- Conferido com o log do Stata 14: caso `1915` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Achados e corrigidos no caminho: a log-verossimilhança do `prais` deixa de fora o termo do jacobiano; o `arfima` refina as estimativas numa segunda maximização; o `svar` grava todas as entradas de A e B em e(b), com variância zero para as fixas, e o e(Cns); o `ucm` confere a frequência do ciclo e o teste de Wald cobre a frequência e o amortecimento; o `sspace` e o `dfactor` padronizam os resíduos em conjunto

## Fase 30: modelos multinível, parte 2 ✅

- [x] `meglm` e os outros comandos `me` com níveis aninhados de efeitos aleatórios (`|| school: || class:`), por quadratura adaptativa em produto sobre os níveis
- [x] Pesos nos comandos `me` e no `mestreg`: `fweight`, `pweight` e `iweight` no nível da observação e as opções `fweight()` e `pweight()` de cada equação de efeitos aleatórios
- [x] `vce(robust)` e `vce(cluster clustvar)` (o padrão com pesos amostrais): variância sanduíche com os escores dos grupos do nível mais alto
- [x] `predict` depois do `mestreg` com `median`, `mean` e `hazard` em todas as distribuições
- Conferido com o log do Stata 14: caso `1916` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Achados e corrigidos no caminho: com níveis aninhados os pontos de quadratura de um nível inferior acompanham os efeitos do nível acima e as derivadas seguem os pontos, o que dá as estimativas e os erros-padrão do Stata; uma variância que vai a zero não infla mais a verossimilhança; o `meqrlogit` e o `meqrpoisson` aceitam níveis aninhados; os pesos de frequência entram na tabela de grupos; a mediana do `mestreg` usa só os efeitos fixos

## Fase 31: estatística multivariada, parte 2 ✅

- [x] `clustermat` (agrupamento hierárquico de uma matriz de dissimilaridades, com `shape()`, `add`, `clear` e `labelvar()`); as medidas binárias de similaridade do `cluster` e do `matrix dissimilarity` (`matching`, `Jaccard`, `Russell`, `Hamann`, `Dice`, `antiDice`, `Sneath`, `Rogers`, `Ochiai`, `Yule`, `Anderberg`, `Kulczynski`, `Pearson`, `Gower2`); `cluster kmeans` e `kmedians` com `keepcenters`
- [x] `manovatest` (testes de termos depois do `manova`, com termos de erro depois de `/` e `ytransform()`)
- [x] `camat`, `cabiplot`, `caprojection`, `mcaplot` e `mcaprojection`
- [x] `mdslong`, `mdsconfig` e `mdsshepard`; `procoverlay`; `procrustes` com `transform(unrestricted)` e `transform(oblique)`
- Conferido com o log do Stata 14: o caso `1917` bate, exceto o histórico de iterações de `mdslong, method(modern)` (o otimizador do Stata não é documentado; ver `compat/known_differences.txt`). Encontrado e corrigido no caminho: as variáveis `_ord` e `_hgt` de uma análise hierárquica são por posição no dendrograma (o id da k-ésima folha e a altura da junção com a seguinte), o grupo com a menor observação vem primeiro, as medidas binárias de similaridade guardam as alturas como similaridades e `cluster generate` recusa um número de grupos que os empates tornam ambíguo; `clustermat` informa as observações novas e o nome da análise e põe a variável de rótulos por último; `manovatest` com vários termos testa-os juntos na codificação por nível de base, para quando o termo de erro tem menos graus de liberdade que as variáveis dependentes e tem `showorder`; `list` abrevia um nome de modo que ele corresponda só àquela variável (`_clus~id`)

## Fase 32: modelos, parte 3 ✅

- [x] `tpoisson` e `tnbreg` com `ul()` e limites dados por variáveis; `tnbreg` e `nbreg` com `dispersion(constant)` (o `nbreg` aceitava a opção e ajustava o modelo de dispersão média)
- [x] `glogit` com `or`; `glm` e `binreg` com `mu()`
- [x] `offset()` no `intreg`, `truncreg`, `heckman`, `heckprobit` e `heckoprobit` (antes aceito e ignorado), `offset1()` e `offset2()` no `biprobit`; a linha do offset na tabela de coeficientes desses modelos e dos modelos de contagem; `heckman` com `mills()` (duas etapas e máxima verossimilhança)
- [x] `sureg` e `reg3` com `constraints()`
- [x] `ivregress gmm` com `wmatrix(hac kernel #)`, `center` e `igmm`
- [x] `frontier` com `uhet()`, `vhet()` e `cm()`
- Conferido com o log do Stata 14: caso `1918` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). O Stata 14 não tem `ul()` no `tpoisson` e no `tnbreg` (veio depois): o OpenDTA mantém a opção como extensão. Encontrado e corrigido no caminho: as verossimilhanças binomiais negativas somam ln Gama(y + r) - ln Gama(r) termo a termo quando a dispersão vai a zero (a diferença das duas perdia dígitos e punha a verossimilhança NB1 acima da Poisson); a probabilidade da janela de uma contagem com limite superior é somada termo a termo; `tnbreg` e `nbreg` com `dispersion(constant)` começam o modelo completo do ajuste só com constante e o `tnbreg` guarda o e() do Stata; `sureg` e `reg3` com restrições tiram a primeira covariância dos resíduos do ajuste restrito equação por equação e guardam o e() do Stata (`Sigma`, `Cns`, as estatísticas de cada equação), e o `2sls` restrito usa estatísticas z; `ivregress gmm` com matriz de pesos HAC: a largura de banda do núcleo espectral quadrático é # + 1, a nota do VCE HAC, e(J), e(hac_lag), e(S) e e(W), e o histórico do `igmm`; `frontier` com `uhet()` ou `vhet()` mostra as duas variâncias como equações, e com `cm()` os parâmetros `/lnsigma2` e `/ilgtgamma`

## Fase 33: poder e tamanho de amostra, parte 2 ✅

- [x] `power twoway` (F não central, efeitos de linha, coluna e interação, `cellweights()`, `showcellsizes`), `power repeated` (efeitos entre, intra e entre-intra, simetria composta ou `covmatrix()`, correção de Greenhouse-Geisser), `power cmh`, `power mcc` (com `m()` e `compare`), `power trend`, `power cox`, `power exponential` e `power logrank`; tamanho de amostra, poder e tamanho de efeito, listas de valores em tabelas
- Estatística em `core/power_suites.py`; comando em `commands/power3.py`.
- Conferido com o log do Stata 14: caso `1919` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Achados e corrigidos no caminho: o `return list` tem ordem própria em cada método, com `r(N_a)` (o tamanho antes de arredondar) e os itens do solucionador, e `r(init)` é a raiz da cauda na direção do efeito em `cmh`, `mcc` e `trend`; `power repeated` divide as variâncias efetivas pelo número de medidas repetidas (`Var_be` = variância x (1 + (M - 1) corr) / M, `Var_w` é a variância das médias) e multiplica a não centralidade por epsilon; `power twoway` com `n()` usa sujeitos inteiros por célula, mostra a variância ponderada com `cellweights()` e lista `Nij` quando as células diferem; `power cmh` toma N como múltiplo da soma dos pesos dos estratos, divide grupos iguais ao meio (fracionário quando N é ímpar), arredonda para cima o grupo experimental com `grratios()`, não mostra a mensagem de iteração com `onesided` e tem a tabela de grupo por estrato no layout do Stata; `power cox` e `power logrank` calculam N a partir dos eventos antes de arredondar e mostram E = teto de N (1 - Pr_w) Pr_E; a largura dos rótulos cresce com o maior rótulo e as tabelas mostram o poder pedido quando o tamanho é calculado
- Ainda não disponíveis nesses métodos: `graph()`, `saving()`, `show`, `st1()`, `n1()` e `n2()`

## Fase 34: modelos, parte 4 ✅

- [x] `gmm` com `igmm` (matriz de pesos iterada; `igmmiterate()`, `igmmeps()` e `igmmweps()`) e com `derivatives()` (derivadas analíticas do resíduo de cada equação, uma por parâmetro)
- [x] `ivpoisson cfunction` com mais de um regressor endógeno (uma equação de primeiro estágio e um parâmetro `/c_` para cada um)
- [x] `ivregress gmm` com `wmatrix(hac kernel opt)`: o número de defasagens vem da regra de Newey e West (1994), que depende dos dados
- Testes em `tests/test_models_block_d.py`.
- Conferido com o log do Stata 14: caso `1920` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Encontrado e corrigido no caminho: na forma interativa as derivadas analíticas são `derivative()` (singular) e o plural `derivatives()` é recusado; `gmm` guarda o e() do Stata (e(params), e(sexp_1), e(inst_1), e(init), e(S), e(W), e(V_modelbased)...) e `igmm` informa a convergência do vetor de parâmetros; a defasagem de `wmatrix(hac kernel opt)` segue o [R] ivregress: m* = int(20 (T/100)^a) a limita, Bartlett e Parzen a truncam e a quadrática espectral a mantém real (22.000), a defasagem da VCE é escolhida de novo com os resíduos do GMM, e a saída diz que as defasagens vieram do método de Newey-West; o R-quadrado fica ausente quando a soma de quadrados do modelo é negativa; `ivpoisson cfunction` guarda o e() do Stata e escreve a nota de cluster; o Stata ecoa as linhas em branco de um do-file como ". ".
- Não feito nesta parte: `ivprobit` e `ivtobit` com `twostep` e com mais de um regressor endógeno (o estimador em dois passos e a verossimilhança multivariada precisam das fórmulas de Methods and formulas do manual).

## Fase 35: modelos, parte 5 ✅

- [x] `constraints()` nos modelos de máxima verossimilhança feitos com o motor de várias equações, usado por `biprobit` e `frontier` (também com `uhet()` e `vhet()`): as restrições são lidas contra os nomes de e(b), o modelo é maximizado nos parâmetros livres, e(Cns) é guardada, as restrições aparecem acima da tabela e um parâmetro fixado por elas mostra `(constrained)`
- [x] `biprobit` com `partial` (observabilidade parcial: só o produto dos dois desfechos é observado)
- Testes em `tests/test_models_block_e.py`.
- Conferido com o log do Stata 14: caso `1922` (as diferenças e o motivo de cada uma estão em `compat/known_differences.txt`). Encontrado e corrigido no caminho: cada probit de comparação avisa as restrições que não consegue aplicar ("constraint number 1 caused error r(303)"); com restrições o `biprobit` informa o teste de Wald de rho = 0 (e(chi2_c), e(chi2_ct) Wald), mostra rho como restrito quando athrho é, e guarda o e() do Stata; com restrições o `frontier` testa as primeiras inclinações independentes, não informa o teste LR de sigma_u = 0 e guarda e(z) e e(p_z), o teste de assimetria dos resíduos de MQO, e não mostra erro-padrão para sigma2 e lambda quando uma variância é fixada. O modelo de comparação do `partial` no Stata não é o do manual (ver a diferença conhecida).
- Não feito nesta parte: `frontier` com `cm()` e `constraints()` juntos (o modelo é ajustado em ln sigma_v^2 e ln sigma_u^2, mas mostrado em `/lnsigma2` e `/ilgtgamma`).

## Fase 36: modelos, parte 6 ✅

- [x] As formas com programa de `nl` (programa avaliador `nl func @ ...` com `parameters()` ou `nparameters()`, e programa de expressão substituível `nl sexp : ...` que devolve `r(eq)` e `r(title)`), `nlsur` (`nlsur func @ ...` com `nequations()`, e `nlsur sexp : ...` que devolve `r(n_eq)` e `r(eq_1)`, ...) e `gmm` (programa de momentos com `nequations()` ou `equations()`, `parameters()` ou `nparameters()`, e instrumentos pelo nome da equação)
- Testes em `tests/test_models_block_f.py`.
- Conferido com o log do Stata 14: caso `1923`. Encontrado e corrigido no caminho: `gmm` recusa `parameters()` com expressões (a opção é dos programas de momentos), mostra a saída da primeira chamada do programa de momentos, guarda e(evalprog) e rotula os instrumentos com os nomes de `equations()`; `nl` e `nlsur` guardam o e() do Stata (e(type), e(params), e(sexp), e(init), e(Sigma)...), mantêm a linha de comando da forma com `:`, e `predict` depois de `nl` avisa que a opção yhat foi assumida; o `nlsur, nls` do Stata pondera cada equação pelo inverso da variância residual do ajuste sem pesos e informa V = (J'WJ)^-1; com programa avaliador o `nlsur` mostra Parms ".", o R-quadrado não centrado e Constant (none); e(ll) do `nlsur` usa a covariância dos resíduos finais.
- Não feito nesta parte: derivadas analíticas devolvidas pelos programas (`hasderivatives`, as variáveis de `derivatives()` de um programa de momentos); as derivadas continuam numéricas.

## Fase 37: modelos, parte 7 ✅

- [x] `slogit` com `dimension()` acima de 1: uma equação de coeficientes por dimensão (`dim1`, `dim2`, ...), os parâmetros phi de cada dimensão e as restrições identidade nas primeiras categorias que não são a base
- [x] `exlogistic` com `binomial()`, `group()` (a distribuição condicional aos sucessos de cada grupo), `condvars()` e `estconstant`; `expoisson` com `exposure()`, `offset()` e `condvars()`; com essas opções o teste escore do modelo usa os momentos condicionais das estatísticas
- Testes em `tests/test_models_block_g.py`.
- Conferido com o log do Stata 14: caso `1924`. Encontrado e corrigido no caminho: os parâmetros phi fixados em 0 aparecem como `(omitted)` e o e(b) do `slogit` tem todos os phi das categorias que não são a base, com e(Cns), e(outcomes) e os demais resultados do Stata; o `exlogistic` com uma só variável não mostra o escore do modelo, com `estconstant` e razões de chances não mostra a linha da constante, com `binomial()` conta as tentativas como observações e nomeia a variável binomial, e com `group()` mostra os grupos no cabeçalho; o `expoisson` mostra a linha da exposição ou do offset; ambos imprimem as linhas de progresso do Stata e guardam o e() do Stata (sem e(V)).
- Não feito nesta parte: `terms()` e `saving()` de `exlogistic` e `expoisson` (o manual não mostra o layout dos testes conjuntos nem as variáveis da distribuição salva).

## Fase 38: modelos, parte 8 ✅

- [x] `teffects ra`, `ipw`, `ipwra` e `aipw` com tratamentos de vários níveis: um modelo de desfecho por nível, modelo de tratamento logit multinomial, os efeitos de cada nível contra `control()` (e o ATET de `tlevel()`), as médias dos desfechos potenciais de todos os níveis com `pomeans`; variância robusta das equações de estimação empilhadas
- Estimadores em `core/treatfx.py` (`teffects_multi`, `mlogit_fit`); testes em `tests/test_models_block_h.py`.
- Conferido com o log do Stata 14: caso `1925`. Encontrado e corrigido no caminho: o nível tratado padrão do ATET é o primeiro nível depois do controle; e(b) tem todos os parâmetros e o e() segue a lista do Stata (contagens por nível, e(tlevels)); um modelo de tratamento probit é recusado com a mensagem do Stata.
- Não feito nesta parte: tratamentos de vários níveis em `nnmatch` e `psmatch`, outros modelos de desfecho, `predict` depois de `teffects`.

## Fase 39: modelos, parte 9 ✅

- [x] `ivprobit` e `ivtobit` com `twostep`: o estimador de mínimo qui-quadrado de Newey (1987), pelos seis passos de Methods and formulas do manual (primeiros estágios, probit ou tobit nas variáveis exógenas e nos resíduos, o ajuste 2SIV, Omega, a estimativa de distância mínima e o teste de Wald de exogeneidade), com um ou mais regressores endógenos
- Testes em `tests/test_models_block_i.py` (o probit em dois passos dá os coeficientes de máxima verossimilhança divididos por sqrt(1 - rho^2); o tobit em dois passos dá os de máxima verossimilhança).
- Conferido com o log do Stata 14: caso `1926`. Encontrado e corrigido no caminho: o layout do cabeçalho e do rodapé e o e() dos estimadores em dois passos, as regressões de primeiro estágio de `first`, as contagens de censura com separador de milhar, e os graus de liberdade do `regress` com separador de milhar. A máxima verossimilhança com dois regressores endógenos chega ao máximo do Stata, mas os erros-padrão e a parametrização do teste de exogeneidade não foram identificados (ver a diferença conhecida).
- Não feito nesta parte: máxima verossimilhança com mais de um regressor endógeno (o manual dá a verossimilhança, mas não a parametrização de Sigma que o Stata mostra).

## Fase 40: modelos, parte 10 ✅

- [x] `eteffects` pela função de controle de Methods and formulas do manual: o resíduo do modelo de tratamento probit é t - Phi(z'pi), e o modelo de desfecho de cada braço (`linear`, `probit`, `fractional` ou `exponential`) o inclui; a variância trata os coeficientes do probit como conhecidos, como o Stata faz
- Conferido com o log do Stata 14 do caso `1908`: o `eteffects` linear agora coincide (estimativas e erros-padrão), e as suas linhas saem da diferença conhecida. Testes em `tests/test_models_block_j.py`.
- Conferido com o log do Stata 14: caso `1927`. Encontrado e corrigido no caminho: no ATET o momento do efeito é t (m1 - POM0) n/nt - ATET em todas as observações, o e() segue a lista do Stata com todos os parâmetros em e(b), e os modelos de desfecho são rotulados pelo nome da opção; os erros-padrão dos desfechos probit e fracionário diferem (ver a diferença conhecida).
- `etregress` e `etpoisson` com `cfunction` não estão nos manuais do Stata 14 (a opção veio numa versão posterior): saem de "Faltam para a 1.0".

## Fase 41: sistema de classes do Stata ✅

- [x] Arquivos `.class` no adopath ([P] class): `class nome { ... }, inherit()`, `classwide:` e `instancespecific:`, membros `double`, `string`, `array` e de outras classes, com valores iniciais pré-gravados, e programas-membro; `.obj = .classe.new`, cópias, referências `.ref`, arrays (`.a[i]`) e membros aninhados; o contexto implícito dos programas-membro, `.Global`, `.Local`, `.Super` e `.Super(classe)`; `class exit`; os embutidos (`.objtype`, `.isa`, `.classname`, `.isofclass`, `.objkey`, `.uname`, `.ref_n`, `.copy`, `.arrnels`, `.arrindexof`, `.classmv`, `.instancemv`, `.dynamicmv`, `.superclass`, `.Declare`, `.Arrdropel`, `.Arrdropall`, `.Arrpop`, `.Arrpush`), `.new`, `.oncopy`, `.destructor` e `.macroexpand`; `` `.obj.membro' `` em macros; `classutil` (`drop`, `describe`, `dir`, `cdir`, `which`) e `cutil`; `discard` e `clear all` esvaziam o sistema de classes. Código em `lang/classes.py`, `lang/classeval.py` e `commands/classcmd.py`; testes em `tests/test_classes.py`
- Conferido com o log do Stata 14: caso `1928` (com os seus `.class` em `compat/do/classes/`). Achado e corrigido no caminho: o formato de `classutil describe`, `dir` e `cdir` e o seu `r(type)`; as mensagens e códigos do Stata para tipos incompatíveis (4026, 4027), referência atribuída com `=` (9999), classes e membros desconhecidos, `class exit` fora de programa-membro, `.Arrpush` em algo que não é array, `.Declare` de nome existente e `classutil drop`; com herança múltipla valem os programas-membro do pai mais à esquerda; `.Arrpop` reduz `.arrnels` em um mesmo passando por elementos vazios; as linhas de comando ecoadas quebram no linesize. Fora do teste: no Stata 14 um objeto devolvido por `class exit` e atribuído a um membro declarado, ou a um objeto que já existe, fica solto e o Stata cai (segfault). Ainda `VERIFY`: a forma das chaves e dos unames. `.objfile` não está no manual e ficou de fora.

## Fase 42: estatística multivariada, parte 3 ✅

- [x] `rotate` e `rotatemat` com os critérios do [MV] rotatemat minimizados pelo algoritmo de projeção do gradiente (`vgpf`, `entropy`, `tandem1`, `tandem2`, `cf()`, `bentler`, `oblimax`, `quartimin`, `target()`, `partial()`, ortogonais ou oblíquos) e as opções de otimização (`iterate()`, `tolerance()`, `gtolerance()`, `ltolerance()`, `protect()`, `maxstep()`, `init()`, `random`); as rotações são ortogonais, salvo com `oblique` ou com o método `promax`; as colunas ficam com soma positiva e soma de quadrados decrescente, o que reproduz os valores do critério, o número de iterações e as matrizes de rotação dos exemplos do `rotatemat` no manual. Código em `core/rotation.py` e `commands/mvrotate.py`
- [x] `pca` com `vce(normal)` (erros padrão dos autovalores, dos autovetores e da variância explicada, viés dos autovalores, testes LR de independência e de esfericidade, `e(b)` e `e(V)`), `novce`, `level()` e `means`; `estat factors` (AIC e BIC dos modelos ML com 1, 2, ... fatores) e `estat rotatecompare` depois de `factor` e de `pca`
- [x] `estat correlations`, `estat loadings`, `estat rotate` e `estat rotatecompare` depois de `canon` (`commands/mvcanon.py`); o sinal das variáveis canônicas segue o exemplo `auto` do manual e o Stata 14 (o maior coeficiente padronizado do primeiro conjunto é positivo)
- [x] `mvtest covariances` com `compound`, `block()`, `equals()` e `missing`; `mvtest correlations` com `equals()` e o teste de Jennrich para `by()`; `mvtest normality` com `univariate` e `bivariate`, a assimetria de Mardia com correção de amostra pequena, o p bilateral de Henze-Zirkler e os resultados guardados do manual; `by:` com `mvtest` (`commands/mvtest.py`)
- [x] `manova` com termos de erro (`/`, termos testados contra o primeiro termo do segmento seguinte, termos de erro testados só quando seguidos de barra) e aninhamento em vários níveis (`a|b|c`, também no `anova`); `manovatest` com termos de erro agrupados e `test(matname)` na matriz de desenho superparametrizada
- Conferido com os exemplos do manual (rotatemat, audiometric, auto, iris, milktruck, metabolic, videotrainer e reading2 dão os números do manual) e com o log do Stata 14: caso `1929` (os dados agora vêm de `runiform()`, porque o OpenDTA não reproduz o `rnormal()`). Achado e corrigido no caminho: o formato de todos os cabeçalhos e tabelas novos e a ordem de `r()` e `e()`; os títulos dos critérios; a escala do `bentler` no Stata; a variância de segunda ordem dos autovalores no `pca` (o `pcamat` fica com a de primeira ordem do manual), `e(b)` só com os autovalores retidos, o teste de esfericidade com `covariance` e o `e(p_s)`; os momentos de Henze-Zirkler; o `e()` completo do `manova`. O número de iterações da projeção do gradiente, o "convergence not achieved" do Stata, critérios planos e os modelos Heywood do `estat factors` ficam como diferença conhecida; ainda `VERIFY`: os pontos de partida aleatórios do `protect()`.

## Fase 43: funções e comandos de do-files de pesquisa ✅

- [x] Funções: as de datas e horas (`ym()`, `yq()`, `yh()`, `yw()`, `mofd()`, `dofm()`, `qofd()`, `dofq()`, `hofd()`, `dofh()`, `wofd()`, `dofw()`, `yofd()`, `dofy()`, `week()`, `halfyear()`, `daily()`, `monthly()`, `quarterly()`, `halfyearly()`, `weekly()`, `yearly()`, `clock()`, `Clock()`, `mdyhms()`, `Cmdyhms()`, `dhms()`, `hms()`, `hh()`, `mm()`, `ss()`, `cofd()`, `dofc()`, `Cofc()`, `cofC()`, `hours()`, `msofhours()` e as demais, com os segundos intercalares do `%tC` e `date()` com `topyear`), de texto (`strtoname()`, `plural()`, `soundex()`, `strrpos()`, `indexnot()`, a família `ustr*()`, `uchar()`), distribuições (`binomialp()`, `poissonp()`, `nbinomial()`, `hypergeometric()`, qui-quadrado, t e F não centrais e suas inversas), `trigamma()`, `reldif()`, `recode()`, `irecode()`, `autocode()`, `maxbyte()` e os outros limites, `fileexists()`, `fileread()`, `filewrite()`. Código em `core/stdate.py` e `lang/functions.py`
- [x] Comandos: `bsqreg`, `iqreg` e `sqreg`; o conjunto pk (`pkexamine`, `pksumm`, `pkcollapse`, `pkshape`, `pkcross`, `pkequiv`); `forecast` (`create`, `estimates`, `identity`, `exogenous`, `adjust`, `solve`, `describe`, `list`, `query`, `drop`, `clear`); `estat vif`; `robvar`, `sfrancia`, `sdtesti`, `qqplot` e `qladder`; `mkmat`, `svmat`, `numlist`, `rcof`, `fvset`, `bsample`, `hexdump`, `aorder`, `move`, `renpfix`, `numlabel`, `query` e `set_defaults`; os nomes antigos `hettest`, `ovtest`, `lstat`, `vif`, `treatreg`, `svydes`, `svylc` e `prop`. Código em `core/pk.py`, `core/basestats.py`, `estimation/qregfam.py`, `estimation/forecast.py` e módulos novos em `commands/`; testes em `tests/test_functions_more.py` e `tests/test_commands_more.py`
- Conferido com os logs do Stata 14 dos casos `2001` a `2007` (do-files de uma análise do Vigitel). Encontrado e corrigido no caminho: `creturn list` com os grupos, linhas e anotações do Stata e os demais valores de `c()`; `input` lê `.5`; o `tabulate` alarga a coluna do rótulo até 39 (uma via) e 21 (duas vias) caracteres; `tabstat, by()` com uma variável põe as estatísticas em colunas e corta os rótulos em `labelwidth(16)`; `compress` mantém os formatos numéricos; `use` com lista de variáveis mantém a ordenação só até a primeira variável não lida e deixa `c(changed)` em 0; o log do modo batch é o log sem nome; `pwcompare` depois de `svy:`. Ainda `VERIFY` (caso `2008`, à espera do log do Stata): os layouts dos comandos novos, `query` além de `memory`, os cabeçalhos com bootstrap, as medidas pk e os padrões do `forecast`.

## Fase 44: `cls` ✅

- [x] `cls` limpa a janela Results na interface gráfica (também Ctrl+L, Edit > Clear Results) e o terminal no console; os arquivos de log abertos mantêm o texto (`commands/uicmd.py`, `core/output.py`, `cli.py`, `gui/main_window.py`, `gui/panes.py` e `gui/window_layout.py`), com página de ajuda e testes.
- Conferido com o log do Stata 14: caso `2011` (o log registra o comando e mantém o texto; o que vem depois de `cls` é ignorado). Ainda `VERIFY`: o que a janela Results mostra logo depois do `cls`, que o modo batch não permite ver

## Fase 45: BRR com matrizes de Hadamard de qualquer ordem ✅

- [x] `svy brr` com matrizes em `hadamard()` de ordens que não são potências de 2 (12, 20, 24...), com as verificações do Stata: matriz quadrada, H'H = nI, pelo menos tantas colunas quantos estratos, 2 UPAs por estrato. Sugestão de @skolenik na [#137](https://github.com/yaskepalhares/opendta/issues/137)
- Conferido com o log do Stata 14: caso `2013` (ordens 12 e 20). Encontrado e corrigido no caminho: `fay()` no prefixo `svy` era ignorado sem aviso, o que dava os erros padrão do BRR sem o ajuste de Fay; o `e()` de `svy: mean`, `proportion`, `total` e `ratio` com replicação tem `e(N_reps)`, `e(b_brr)` e os demais resultados, na ordem do Stata

## Fase 46: `swilk` com empates e poucas observações, `mi` com variáveis categóricas ✅

- [x] `swilk` igual ao Stata em todos os dígitos com empates (a soma de quadrados dos escores é tomada em torno da média), com 3 a 11 observações (`r(V)` é relativo à mediana de 1 - W sob normalidade; a distribuição exata para n = 3), com 2 observações e com variável constante
- [x] `mi impute` com `logit`, `ologit` e `mlogit`: a variável termina como `byte` e entra nos outros modelos condicionais do `chained` e do `monotone` como variável de fator (`i.b`), na ordem de imputação; antes, os preditores de `ologit` e `mlogit` entravam de forma linear
- [x] `mi estimate` com o `e()` do Stata: `e(b_mi)`, `e(V_mi)`, `e(rvi_mi)`, `e(pise_mi)`, `e(re_mi)`, os graus de liberdade e os resultados do comando que não variam entre as imputações; `e(b)` e `e(V)` só com `post`; variáveis de fator e pontos de corte na tabela como no próprio comando
- Conferido com os logs do Stata 14: casos `2009`, `2010` e `2014`. Encontrado e corrigido no caminho: `test` depois de `mi estimate: regress` parava com um erro interno (desde a 0.14.2); `r(mean)` na sintaxe antiga do `cii` para proporções

## Fase 47: pós-estimação após `regress` ✅

- [x] `estat` após `regress` e `anova`: `szroeter`, `imtest` (com `white`), `esize` (eta e ômega ao quadrado, com intervalos da F não central) e, após `regress`, `archlm`, `bgodfrey` e `durbinalt`; `hettest` com `mtest()` e `fstat`; `vif` com variáveis de fator, na ordem do modelo, e a linha `intercept` do `uncentered`
- [x] `predict` após `regress`: `dfbeta()`, `dfits`, `covratio`, `welsch`, `pr(a,b)`, `e(a,b)` e `ystar(a,b)`; as novas variáveis têm os rótulos do Stata; as estatísticas que o Stata recusa após erros-padrão robustos ou com pesos param com a mensagem dele
- [x] O comando `dfbeta` e os gráficos `avplot`, `avplots`, `cprplot`, `acprplot` e `lvr2plot`
- Conferido com os logs do Stata 14: casos `2015`, `2016` e `2017`, e os pontos de 27 gráficos. Código em `core/regdiag.py` e `estimation/regpost.py`. Encontrado e corrigido no caminho: `estat hettest, mtest` era ignorado sem mensagem; `estat hettest` e `estat ovtest` ignoravam os pesos da regressão; a linha de `c.x#i.g` na tabela da regressão é `g#c.x`; `predict, cooksd` cobre as observações fora da amostra da estimação. Ainda `VERIFY`: os últimos dígitos do `r()` no `estat imtest`, a spline do `mspline` e a ordem dos empates no `estat vif`

## Distribuição e documentação

- [x] Licença MIT e avisos de licença dos componentes de terceiros
- [x] Download para macOS (Apple Silicon e Intel) com a Release gerada pelo GitHub Actions a cada tag `v*`
- [x] Toda a documentação publicada no GitHub em inglês, com cópia em português (`*.pt-BR.md`) e o seletor **English | Português** no topo de cada página; comentários do código e mensagens de commit em inglês
- [x] Busca e instalação de atualizações dentro do app (Releases do GitHub, download verificado, verificação diária que pode ser desligada)
- [x] Download para Windows (64 bits, Intel/AMD): instalador por usuário e `.zip` portátil, gerados pelo mesmo workflow
- [x] Versão 1.0: README curto com captura de tela, documentação em `docs/` (primeiros passos, recursos, testes, desenvolvimento), `CONTRIBUTING.md`, modelos de issue (diferença com o Stata, bug, pedido de comando) e de pull request; o workflow de release confere se a tag coincide com a versão

## Melhorias em relação ao Stata (ao longo das fases)

- [x] Explicação dos erros: depois da mensagem e antes do r(#), uma linha diz o que deu errado no contexto do comando e outra sugere como resolver (nomes parecidos, arquivos parecidos na pasta, número de observações…). Em inglês ou português, conforme o idioma da interface; `set hints off` desliga
- [x] Explicações para iniciantes: o que deu errado com os dados à mão (faltantes por variável, variáveis de texto ou numéricas, valores do desfecho, contradições do assert, tamanhos de matrizes), por que a regra existe, o comando corrigido (= no lugar de ==, funções do egen no generate, aspas para texto e rótulos de valor, bysort, nomes sem espaço ou acento...) e um link clicável para a ajuda; novas páginas de ajuda para operadores, funções, valores faltantes e by
- [x] `set numerics precise`: QR no `regress`, `D.`/`S.` em double, passo final de Newton no `ml`/`optimize()`, Richardson nas derivadas numéricas e variáveis novas em double (o padrão `stata` reproduz os arredondamentos do Stata)
- [ ] Opções estatísticas além do Stata: `vce(cr2)` com graus de liberdade de Satterthwaite, *wild cluster bootstrap*, `logit, firth`
- [x] Expoente sobrescrito na notação científica exibida (`1.0000×10¹⁰`, `2.5×10⁻⁵`), mantendo a largura do formato; `set superscript off` (ou Help → Superscript Exponents) volta ao `e+10` do Stata. `string()`, macros, `file write`, exportação e `sprintf()`/`strofreal()` do Mata ficam sempre na forma do Stata
- [x] O Review pode listar os comandos executados pelos do-files (`do`, `run`, `include` e os botões Do e Run do Editor de do-files) sob a linha do do, com os do-files aninhados e os comandos com erro em vermelho, e as seleções do editor identificadas pelo arquivo (Settings > General > Session; desligado por padrão, como no Stata, em que o Review mostra só `do "<arquivo temporário>"`)

## Faltam para a 1.0

Comandos e opções do Stata 14 que o OpenDTA ainda não tem, por área. Todos são necessários para a 1.0; a ordem é a dos blocos de [docs/next-steps.pt-BR.md](docs/next-steps.pt-BR.md), ajustada pelos pedidos abertos com o modelo [Command request](https://github.com/yaskepalhares/opendta/issues/new?template=command-request.md).

- **Manipulação de dados**: `icd9p` com a lista de procedimentos da ICD-9-CM.
- **Modelos**: `ivprobit` e `ivtobit` por máxima verossimilhança com mais de um regressor endógeno; `asmprobit` e `asroprobit` com `altwise`, alternativas não balanceadas e outras estruturas de covariância; `exlogistic` com `terms()` e `saving()`, e `expoisson` com `saving()`; derivadas analíticas dos programas de `nl`, `nlsur` e `gmm`; `frontier` com `cm()` e `constraints()` juntos; `teffects` com outros modelos de desfecho e `predict`; `stteffects wra`.
- **Pós-estimação após `regress`**: os testes de quebra estrutural `estat sbknown` e `estat sbsingle` ([R] regress postestimation time series).
- **Dados em painel**: `xtunitroot` com `llc` e `ips` (precisam dos momentos tabelados dos artigos originais), `trend` no `ht`, `lags()` no `breitung` e as escolhas automáticas de defasagens do `kernel()`; `xtregar` com `lbi`; `xtabond` com `diffvars()`.
- **Séries temporais**: `vec` com `bconstraints()`, `aconstraints()` e `sindicators()`, e os valores críticos de Osterwald-Lenum para as tendências diferentes de `constant` e `rconstant`; `svar` com `lrconstraints()`; `fcast compute` com `bs` e `bsp`, depois de modelos com variáveis exógenas e com defasagens não consecutivas; `arfima` com `mpl` e `smemory`; `ucm` com `constraints()`; `sspace` com `covstate()` e `covobserved()` diferentes de `diagonal`, restrições nas variâncias e estados com defasagens acima de um; `dfactor` com mais de um fator e autorregressões nos erros; `mgarch vcc`, `distribution(t)`, `het()`, `constraints()` e `vce(robust)`; `predict` com os estados, os componentes e `smethod()` e `estat` depois de `ucm`, `sspace` e `dfactor`; `predict` e `estat` depois de `mgarch`.
- **Estatística multivariada**: `discrim` com `ties()`, `priors(matname)` e pesos, `estat correlations`, `estat grsummarize` e `estat manova`; `ca` e `mca` com pontos suplementares, `method(indicator)` e os outros subcomandos de `estat`; `mds` com `method(nonmetric)`, `loss()`, `transform()` e `addconstant`; `mdslong` com `s2d()`.
- **Modelos multinível**: `intmethod(laplace)` com mais de um nível; efeitos aleatórios cruzados (`_all:`) nos comandos `me`.
- **Outras suítes**: `power` com `graph()`, `saving()`, `show`, `st1()` e `n1()`/`n2()` em `twoway`, `repeated`, `cmh`, `mcc`, `trend`, `cox`, `exponential` e `logrank`; `power exponential` com os resultados `r(E0_vec)`, `r(Ea_vec)` e `r(Pr_vec)`; `power repeated` com o multiplicador m de Muller e Barton em `covmatrix()` não esférico (o poder difere do Stata na 4ª casa); `gsem` com variáveis latentes por observação e por conglomerado no mesmo modelo; `svy:` com `ivprobit`, `ivtobit` e os demais estimadores que ainda não aceitam pesos; `e(b)` de `sem`, `gsem` e `irt` com os parâmetros restritos (e `e(Cns)`); `svy:` guardando os resultados `e()` do estimador.

Conferidos nos manuais do Stata 14 e retirados desta lista porque o Stata 14 não os tem: variáveis suplementares no `pca`, uma opção `matrix()` do `rotate` (a versão para matrizes é o `rotatemat`), a hipótese `pairwise` do `mvtest`, uma opção `by()` do `mvtest normality` (só o prefixo `by:`), `lootable`/`looclass` depois de `discrim logistic` (o manual não permite), `method(johnson)` no `ca`/`mca`, `terms()` no `expoisson`, tratamentos de vários níveis no `teffects nnmatch` e `psmatch` (só dois níveis), `fa` no `xtdata`, `ma()` no `dfactor`, uma opção `exog` do `fcast`, `teffects`, `small`, `collapse`, `h()` e `vce(cluster)` no `xtabond`, `xtdpd` e `xtdpdsys` (opções do `xtabond2`, de usuário), o prefixo `bayes:` (Stata 15; o OpenDTA já o tem para `regress`, `logit`, `probit` e `poisson`) e o `irt` com `group()` (versão posterior). Os dois últimos vão com as versões posteriores em [Depois da 1.0](#depois-da-10).

Ficam de fora da 1.0 de propósito, como limitações conhecidas: `import haver`, que lê os bancos da Haver Analytics só pelo software da própria Haver (Windows e licença paga), e o carregamento de plugins compilados do Stata (`program nome, plugin` e `plugin call`), que são código de máquina escrito para a interface interna do Stata; o mesmo cálculo pode ser escrito num do-file, num ado-file ou em Mata.

## Depois da 1.0

O que vem depois que todos os comandos do Stata 14 estiverem cobertos, em ordem de prioridade. São melhorias em relação ao Stata para inquéritos populacionais de saúde e epidemiologia, mais alguns recursos das versões seguintes do Stata. A maioria não tem equivalente no Stata 14; por isso a referência é a literatura ou o R (`survey`), e não um log do Stata, e cada item diz como será validado. A estatística fica em `core/`, separada da sintaxe (veja [docs/next-steps.pt-BR.md](docs/next-steps.pt-BR.md)).

**P0: amostras complexas e epidemiologia**

1. Calibração de pesos: pós-estratificação, *raking*, calibração linear e logit, aparamento (*trimming*) e diagnóstico dos pesos (tamanho efetivo de amostra de Kish, variabilidade dos pesos).
2. Intervalos de confiança de prevalência para estimativas raras ou extremas (Clopper-Pearson e Wilson com tamanho efetivo de amostra) e um relatório de confiabilidade (CV, graus de liberdade, tamanho efetivo, UPAs por domínio), como aviso na saída do `svy:`.
3. Tabelas de resultados prontas num só comando: Tabela 1 ponderada (`n`, `%`, IC, valor de p, `by()`), regressões lado a lado (como o `esttab`) com razões de prevalência e IC em português ou inglês, exportadas para Word, Excel e LaTeX (reaproveitando o `putexcel`).
4. Razões de prevalência e prevalência ajustada: `binreg` (bloco 10) com `svy:`, e `margins`/`predict` com IC para a prevalência ajustada depois de `poisson`, `glm` e `binreg`.
5. As opções que já estão em [Melhorias em relação ao Stata](#melhorias-em-relação-ao-stata-ao-longo-das-fases): `vce(cr2)` com graus de liberdade de Satterthwaite, *wild cluster bootstrap* e `logit, firth`.
6. Verificações e dicas antes do `svy:`: estratos com uma só UPA, `if` no lugar de `subpop()`, `svyset` ou pesos ausentes (amplia o `core/hints.py`).

**P1: fluxo de trabalho com inquéritos**

7. Importador dos dicionários de inquéritos do IBGE (PNS, POF, PNAD) e do layout do Vigitel: gera o `infile` e os rótulos de valores.
8. Tamanho de amostra para inquéritos: efeito de desenho, não resposta, alocação ótima por estrato, conglomerados (ICC).
9. Índices de desigualdade em saúde (índice de inclinação e índice relativo de desigualdade, índice de concentração) com `svy:`.
10. Não resposta: ponderação pelo inverso da probabilidade de resposta, e `mi` compatível com `svyset`. Desenho proposto para o `mi` na [#136](https://github.com/yaskepalhares/opendta/issues/136) por @skolenik, a partir de Shao e Sitter (1996):
    - **Uma imputação por réplica.** Os pesos de réplica guardados pelo `svyset` definem as imputações: a imputação *m* é calculada com o peso de réplica *m*; assim, M é igual ao número de réplicas e `mi impute, add()` é recusado.
    - **Métodos.** Só bootstrap e BRR básico. Jackknife, SDR, bootstrap de médias (`bsn()`) e BRR de Fay param com erro, porque o método não vale para eles.
    - **Dados.** Só o estilo `flong`, já que cada imputação precisa do seu próprio peso em todas as observações. O `mi update` precisa aceitar um peso que muda entre as imputações.
    - **Estimação.** `mi estimate: svy:` ajusta cada imputação com o seu peso de réplica, nunca com o peso principal. A estimativa pontual é a média das réplicas.
    - **Variância.** A variância entre réplicas é o padrão, como no artigo; as regras de Rubin são uma opção. A variância entre réplicas já inclui a variância amostral; por isso, somar a variância dentro das imputações pode contá-la duas vezes, e uma simulação decide como documentar isso.
    - **Graus de liberdade.** Os do desenho, ou o menor entre os do desenho e os de Rubin quando se usam as regras de Rubin.
    - **Validação.** Cobertura em simulações com população conhecida, e os mesmos passos programados no R com o `survey`, já que o Stata 14 não tem equivalente.
11. Escalas e índices com pesos: alfa de Cronbach e ômega, análise fatorial e TRI ponderadas (depois dos blocos 8 e 11), e escores de segurança alimentar e de dieta (EBIA, NOVA, adequação da dieta).
12. Padronização direta e indireta com o desenho amostral, e tendências entre inquéritos (*joinpoint*/APC), com testes de diferença entre domínios e correção para comparações múltiplas.

**P2: relatórios, gráficos e ferramentas**

13. Relatórios reprodutíveis: um do-file que escreve um documento Markdown/HTML/docx com comandos, tabelas e gráficos.
14. Gráficos: exportação e importação de JSON do Plotly (um subconjunto documentado de tipos de gráfico); testes de integridade das exportações SVG, PNG, JPEG e PDF; SVG com texto editável. O OpenDTA mantém o seu formato `.gph` próprio: ler o `.gph` do Stata continua fora de escopo (veja abaixo).
15. Python dentro dos do-files (blocos `python:`, com pandas e scikit-learn).
16. Bootstrap, jackknife e pesos de réplica em paralelo; ambiente e semente registrados em cada resultado.

**P3: mais adiante**

17. Estimação para pequenas áreas (modelos de área de Fay-Herriot).
18. Comandos e mudanças selecionados das versões seguintes do Stata, até o Stata 19. A cobertura é mais limitada que a do Stata 14, a única versão disponível ao projeto para testes: esses recursos seguem os manuais públicos e são conferidos com a literatura ou o R quando possível, e não com um log do Stata.
19. Uma versão que roda no navegador (veja Longo prazo).

## Longo prazo

Para registro, a ordem depois da 1.0:

1. Terminar todos os comandos da versão-alvo (os blocos de [docs/next-steps.pt-BR.md](docs/next-steps.pt-BR.md)) e lançar a 1.0. Nada de [Depois da 1.0](#depois-da-10) vem antes.
2. As prioridades de [Depois da 1.0](#depois-da-10) e, em seguida, comandos e mudanças selecionados das versões seguintes do Stata, com cobertura mais limitada (item 18).
3. Uma versão que roda no navegador, sem instalar nada: o núcleo estatístico (Python, NumPy e SciPy) roda em WebAssembly pelo Pyodide. Ela aproveita a separação entre o núcleo estatístico e a camada Stata que os comandos novos já seguem.

Fora do escopo: ler os arquivos `.gph` gravados pelo Stata, cujo formato não tem especificação pública ([política de desenvolvimento](docs/clean-room-policy.pt-BR.md)); o OpenDTA grava gráficos no seu próprio formato `.gph`.
