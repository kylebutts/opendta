{smcl}
{title:Title}

{p 4 4 2}
{bf:dfbeta} {hline 2} DFBETAs of the covariates after regress

{title:Syntax}

{p 8 16 2}
{cmd:dfbeta} [{it:varlist}] [{cmd:,} {opt stub(name)}]

{title:Description}

{pstd}
Creates one variable with the DFBETAs of each covariate of the last {cmd:regress} (all of them
if no {it:varlist} is given): the change in the coefficient, in standard errors, when the
observation is left out. The variables are {cmd:_dfbeta_1}, {cmd:_dfbeta_2}...; {opt stub()}
changes the name. A common cutoff is |DFBETA| > 2/sqrt(N).

{title:Examples}

{phang2}{cmd:. regress price mpg weight}{p_end}
{phang2}{cmd:. dfbeta}{p_end}
{phang2}{cmd:. dfbeta weight, stub(db)}{p_end}
