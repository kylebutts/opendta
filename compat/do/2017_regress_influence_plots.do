* Phase 47: predict after regress (dfbeta(), dfits, covratio, welsch, pr(), e(), ystar()), dfbeta and
* the diagnostic plots ([R] regress postestimation). Data generated here.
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

display "=== predict"
quietly regress y x1 x2 i.g if _n < 50
foreach p in xb residuals score stdp stdf stdr hat leverage rstandard rstudent cooksd {
  tt predict q_`p', `p'
}
describe q_*
tt predict p1, dfbeta(x1)
tt predict p1, dfbeta(x1)
tt predict p2, dfbeta(2.g)
tt predict p3, dfbeta(1.g)
tt predict p4, dfits
tt predict p5, covratio
tt predict p6, welsch
tt predict p7, pr(10,20)
tt predict p8, pr(lo,hi)
tt predict p9, pr(.,20)
tt predict p10, pr(10,.)
tt predict p11, pr(20,10)
tt predict p12, e(10,20)
tt predict p13, e(lo,hi)
tt predict p14, e(.,20)
tt predict p15, ystar(10,20)
tt predict p16, ystar(lo,hi)
tt predict p17, ystar(.,20)
tt predict p18, ystar(10.5,1e3)
tt predict byte p19, pr(-5,20)
describe p*
format p1-p18 %9.4f
list p1-p9 in 1/12, noobs
list p10-p18 in 1/12, noobs
tt predict r1, dfbeta(e)
tt predict r1, dfbeta(nosuch)
tt predict r1, dfbeta(x1 x2)
tt predict r1, dfbeta(_cons)
tt predict r1, dfbeta(g)
tt predict r1, pr(10)
tt predict r1, pr(10,20,30)
tt predict r1, pr(nosuch,20)
tt predict r1, pr
tt predict r1, e(10,20) pr(10,20)
tt predict r1, dfits welsch
tt predict r1 if _n < 20, dfits
tt predict r2 if _n > 45, pr(10,20)
tt predict r3, dfb(x1)
tt predict r4, dfi
tt predict r5, cov
tt predict r6, w
tt predict r7, ys(1,2)
tt predict r8, df(x1)

display "=== dfbeta"
tt dfbeta x2 x1
tt dfbeta x1, stub(db)
tt dfbeta x1, stub(db)
tt dfbeta i.g
tt dfbeta 2.g
tt dfbeta g
tt dfbeta e
tt dfbeta nosuch
tt dfbeta, stub(1x)
describe _dfbeta_1 _dfbeta_3 db1
drop _dfbeta_1
tt dfbeta x1
drop _dfbeta_*
quietly regress y c.x1##i.g x2 f
tt dfbeta
drop _dfbeta_*

display "=== noconstant, weights and other standard errors"
quietly regress y x1 x2, noconstant
tt predict s1, dfbeta(x1)
tt predict s2, dfits
tt predict s3, covratio
tt predict s4, welsch
tt predict s5, pr(10,20)
tt dfbeta x1
summarize s*, format
foreach o in "[aw=w]" "[fw=w]" "[pw=w]" ", vce(robust)" ", vce(cluster g)" ", vce(hc3)" {
  display `"---- `o'"'
  quietly regress y x1 x2 `o'
  tt dfbeta x1
  foreach p in stdp stdf stdr hat leverage rstandard rstudent cooksd dfbeta(x1) dfits covratio welsch pr(10,20) e(10,20) ystar(10,20) {
    capture drop zz
    display "-- `p'"
    tt predict zz, `p'
    capture summarize zz
    if _rc == 0 display r(N) " " %9.4f r(mean) " " %9.4f r(min) " " %9.4f r(max)
  }
}

display "=== plots"
quietly regress y x1 x2 i.g
foreach c in "avplot x1" "avplot e" "avplot 2.g" {
  tt `c'
  return list
}
foreach c in "avplot i.g" "avplot nosuch" "avplot x1 x2" "avplot" "avplots" "cprplot x1" "cprplot x1, lowess" "cprplot x1, mspline msopts(bands(5))" "cprplot e" "cprplot 2.g" "cprplot x1 x2" "cprplot" "cprplot nosuch" "acprplot x1" "acprplot x1, lowess lsopts(bwidth(.5))" "acprplot e" "lvr2plot" "lvr2plot x1" "rvfplot" "rvpplot x1" "rvpplot e" {
  display "-- `c'"
  tt `c'
}
quietly regress y x1 x2, noconstant
foreach c in "avplot x1" "avplots" "cprplot x1" "acprplot x1" "lvr2plot" "rvfplot" "rvpplot x1" {
  tt `c'
}
quietly regress y x1 x2 [fw=w]
tt avplot x1
return list
tt avplot e
return list
quietly regress y x1 x2, vce(robust)
tt avplot x1
return list
tt avplot e
return list
tt lvr2plot
quietly regress y x1 x2, vce(hc3)
tt lvr2plot
quietly logit f x1 x2
foreach c in "dfbeta" "avplot x1" "avplots" "cprplot x1" "acprplot x1" "lvr2plot" "rvfplot" "rvpplot x1" "predict q, dfbeta(x1)" {
  tt `c'
}
