* Phase 45: svy brr with Hadamard matrices of the orders that are not powers of 2 (issue #137)
clear
set obs 240
gen estrato = ceil(_n/20)
gen upa = ceil(_n/10)
gen peso = 50 + mod(_n, 7)*10
gen x = mod(_n*7, 11)
gen y = 10 + .5*x + mod(_n*_n, 13) + mod(upa, 5)
svyset upa [pweight=peso], strata(estrato) vce(brr)
* order 12, Paley construction with the squares modulo 11 (1, 3, 4, 5 and 9)
matrix h12 = J(12, 12, 1)
forvalues i = 2/12 {
    forvalues j = 2/12 {
        local d = mod(`j' - `i', 11)
        matrix h12[`i', `j'] = cond(inlist(`d', 1, 3, 4, 5, 9), 1, -1)
    }
}
matrix hh = h12'*h12
matrix list h12
matrix list hh
svy, hadamard(h12): mean y
ereturn list
svy, hadamard(h12) mse: mean y
svy, hadamard(h12) fay(.5): mean y
svy, hadamard(h12): regress y x
* fewer columns than strata, not a Hadamard matrix, unknown matrix
matrix h4 = (1, 1, 1, 1 \ 1, -1, 1, -1 \ 1, 1, -1, -1 \ 1, -1, -1, 1)
capture noisily svy, hadamard(h4): mean y
display _rc
matrix bad = h12
matrix bad[2, 2] = -bad[2, 2]
capture noisily svy, hadamard(bad): mean y
display _rc
matrix ones = J(12, 12, 1)
capture noisily svy, hadamard(ones): mean y
display _rc
matrix two = 2*h12
capture noisily svy, hadamard(two): mean y
display _rc
matrix rect = h12[1..12, 1..11]
capture noisily svy, hadamard(rect): mean y
display _rc
capture noisily svy, hadamard(nosuch): mean y
display _rc
* order 20 for the 12 strata: more replicates than strata; squares modulo 19
matrix h20 = J(20, 20, 1)
forvalues i = 2/20 {
    forvalues j = 2/20 {
        local d = mod(`j' - `i', 19)
        matrix h20[`i', `j'] = cond(inlist(`d', 1, 4, 5, 6, 7, 9, 11, 16, 17), 1, -1)
    }
}
svy, hadamard(h20): mean y
display e(N_reps) " " e(df_r)
* three PSUs in a stratum
replace upa = 100 + mod(_n, 3) in 1/20
capture noisily svy, hadamard(h12): mean y
display _rc
