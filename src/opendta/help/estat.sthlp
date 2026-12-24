{smcl}
{title:Title}

{p 4 4 2}
{bf:estat} {hline 2} Postestimation statistics

{title:Syntax}

{p 8 16 2}{cmd:estat ic} [{cmd:,} {cmd:n(}{it:#}{cmd:)}]{p_end}
{p 8 16 2}{cmd:estat vce} [{cmd:,} {cmd:correlation} {cmd:format(}{it:%fmt}{cmd:)}]{p_end}
{p 8 16 2}{cmd:estat summarize} [{it:varlist}]{p_end}
{p 8 16 2}{cmd:estat hettest} [{it:varlist}] [{cmd:,} {cmd:rhs} {cmd:iid} {cmd:fstat} {cmd:mtest}[{cmd:(}{it:method}{cmd:)}]]  (after {cmd:regress}, {cmd:anova}){p_end}
{p 8 16 2}{cmd:estat szroeter} [{it:varlist}] [{cmd:,} {cmd:rhs} {cmd:mtest(}{it:method}{cmd:)}]  (after {cmd:regress}, {cmd:anova}){p_end}
{p 8 16 2}{cmd:estat imtest} [{cmd:,} {cmd:white}]  (after {cmd:regress}, {cmd:anova}){p_end}
{p 8 16 2}{cmd:estat esize} [{cmd:,} {cmd:omega} {cmd:level(}{it:#}{cmd:)}]  (after {cmd:regress}, {cmd:anova}){p_end}
{p 8 16 2}{cmd:estat ovtest} [{cmd:,} {cmd:rhs}]  (after {cmd:regress}){p_end}
{p 8 16 2}{cmd:estat vif} [{cmd:,} {cmd:uncentered}]  (after {cmd:regress}){p_end}
{p 8 16 2}{cmd:estat archlm} [{cmd:,} {cmd:lags(}{it:numlist}{cmd:)} {cmd:force}]  (after {cmd:regress}){p_end}
{p 8 16 2}{cmd:estat bgodfrey} [{cmd:,} {cmd:lags(}{it:numlist}{cmd:)} {cmd:nomiss0} {cmd:small}]  (after {cmd:regress}){p_end}
{p 8 16 2}{cmd:estat durbinalt} [{cmd:,} {cmd:lags(}{it:numlist}{cmd:)} {cmd:nomiss0} {cmd:robust} {cmd:small} {cmd:force}]  (after {cmd:regress}){p_end}
{p 8 16 2}{cmd:estat classification} [{cmd:,} {cmd:cutoff(}{it:#}{cmd:)}]  (after {cmd:logit}, {cmd:logistic}, {cmd:probit}){p_end}
{p 8 16 2}{cmd:estat gof} [{cmd:,} {cmd:group(}{it:#}{cmd:)}]  (after {cmd:logit}, {cmd:logistic}, {cmd:probit}){p_end}

{title:Description}

{phang}{cmd:estat ic}: AIC = -2 ll + 2 df and BIC = -2 ll + ln(N) df.{p_end}
{phang}{cmd:estat vce}: covariance (or correlation) matrix of the coefficients.{p_end}
{phang}{cmd:estat summarize}: mean, standard deviation, minimum and maximum of
the variables in the estimation sample.{p_end}
{phang}{cmd:estat hettest}: Breusch-Pagan / Cook-Weisberg test, by default with
the fitted values and the normal-errors version; {cmd:iid} uses N R2 from the
regression of the squared residuals and {cmd:fstat} its F test. {cmd:rhs} tests the
covariates of the model, and {cmd:mtest} each variable on its own, with the p-values
unadjusted or adjusted ({cmd:bonferroni}, {cmd:holm} or {cmd:sidak}).{p_end}
{phang}{cmd:estat szroeter}: Szroeter's rank test, that the variance increases with a
variable.{p_end}
{phang}{cmd:estat imtest}: information matrix test, split into heteroskedasticity,
skewness and kurtosis; {cmd:white} adds White's test.{p_end}
{phang}{cmd:estat esize}: eta-squared (or omega-squared) of the model and of each term,
with confidence intervals from the noncentral F distribution.{p_end}
{phang}{cmd:estat archlm}: Engle's test for ARCH effects. {cmd:estat bgodfrey} and
{cmd:estat durbinalt}: Breusch-Godfrey's and Durbin's alternative tests for serial
correlation. The data must be {cmd:tsset}; {cmd:lags()} is 1 if not given. The residuals
before the sample count as 0 unless {cmd:nomiss0} is given.{p_end}
{phang}{cmd:estat ovtest}: Ramsey RESET test with the 2nd to 4th powers of the
standardized fitted values.{p_end}
{phang}{cmd:estat vif}: variance inflation factors, 1/(1 - R2) of the regression of
each covariate on the others; {cmd:uncentered} uses the uncentered R2 (needed after
{cmd:regress, noconstant}).{p_end}
{phang}{cmd:estat classification}: classification table and sensitivity,
specificity and predictive values at the cutoff (default .5).{p_end}
{phang}{cmd:estat gof}: Pearson chi-squared over covariate patterns, or the
Hosmer-Lemeshow test with {cmd:group()}.{p_end}

{title:Earlier names}

{p 4 4 2}
{cmd:hettest}, {cmd:ovtest}, {cmd:vif} and {cmd:lstat} are the names of {cmd:estat hettest},
{cmd:estat ovtest}, {cmd:estat vif} and {cmd:estat classification} in earlier versions of
Stata; they still run.
