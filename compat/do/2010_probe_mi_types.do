* Probe: what compat 1201 does not settle about mi: the step that turns an imputed 0/1 variable
* into byte, the conditional models with three imputed variables, and the F test with few
* degrees of freedom (k(M-1) <= 4). The imputed values are not expected to match.
version 14
clear
set seed 2010
set obs 200
generate x = runiform()
generate a = runiform() < .5
generate b = floor(3*runiform()) + 1
generate c = x + runiform()
generate y = x + a + 2*invnormal(runiform())
replace a = . if runiform() < .1
replace b = . if runiform() < .2
replace c = . if runiform() < .3
mi set mlong
mi register imputed a b c

display "=== storage types after each method"
mi impute logit a = x y, add(2) rseed(1)
describe a b c
mi impute ologit b = x y, replace rseed(1)
describe a b c
mi impute chained (regress) c (logit) a (mlogit) b = x y, replace rseed(1)
describe a b c

display "=== model test with k(M-1) <= 4"
mi estimate: regress y x
mi estimate: regress y x c
ereturn list

display "=== describe after mi extract"
mi extract 1, clear
describe
