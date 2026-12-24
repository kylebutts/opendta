* Phase 47: estat hettest, szroeter, imtest, esize and vif after regress and anova
* ([R] regress postestimation). Data generated here.
version 14
clear
set seed 2015
set obs 60
gen id = _n
gen t = _n
gen x1 = round(10 * runiform(), .1)
gen x2 = round(5 * runiform() + .3 * x1, .1)
gen g = 1 + mod(_n * 7, 3)
gen f = mod(int(_n / 2), 2)
gen e = round((1 + .3 * x1) * invnormal(runiform()), .01)
gen y = 10 + 2 * x1 - x2 + 1.5 * (g == 2) - 2 * (g == 3) + f + e
label variable x1 "First predictor"
label variable y "Outcome"
gen lo = 15 if mod(_n, 5) != 0
gen hi = 25 if mod(_n, 7) != 0
gen w = 1 + mod(_n, 4)
replace y = . in 58
replace x2 = . in 59
capture program drop tt
program tt
  capture noisily `0'
  display "rc=" _rc
end

display "=== hettest"
quietly regress y x1 x2 i.g if _n <= 57
estat hettest
return list
estat hettest, iid
return list
estat hettest, fstat
return list
estat hettest x1 x2
estat hettest x1, rhs
estat hettest, rhs
return list
estat hettest, rhs fstat
estat hettest, rhs mtest
return list
matrix list r(mtest)
estat hettest, mtest
estat hettest i.g, mtest
estat hettest x1 x2, mtest(bonf)
return list
matrix list r(mtest)
estat hettest, rhs mtest(holm)
matrix list r(mtest)
estat hettest, rhs mtest(sidak)
matrix list r(mtest)
tt estat hettest, rhs mtest(foo)
tt estat hettest, rhs mtest iid
tt estat hettest, rhs mtest fstat
tt estat hettest, normal iid

display "=== szroeter"
estat szroeter x1
return list
matrix list r(mtest)
estat szroeter, rhs
return list
matrix list r(mtest)
estat szroeter x1 x2, mtest(holm)
return list
estat szroeter x2 t, rhs mtest(bonf)
matrix list r(mtest)
tt estat szroeter
tt estat szroeter lo x1
tt estat hettest lo x1

display "=== imtest"
estat imtest
display %9.4f r(chi2_h) %9.4f r(chi2_s) %9.4f r(chi2_k) %9.4f r(chi2_t) r(df_h) r(df_s) r(df_k) r(df_t)
estat imtest, white
display %9.4f r(chi2) r(df) %9.4f r(p)
tt estat imtest x1

display "=== esize"
estat esize
return list
matrix list r(esize)
estat esize, omega
estat esize, level(90)
tt estat esize, level(5)
tt estat esize x1

display "=== factor variables and interactions"
regress y c.x1##i.g x2 f
estat esize
matrix list r(esize)
estat hettest, rhs mtest(bonf)
estat szroeter, rhs mtest(holm)
estat imtest
estat vif
return list
estat vif, uncentered
quietly regress y i.g##i.f x2
estat esize
estat esize, omega level(90)
estat vif
quietly regress y c.x1##c.x2
estat esize
estat vif
return list
estat hettest, rhs mtest
quietly regress y i.f
estat hettest, rhs mtest
estat esize
matrix list r(esize)

display "=== value labels and long names"
label define gl 1 "Low" 2 "A rather long label" 3 "High"
label values g gl
gen group_long = g
label values group_long gl
gen longvariable_name1 = x1
gen verylongfactorname = f
quietly regress y x1 i.g#i.f
estat hettest, rhs mtest(bonf)
estat vif
estat esize
quietly regress y i.g x2
estat hettest, rhs mtest
quietly regress y c.longvariable_name1##i.group_long x2 i.verylongfactorname
estat vif
estat esize
estat hettest, rhs mtest
label values group_long
quietly regress y i.group_long##i.verylongfactorname x2
estat szroeter, rhs
estat esize
label values g

display "=== omitted variable"
gen x3 = 2 * x1
regress y x1 x3 x2
estat hettest, rhs mtest
matrix list r(mtest)
estat szroeter, rhs
matrix list r(mtest)
estat esize
matrix list r(esize)
quietly regress y x1 x3 x2 t
estat vif

display "=== constant only"
quietly regress y
tt estat vif
tt estat esize
matrix list r(esize)
tt estat hettest
tt estat hettest, rhs
tt estat szroeter, rhs
tt estat imtest

display "=== time-series operators"
quietly tsset t
quietly regress y L.x1 D.x2 x1
estat vif
estat hettest, rhs
estat hettest, rhs mtest
estat esize
matrix list r(esize)

display "=== after anova"
quietly anova y g f g#f c.x1 if _n <= 50
estat esize
matrix list r(esize)
estat esize, omega
estat hettest
estat hettest, rhs mtest
estat szroeter x1
estat imtest
estat vif
estat ovtest

display "=== without a constant"
quietly regress y x1 x2, noconstant
tt estat hettest
tt estat hettest x1, iid
tt estat szroeter x1
tt estat imtest, white
tt estat esize
tt estat vif, uncentered
tt estat ovtest

display "=== weights and other standard errors"
foreach o in "[aw=w]" "[fw=w]" "[pw=w]" ", vce(robust)" ", vce(cluster g)" ", vce(hc3)" {
  display `"---- `o'"'
  quietly regress y x1 x2 `o'
  tt estat hettest
  tt estat hettest, rhs mtest
  tt estat szroeter x1
  tt estat imtest
  tt estat esize
  tt estat vif
  tt estat ovtest
}

display "=== other estimators"
quietly logit f x1 x2
foreach c in "hettest" "szroeter x1" "imtest" "esize" "archlm" "bgodfrey" "durbinalt" {
  tt estat `c'
}
quietly svyset _n [pw=w]
quietly svy: regress y x1 x2
foreach c in "hettest" "szroeter x1" "imtest" "esize" "vif" {
  tt estat `c'
}
