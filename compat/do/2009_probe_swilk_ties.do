* Probe: what compat 0801 does not settle about swilk (noties, ties in both tails, few
* observations, a constant variable) and the r() results of the old syntax of cii.
version 14
set more off
clear
set obs 40
generate x = floor((_n - 1)/4)
generate y = mod(_n*7, 11) + (_n > 30)*mod(_n, 5)
generate zero = max(0, _n - 25)
generate one = 1

display "=== swilk with ties"
capture noisily swilk x
return list
capture noisily swilk x, noties
return list
capture noisily swilk y
return list
capture noisily swilk zero
return list
capture noisily swilk zero, noties
return list

display "=== few observations"
capture noisily swilk y if _n <= 11
return list
capture noisily swilk y if _n <= 6
return list
capture noisily swilk y if _n <= 5
return list
capture noisily swilk y if _n <= 4
return list
capture noisily swilk y if _n <= 3
return list
capture noisily swilk x if inrange(_n, 3, 6)
return list
generate low = cond(_n <= 2, 1, _n)
capture noisily swilk low if _n <= 4
return list
capture noisily swilk one
return list

display "=== cii, old syntax"
capture noisily cii 100 30
return list
capture noisily cii 50 7, poisson
return list
