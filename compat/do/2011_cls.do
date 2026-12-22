* cls clears the Results window; the manual does not say what appears in a log.
version 14
set more off
log using odta_2011, text replace
display "before cls"
cls
display "after cls"
log close
capture noisily cls extra
display _rc
