* Phase 47: estat archlm, bgodfrey and durbinalt ([R] regress postestimation time series).
* Data generated here.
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

gen u = e in 1
quietly replace u = .6 * u[_n-1] + e in 2/l
gen z = 5 + x1 + u
quietly regress z x1
tt estat archlm
tt estat bgodfrey
tt estat durbinalt
quietly tsset t
regress z x1
tt estat archlm
return list
tt estat archlm, lags(1 2 3)
return list
matrix list r(arch)
matrix list r(df)
matrix list r(p)
tt estat archlm, lags(1/12)
tt estat bgodfrey
return list
matrix list r(chi2)
tt estat bgodfrey, lags(1/3) small
return list
matrix list r(F)
matrix list r(df_r)
tt estat bgodfrey, lags(2) nomiss0
return list
tt estat bgodfrey, lags(1/2) nomiss0 small
tt estat durbinalt
return list
matrix list r(chi2)
tt estat durbinalt, lags(1/3) small
return list
tt estat durbinalt, lags(1/2) robust
return list
tt estat durbinalt, lags(1/2) robust small
tt estat durbinalt, lags(1/2) nomiss0
tt estat durbinalt, lags(1/2) nomiss0 robust
tt estat bgodfrey, lags(0)
tt estat bgodfrey, lags(1.5)
tt estat bgodfrey, lags(3 1)
tt estat bgodfrey, lags(80)
tt estat archlm, lags(80)
tt estat bgodfrey, foo
tt estat bgodfrey x1
tt estat bgodfrey, robust
tt estat archlm, small

display "=== other models"
quietly regress z x1 L.z i.g
tt estat bgodfrey, lags(1/2)
tt estat durbinalt, lags(1/2) small
tt estat archlm, lags(1/2)
quietly regress z x1, noconstant
tt estat bgodfrey, lags(1/2) small
return list
tt estat durbinalt, lags(1/2) small
tt estat archlm, lags(1/2)
foreach w in aw fw pw {
  display "---- `w'"
  quietly regress z x1 [`w'=w]
  tt estat bgodfrey
  tt estat durbinalt
  tt estat archlm
}
quietly regress z x1, vce(robust)
tt estat archlm
tt estat archlm, force
tt estat bgodfrey
tt estat durbinalt
tt estat durbinalt, force
quietly regress z x1, vce(cluster g)
tt estat archlm, force
tt estat bgodfrey
tt estat durbinalt, force
quietly regress z x1, vce(hc3)
tt estat archlm
tt estat bgodfrey
tt estat durbinalt
quietly newey z x1, lag(2)
tt estat durbinalt
tt estat durbinalt, force
tt estat bgodfrey
tt estat archlm

display "=== gaps and panels"
quietly regress z x1 if t != 20 & t != 40
tt estat bgodfrey, lags(1/2)
return list
tt estat durbinalt, lags(1/2)
tt estat archlm, lags(1/2)
tt estat bgodfrey, lags(1/2) nomiss0
gen pan = 1 + (t > 30)
quietly tsset pan t
quietly regress z x1
tt estat bgodfrey
tt estat durbinalt
tt estat archlm
quietly regress z x1 if pan == 1
tt estat bgodfrey
tt estat durbinalt
tt estat archlm
