* Probe: issues 128 (regress with an exact fit), 129 (equation names in e(b) of mixed) and
* 130 (confirm). Everything the manual does not settle runs under capture noisily.
version 14
set more off
clear
set obs 5
generate x = _n
generate str5 s = "a"
generate byte b1 = 1
matrix A = (1, 2)
scalar sc = 1

display "=== confirm variable"
foreach c in "variable x" "variable x s" "variable nosuch" "variable b" "variable b, exact" "variable b1, exact" "numeric variable x" "numeric variable s" "numeric variable x s" "string variable s" "string variable x" "str5 variable s" "str4 variable s" "byte variable b1" "byte variable x" "new variable z" "new variable x" "new variable 1z" "variable" "new variable" {
    display "--- `c'"
    capture noisily confirm `c'
    display _rc
}

display "=== confirm, the other forms"
foreach c in "existence a" "existence" "matrix A" "matrix B" "scalar sc" "scalar nosuch" "format %9.2f" "format 9.2f" "numeric format %9.2f" "numeric format %td" "numeric format %9s" "string format %9s" "string format %9.2f" "date format %td" "date format %9.2f" "names a b" "names 1a" "nonsense x" {
    display "--- `c'"
    capture noisily confirm `c'
    display _rc
}

display "=== regress with an exact fit"
clear
set obs 5
generate double x = _n
generate double y = 2*x + 1
generate double one = 1
capture noisily regress y x
ereturn list
capture noisily test x
return list
capture noisily regress y x, vce(robust)
capture noisily regress one x
ereturn list

display "=== equation names of mixed"
clear
set obs 600
set seed 12
generate a = ceil(_n/60)
generate b = ceil(_n/12)
generate x = round(invnormal(runiform()), .01)
generate w = round(invnormal(runiform()), .01)
generate ua = 0
generate va = 0
generate ub = 0
forvalues i = 1/10 {
    quietly replace ua = round(invnormal((`i' - .5)/10), .01) if a == `i'
    quietly replace va = round(.8*invnormal((mod(3*`i', 10) + .5)/10), .01) if a == `i'
}
forvalues i = 1/50 {
    quietly replace ub = round(.7*invnormal((mod(7*`i', 50) + .5)/50), .01) if b == `i'
}
generate y = 1 + (.5 + va)*x + ua + ub + round(invnormal(runiform()), .01)
quietly mixed y x || a:
local n : colfullnames e(b)
display "`n'"
display exp(_b[lns1_1_1:_cons]) > 0
capture noisily display _b[lns9_9_9:_cons]
quietly mixed y x || a: x
local n : colfullnames e(b)
display "`n'"
quietly mixed y x || a: x, covariance(unstructured)
local n : colfullnames e(b)
display "`n'"
quietly mixed y x || a: x, covariance(exchangeable)
local n : colfullnames e(b)
display "`n'"
quietly mixed y x || a: || b:
local n : colfullnames e(b)
display "`n'"
quietly mixed y x || a: || a: x, noconstant
local n : colfullnames e(b)
display "`n'"
