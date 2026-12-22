"""Commands of the interface windows: doedit and cls."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..core.errors import StataError
from ..lang.words import strip_outer_quotes
from .registry import command

if TYPE_CHECKING:
    from ..session import Session


@command("doedit", "doed")
def cmd_doedit(s: "Session", args: str) -> None:
    """Opens the Do-file Editor (without the interface it does nothing, as Stata in
    console mode)."""
    hook = s.ui_hooks.get("doedit")
    if hook is not None:
        hook(strip_outer_quotes(args.strip()))


@command("cls")
def cmd_cls(s: "Session", args: str) -> None:
    """Clears the Results window ([R] cls). Without the interface (console or batch mode)
    there is no Results window, so it does nothing; open logs keep their text. VERIFY: the
    effect in a log, which the manual does not describe."""
    if args.strip():
        raise StataError(198, "invalid syntax")
    s.output.clear()
