{smcl}
{title:Title}

{p 4 4 2}
{bf:avplot, avplots, cprplot, acprplot and lvr2plot} {hline 2} Diagnostic plots after regress

{title:Syntax}

{p 8 16 2}{cmd:avplot} {it:indepvar} [{cmd:,} {opt rlopts()} {opt addplot()} {it:twoway_options}]{p_end}
{p 8 16 2}{cmd:avplots} [{cmd:,} {opt rlopts()} {opt rows(#)} {opt cols(#)} {it:twoway_options}]{p_end}
{p 8 16 2}{cmd:cprplot} {it:indepvar} [{cmd:,} {opt lowess} {opt lsopts()} {opt mspline} {opt msopts()} {opt rlopts()} {it:twoway_options}]{p_end}
{p 8 16 2}{cmd:acprplot} {it:indepvar} [{cmd:,} {it:same options as cprplot}]{p_end}
{p 8 16 2}{cmd:lvr2plot} [{cmd:,} {it:twoway_options}]{p_end}

{title:Description}

{phang}{cmd:avplot}: added-variable plot, the residuals of y against those of {it:indepvar}, both
from the regression on the other covariates. The slope is the coefficient of {it:indepvar},
which may be in the model or not. {cmd:avplots} draws one for each covariate.{p_end}
{phang}{cmd:cprplot}: component-plus-residual plot, e + b x against x, to see nonlinearity;
{cmd:acprplot}, the augmented version, adds the square of x to the regression. {cmd:lowess} and
{cmd:mspline} draw a smooth curve.{p_end}
{phang}{cmd:lvr2plot}: leverage against the normalized squared residuals, with lines at the
means.{p_end}

{title:Examples}

{phang2}{cmd:. regress price mpg weight}{p_end}
{phang2}{cmd:. avplot mpg}{p_end}
{phang2}{cmd:. cprplot weight, lowess}{p_end}
