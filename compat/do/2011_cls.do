* cls clears the Results window; the manual does not say what appears in a log.
version 14
set more off
display "before cls"
cls
display "after cls"
capture noisily cls extra
display _rc
capture noisily cls, extra
display _rc
