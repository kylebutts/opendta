{smcl}
{title:Title}

{p2colset 5 18 20 2}{...}
{p2col :{cmd:cls} {hline 2}}Clear the Results window{p_end}
{p2colreset}{...}

{title:Syntax}

{p 8 16 2}{cmd:cls}{p_end}

{title:Description}

{pstd}
{cmd:cls} clears the Results window, causing all text to be removed. This operation cannot be
undone. In the graphical interface, {cmd:Edit > Clear Results} ({cmd:Ctrl+L}) does the same.
Open log files and command logs are not affected.
{p_end}

{pstd}
In the console, {cmd:cls} clears the terminal ({cmd:Ctrl+L}). In batch mode there is no window
or terminal, so it does nothing.
{p_end}

{title:Examples}

{phang2}{cmd:. cls}{p_end}
