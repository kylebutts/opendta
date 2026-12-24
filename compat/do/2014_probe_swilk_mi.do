* Phase 46: what the logs of 2009 and 2010 leave open: swilk with 3 observations and with ties in
* few observations, and mi impute and mi estimate with ordered and nominal variables.
version 14
clear
input a b c d e f g h k
1 1 1 1 1 1 1 1 1
2 2 1 2 1 2 1 1 1
4 10 5 2 1 2 1 1 2
. . . 4 2 2 1 2 2
. . . . . 5 2 2 .
. . . . . 9 7 9 .
end
list
display "=== swilk with 3 observations"
foreach v of varlist a b c {
    capture noisily swilk `v'
    return list
    capture noisily swilk `v', noties
    return list
}
display "=== ties in few observations"
foreach v of varlist d e f g h k {
    capture noisily swilk `v'
    display _rc
    return list
}
display "=== too few observations, constant"
capture noisily swilk a if _n <= 2
return list
display _rc
generate one = 1
capture noisily swilk a one b
display _rc
return list

display "=== mi impute: ologit, mlogit and the conditional models"
clear
set seed 2014
set obs 200
generate x = runiform()
generate o = floor(3*runiform()) + 1
generate n = floor(3*runiform()) + 1
generate y = x + (runiform() < .5)
generate b = runiform() < .5
replace o = . in 1/10
replace n = . in 5/34
replace b = . in 20/39
mi set flong
mi register imputed o n b
mi impute mlogit n = x y, add(2) rseed(1)
describe o n b
mi impute chained (mlogit) n (logit) b (ologit) o = x y, replace rseed(1)
describe o n b
display "=== mi estimate after logit, with post, and with a factor variable"
mi estimate: logit b x
ereturn list
mi estimate, post: regress y x i.o
ereturn list
capture noisily mi impute regress y = x, replace
display "=== monotone"
clear
set obs 100
set seed 3
generate x = runiform()
generate o = floor(3*runiform()) + 1
generate b = runiform() < .5
generate z = x + runiform()
replace o = . in 1/10
replace b = . in 1/20
replace z = . in 1/30
mi set flong
mi register imputed o b z
mi impute monotone (ologit) o (logit) b (regress) z = x, add(2) rseed(1)
describe o b z
mi estimate: ologit o x
ereturn list
display "=== date shown by describe after mi extract"
preserve
mi xeq 1: count
mi extract 1, clear
describe, short
restore
preserve
mi passive: generate z2 = z^2
mi extract 1, clear
describe, short
restore
preserve
mi estimate: regress z x
mi extract 0, clear
describe, short
restore
mi extract 1, clear
describe, short
