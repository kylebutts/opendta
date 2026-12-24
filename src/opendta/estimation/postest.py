"""Postestimation: replay, predict, test, testparm, lincom and estimates
([R] predict, [R] test, [R] testparm, [R] lincom, [R] estimates)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import numpy as np

from ..core import missing as M
from ..core.errors import StataError
from ..core.formats import format_value
from ..core.stats import chi2_tail as _chi2_tail
from ..lang.syntax import match_options, parse_standard
from ..lazy import lazy
from . import fvars
from .results import CoefRow, Estimates, coef_table, current, g9

# imported on first use (start-up time; see opendta/lazy.py)
st = lazy("scipy.stats")

if TYPE_CHECKING:
    from ..session import Session

SYS = M.SYSMISS


def replay(s: "Session", cmd: str, args: str) -> None:
    est = current(s)
    if est.cmd != cmd or getattr(est, "mi", None):      # after mi estimate, only mi estimate redisplays
        raise StataError(301, "last estimates not found")
    o = match_options(args.lstrip(", "), {"level": 1, "noheader": 6, "notable": 5}) \
        if args.strip(" ,") else {}
    lev = float(o["level"]) if o.get("level") else None
    _display(s, est, level=lev, header=not o.get("noheader"), table=not o.get("notable"))


def _display(s: "Session", est: Estimates, **kw) -> None:
    if getattr(est, "boot", None) is not None:
        from .bootstrap import display
        display(s, est, **kw)
    elif est.cmd == "regress":
        from .regress import display_regress
        display_regress(s, est, **kw)
    else:
        disp = getattr(est, "display", None)
        if disp is None:
            raise StataError(301, "last estimates not found")
        disp(s, est, **kw)


# ---------------------------------------------------------------------------
# design matrix for predict (all observations)
# ---------------------------------------------------------------------------

def _columns(s: "Session", est: Estimates):
    """Yields (index in e(b), column) for all observations, without building X."""
    ds = s.data
    n = ds.nobs
    for j, c in enumerate(est.cols):
        if c.values is None:
            continue
        t = est.terms[c.term]
        y = np.ones(n)
        k = 0
        for comp in t.comps:
            x = fvars.comp_values(ds, comp)
            if comp.factor:
                y = y * (x == c.cell[k])
                k += 1
            else:
                y = y * np.where(x < SYS, x, 0.0)
        yield j, y
    if est.constant:
        yield len(est.cols), np.ones(n)


def design_all(s: "Session", est: Estimates) -> tuple[np.ndarray, np.ndarray]:
    """X for all observations (in e(b) order) and the non-missing mask."""
    ds = s.data
    n = ds.nobs
    with fvars.caching():
        ok = ~fvars.term_missing(ds, est.terms)
        k = len(est.b)
        X = np.zeros((n, k))
        for j, col in _columns(s, est):
            X[:, j] = col
    return X, ok


def xb_all(s: "Session", est: Estimates) -> tuple[np.ndarray, np.ndarray]:
    """xb for all observations, accumulated column by column (without keeping X)."""
    ds = s.data
    with fvars.caching():
        ok = ~fvars.term_missing(ds, est.terms)
        xb = np.zeros(ds.nobs)
        for j, col in _columns(s, est):
            if est.b[j] != 0:
                xb += est.b[j] * col
    return xb, ok


# ---------------------------------------------------------------------------
# predict
# ---------------------------------------------------------------------------

_PRED_OPTS = {"xb": 2, "residuals": 1, "stdp": 4, "stdf": 4, "stdr": 4, "hat": 3, "leverage": 3,
              "rstandard": 3, "rstudent": 4, "cooksd": 4, "pr": 2, "p": 1, "n": 1, "ir": 2,
              "score": 5, "equation": 2, "nooffset": 5, "scores": 5}


# regress and anova: abbreviations and labels of the new variable (compat 2017)
_REGRESS_OPTS = {"xb": 2, "residuals": 1, "score": 2, "stdp": 4, "stdf": 4, "stdr": 4, "hat": 1, "leverage": 1,
                 "rstandard": 3, "rstudent": 4, "cooksd": 1, "covratio": 3, "dfbeta": 3, "dfits": 3,
                 "welsch": 1, "pr": 2, "e": 1, "ystar": 2}
_REGRESS_LABELS = {"": "Linear prediction", "xb": "Linear prediction", "residuals": "Residuals",
                   "score": "Residuals", "stdp": "S.E. of the prediction", "stdf": "S.E. of the forecast",
                   "stdr": "S.E. of the residual", "hat": "Leverage", "leverage": "Leverage",
                   "rstandard": "Standardized residuals", "rstudent": "Studentized residuals",
                   "cooksd": "Cook's D", "covratio": "Covratio", "dfits": "Dfits", "welsch": "Welsch distance"}


def cmd_predict(s: "Session", args: str) -> None:
    est = current(s)
    from ..commands._util import touse
    if est.cmd in ("regress", "anova") and getattr(est, "predict", None) is None:
        _predict_after_regress(s, est, args)
        return
    p = parse_standard(args)
    extra = getattr(est, "predict_opts", {}) or {}
    o = match_options(p.options, {**_PRED_OPTS, **extra}) if p.options.strip() else {}
    words = p.varlist.split()
    if not words:
        raise StataError(100, "varlist required")
    vtype = "float"
    if words[0] in ("byte", "int", "long", "float", "double"):
        vtype = words.pop(0)
    stats = [k for k in ("xb", "residuals", "stdp", "stdf", "stdr", "hat", "leverage", "rstandard",
                         "rstudent", "cooksd", "pr", "p", "n", "ir") if o.get(k)]
    stats += [k for k in extra if o.get(k) and k not in stats and k not in ("partial", "conditional")]
    if "time" in stats and len(stats) > 1:
        stats.remove("time")      # "median time", "mean time" (streg)
    est._partial = bool(o.get("partial"))
    est._pred_opts = o
    if len(stats) > 1:
        raise StataError(198, "only one statistic may be specified")   # VERIFY
    multi = (getattr(est, "predict_multi", None) or {}).get(stats[0] if stats else "")
    if multi is not None:
        # statistics with one new variable per item (mixed: reffects)
        nreq, fn, *msg = multi(s, est)
        if len(words) < nreq:
            raise StataError(102, msg[0] if msg else
                             f"too few variables specified\nyou must specify {nreq} new variable(s)")
        if len(words) > nreq:
            raise StataError(103, "too many variables specified")
        ds = s.data
        for name in words:
            if ds.has(name):
                raise StataError(110, f"variable {name} already defined")
        mask = touse(s, p)
        from ..core.dataset import Variable
        for name, values in zip(words, fn(mask)):
            values = np.where(mask & (values < SYS) & np.isfinite(values), values, SYS)
            var = Variable(name, vtype, np.full(ds.nobs, SYS))
            var.data = values
            ds.add(var)
            nmiss = int(np.sum(var.data >= SYS))
            if nmiss:
                s.output.write(f"({nmiss:,} missing value{'s' if nmiss != 1 else ''} generated)\n", "text")
        s.notify_state()
        return
    if len(words) != 1:
        raise StataError(103, "too many variables specified")
    name = words[0]
    ds = s.data
    if ds.has(name):
        raise StataError(110, f"variable {name} already defined")
    mask = touse(s, p)
    out = s.output
    pred = getattr(est, "predict", None) or _predict_regress
    values, note = pred(s, est, stats[0] if stats else "", mask)
    if note:
        out.write(note + "\n", "text")
    values = np.where(mask & (values < SYS) & np.isfinite(values), values, SYS)
    from ..core.dataset import Variable
    var = Variable(name, vtype, np.full(ds.nobs, SYS))
    var.data = values
    ds.add(var)
    nmiss = int(np.sum(var.data >= SYS))
    if nmiss:
        out.write(f"({nmiss:,} missing value{'s' if nmiss != 1 else ''} generated)\n", "text")
    s.notify_state()


def _predict_after_regress(s: "Session", est: Estimates, args: str) -> None:
    """predict after regress and anova ([R] regress postestimation; compat 2017)."""
    from ..commands._util import touse
    from ..core.dataset import Variable
    from . import regpost
    p = parse_standard(args)
    o = match_options(p.options, _REGRESS_OPTS) if p.options.strip() else {}
    words = p.varlist.split()
    if not words:
        raise StataError(100, "varlist required")
    vtype = words.pop(0) if words[0] in ("byte", "int", "long", "float", "double") else "float"
    if len(words) != 1:
        raise StataError(103, "too many variables specified")
    name = words[0]
    ds = s.data
    if ds.has(name):
        raise StataError(110, f"variable {name} already defined")
    stat = next(iter(o), "")
    arg = o.get(stat)
    limits = stat in ("pr", "e", "ystar")
    if limits or stat == "dfbeta":
        if not isinstance(arg, str):
            raise StataError(198, f"option {stat} not allowed")
    if len(o) > 1:
        raise StataError(198, "invalid syntax")
    shown = stat + "()" if isinstance(arg, str) else stat
    if stat not in ("", "xb", "residuals", "score", "stdp"):
        err = regpost.not_after(s, est, shown)
        hc = regpost.vce_kind(s, est) == "hc"
        if err and not (limits and (hc or regpost.vce_kind(s, est) == "bootstrap")):
            raise StataError(198, f"option {stat} not allowed") if hc and stat in ("stdf", "stdr", "rstandard",
                                                                                   "rstudent", "cooksd") else err
    weighted = getattr(est, "wexp", "")
    if weighted and stat == "dfbeta":
        raise StataError(398, "not possible after weighted regression")
    if weighted and est.wtype != "fweight" and stat in ("stdf", "stdr", "rstandard", "rstudent", "cooksd",
                                                        "dfits", "welsch"):
        raise StataError(135, "not possible with weighted data")
    j = 0
    if stat == "dfbeta":
        if len(fvars._split_tokens(arg)) > 1:
            raise StataError(103, "invalid dfbeta() option;\ntoo many variables specified")
        j = regpost.dfbeta_columns(s, est, arg)[0]
        label = f"Dfbeta {est.cols[j].name}"
    elif limits:
        a, b, label = _limits(s, stat, arg, est.depvar)
        values = _limit_values(s, est, stat, a, b)
    else:
        label = _REGRESS_LABELS[stat]
        if not stat:
            s.output.write("(option xb assumed; fitted values)\n", "text")
    if not limits:
        values = predict_values(s, est, stat, j)
    values = np.where(touse(s, p) & (values < SYS) & np.isfinite(values), values, SYS)
    var = Variable(name, vtype, np.full(ds.nobs, SYS), label=label)
    var.data = values
    ds.add(var)
    nmiss = int(np.sum(var.data >= SYS))
    if nmiss:
        s.output.write(f"({nmiss:,} missing value{'s' if nmiss != 1 else ''} generated)\n", "text")
    s.notify_state()


def _limits(s: "Session", stat: str, arg: str, y: str) -> tuple[np.ndarray, np.ndarray, str]:
    """The limits of pr(a,b), e(a,b) and ystar(a,b), numbers or variables, and the label. A missing
    limit is open."""
    parts = [x.strip() for x in arg.split(",")]
    if len(parts) != 2 or not all(parts) or any(" " in x for x in parts):
        raise StataError(198, "invalid syntax")
    lims = []
    for x, open_ in zip(parts, (-np.inf, np.inf)):
        try:
            v = np.full(s.data.nobs, SYS if x == "." else float(x))
        except ValueError:
            bad = re.search(r"[^\w.]", x)
            if bad:
                raise StataError(198, f"{bad.group()} invalid name") from None
            from ..core.varlist import resolve_name
            v = s.data.get(resolve_name(s.data, x)).data.astype(float)
        lims.append(np.where(v < SYS, v, open_))
    lo, hi = parts
    form = {"pr": "Pr({})", "e": f"E({y}|{{}})", "ystar": f"E({y}*|{{}})"}[stat]
    # VERIFY: the label when both limits are missing
    cond = f"{y}<{hi}" if lo == "." and hi != "." else f"{y}>{lo}" if hi == "." and lo != "." else f"{lo}<{y}<{hi}"
    return lims[0], lims[1], form.format(cond)


def _limit_values(s: "Session", est: Estimates, stat: str, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    from ..core.regdiag import interval_predictions
    xb, ok = xb_all(s, est)
    val = interval_predictions(xb, float(est.extra["rmse"]), a, b)[stat]
    if stat == "pr":            # no limits: 1, even where xb is missing (compat 2017)
        return np.where(np.isinf(a) & np.isinf(b), 1.0, np.where(ok, val, SYS))
    return np.where(ok, val, SYS)


def predict_values(s: "Session", est: Estimates, stat: str, j: int = 0) -> np.ndarray:
    """A statistic of predict after regress, for all observations; j is the coefficient of dfbeta."""
    from ..core import regdiag
    if stat not in _REGRESS_LABELS and stat != "dfbeta":
        raise StataError(198, f"option {stat} not allowed")
    xb, ok = xb_all(s, est)
    xb = np.where(ok, xb, SYS)
    if stat in ("", "xb"):
        return xb
    yv = fvars.comp_values(s.data, est.depcomp)
    if stat in ("residuals", "score"):
        return np.where(ok & (yv < SYS), yv - xb, SYS)
    X, _ = design_all(s, est)
    sp = np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", X, est.V, X), 0))
    if stat == "stdp":
        return np.where(ok, sp, SYS)
    s2 = est.s2
    if stat == "stdf":
        return np.where(ok, np.sqrt(sp ** 2 + s2), SYS)
    # leverage: h = x (X'WX)^-1 x' = stdp^2 / s2
    h = np.where(ok, sp ** 2 / s2, SYS)
    if stat in ("hat", "leverage"):
        return h
    good = ok & (h < 1)
    if stat != "stdr":
        good = good & (yv < SYS)
    if stat in ("dfbeta", "dfits", "covratio", "welsch"):
        good = good & esample(s)
    out = np.full(len(xb), SYS)
    h, X = h[good], X[good]
    stdr = np.sqrt(np.maximum(s2 * (1 - h), 0))
    if stat == "stdr":
        out[good] = stdr
        return out
    dfr, k = est.extra["df_r"], int(est.extra["rank"])
    n = dfr + k
    with np.errstate(divide="ignore", invalid="ignore"):
        rstd = (yv[good] - xb[good]) / stdr
        rstu = rstd * np.sqrt((dfr - 1) / np.maximum(dfr - rstd ** 2, 1e-300))
        if stat == "rstandard":
            val = rstd
        elif stat == "rstudent":
            val = rstu
        elif stat == "cooksd":
            val = rstd ** 2 * h / (k * (1 - h))
        elif stat == "dfits":
            val = regdiag.dfits(rstu, h)
        elif stat == "welsch":
            val = regdiag.welsch(rstu, h, n)
        elif stat == "covratio":
            # without a constant, Stata counts one coefficient more (compat 2017)
            val = regdiag.covratio(rstd, h, n, k + (not est.constant))
        else:
            # the regression of x_j on the others has a constant even if the model does not
            others = np.delete(X, j, axis=1)
            if not est.constant:
                others = np.column_stack([others, np.ones(len(X))])
            val = regdiag.dfbeta(rstu, h, regdiag.ols(others, X[:, j])[1])
    out[good] = np.where(np.isfinite(val), val, SYS)
    return out


def _predict_regress(s: "Session", est: Estimates, stat: str, mask: np.ndarray):
    """The linear commands without a predict of their own."""
    return predict_values(s, est, stat), "" if stat else "(option xb assumed; fitted values)"


def esample(s: "Session") -> np.ndarray:
    m = s.data.esample
    if m is None or len(m) != s.data.nobs:
        return np.zeros(s.data.nobs, dtype=bool)
    return m


# ---------------------------------------------------------------------------
# linear constraints (test, lincom)
# ---------------------------------------------------------------------------

def _coef_index(est: Estimates, s: "Session", name: str, eq: str = "") -> int:
    """Index in e(b) of a name such as 'mpg', '2.rep78', '_cons', 'L.x'."""
    name = name.strip()
    names = est.names
    eqs = est.eqnames or [""] * len(names)
    if eq and eq not in eqs:
        raise StataError(303, f"equation [{eq}] not found")   # VERIFY the return code (compat 2004)

    def match(target: str) -> int | None:
        for i, n in enumerate(names):
            if (not eq or eqs[i] == eq) and _same(n, target):
                return i
        return None

    i = match(name)
    if i is not None:
        return i
    # variable abbreviation/name without operators
    try:
        from ..core.varlist import resolve_name
        full = resolve_name(s.data, name)
        i = match(full)
        if i is not None:
            return i
    except StataError:
        pass
    m = re.match(r"^(\d+)\.(\w+)$", name)
    if m:
        try:
            from ..core.varlist import resolve_name
            full = resolve_name(s.data, m.group(2))
            i = match(f"{m.group(1)}.{full}")
            if i is not None:
                return i
        except StataError:
            pass
    raise StataError(111, f"{name} not found")


def _strip_marks(n: str) -> str:
    out = []
    for p in n.split("#"):
        p = re.sub(r"^(\d+)(?:b|o|bn)+\.", r"\1.", p)
        p = re.sub(r"^(?:o|co)\.", lambda m: "c." if m.group(0) == "co." else "", p)
        out.append(p)
    if len(out) == 1 and out[0].startswith("c."):
        out[0] = out[0][2:]    # c.x and x name the same plain continuous coefficient
    return "#".join(out)


def _same(a: str, b: str) -> bool:
    return _strip_marks(a) == _strip_marks(b)


class _Lin:
    """Linear expression in the coefficients: {index: coefficient} + constant."""

    def __init__(self, s: "Session", est: Estimates, text: str):
        self.s, self.est = s, est
        self.toks = re.findall(r"_b\[[^\]]*\]|_coef\[[^\]]*\]|\[[^\]]*\]\s*_(?:b|coef)\[[^\]]*\]|"
                               r"\[[^\]]*\]\s*_?[\w.#]+|"
                               r"\d+[bno]*\.[A-Za-z_][\w.#]*|"
                               r"\d+\.\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?|\d+(?:[eE][-+]?\d+)?|"
                               r"[A-Za-z_][\w.#~]*|[-+*/()]", text)
        self.i = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else None

    def take(self):
        t = self.peek()
        self.i += 1
        return t

    def parse(self) -> tuple[dict, float]:
        r = self.sum()
        if self.peek() is not None:
            raise StataError(198, "invalid syntax")
        return r

    def sum(self):
        coef, const = self.prod()
        while self.peek() in ("+", "-"):
            op = self.take()
            c2, k2 = self.prod()
            sgn = 1 if op == "+" else -1
            for kk, v in c2.items():
                coef[kk] = coef.get(kk, 0) + sgn * v
            const += sgn * k2
        return coef, const

    def prod(self):
        coef, const = self.unary()
        while self.peek() in ("*", "/"):
            op = self.take()
            c2, k2 = self.unary()
            if op == "*":
                if not coef:
                    coef, const = {kk: v * const for kk, v in c2.items()}, const * k2
                elif not c2:
                    coef, const = {kk: v * k2 for kk, v in coef.items()}, const * k2
                else:
                    raise StataError(131, "not possible with test")   # VERIFY
            else:
                if c2:
                    raise StataError(131, "not possible with test")
                coef, const = {kk: v / k2 for kk, v in coef.items()}, const / k2
        return coef, const

    def unary(self):
        t = self.peek()
        if t == "-":
            self.take()
            c, k = self.unary()
            return {kk: -v for kk, v in c.items()}, -k
        if t == "+":
            self.take()
            return self.unary()
        return self.atom()

    def atom(self):
        t = self.take()
        if t is None:
            raise StataError(198, "invalid syntax")
        if t == "(":
            r = self.sum()
            if self.take() != ")":
                raise StataError(198, "invalid syntax")
            return r
        m = re.fullmatch(r"_(?:b|coef)\[([^\]]*)\]", t)
        if m:
            return self._coef(m.group(1)), 0.0
        m = re.fullmatch(r"\[([^\]]*)\]\s*_(?:b|coef)\[([^\]]*)\]", t)
        if m:
            return self._coef(m.group(2), m.group(1)), 0.0
        m = re.fullmatch(r"\[([^\]]*)\]\s*(\S+)", t)
        if m:
            return self._coef(m.group(2), m.group(1)), 0.0
        if re.fullmatch(r"\d+\.\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?|\d+(?:[eE][-+]?\d+)?", t):
            return {}, float(t)
        m = re.match(r"(i\w*)\.", t)
        if m:
            # lincom ib2.faixa: factor operators other than #. name no coefficient (compat 2004);
            # VERIFY the return code and i.x
            raise StataError(198, f"{m.group(1)}:  operator invalid")
        return self._coef(t), 0.0

    def _coef(self, name: str, eq: str = "") -> dict:
        if ":" in name and not eq:
            eq, name = name.split(":", 1)
        return {_coef_index(self.est, self.s, name, eq.strip()): 1.0}


def _constraint(s: "Session", est: Estimates, text: str) -> tuple[dict, float]:
    """'a = b' or 'a' (= 0) -> R (dict) and r, with R b = r."""
    if "=" in text:
        lhs, rhs = text.split("=", 1)
        c1, k1 = _Lin(s, est, lhs).parse()
        c2, k2 = _Lin(s, est, rhs).parse() if rhs.strip() else ({}, 0.0)
        coef = dict(c1)
        for k, v in c2.items():
            coef[k] = coef.get(k, 0) - v
        return coef, k2 - k1
    c1, k1 = _Lin(s, est, text).parse()
    return c1, -k1


def _ctext(est: Estimates, coef: dict, r: float) -> str:
    """' mpg - weight = 0' as Stata writes the constraint."""
    parts = []
    for k in sorted(coef):
        v = coef[k]
        if v == 0:
            continue
        nm = _strip_marks(est.names[k]) if not est.names[k].startswith("o.") else est.names[k]
        if est.eqnames and any(e not in ("", "_") for e in est.eqnames):
            nm = f"[{est.eqnames[k]}]{nm}"   # modelos ml: [y]x1 (compat 0506)
        a = abs(v)
        term = nm if a == 1 else f"{format_value(a, '%9.0g', pad=False).strip()}*{nm}"
        if not parts:
            parts.append(("- " if v < 0 else "") + term)
        else:
            parts.append(("- " if v < 0 else "+ ") + term)
    lhs = " ".join(parts) if parts else "0"
    rhs = format_value(r, "%9.0g", pad=False).strip() if r != 0 else "0"
    return f"{lhs} = {rhs}"


def _wald(s: "Session", est: Estimates, cons: list[tuple[dict, float]], *, header: bool = True,
          mtest: bool = False, svyadjust: bool = True) -> None:
    out = s.output
    # after svy:, test and testparm report the adjusted Wald F ([SVY] svy postestimation; compat 2004)
    adjusted = svyadjust and s.e.get("prefix") == "svy" and est.stat == "t" and bool(est.df_r)
    k = len(est.b)
    R = np.zeros((len(cons), k))
    r = np.zeros(len(cons))
    for i, (coef, rv) in enumerate(cons):
        for j, v in coef.items():
            R[i, j] = v
        r[i] = rv
    if adjusted:
        out.write("\nAdjusted Wald test\n", "text")   # VERIFY the header with nosvyadjust (none here)
    if header:
        out.write("\n", "text")
        for i, (coef, rv) in enumerate(cons):
            out.write(f" ({i + 1:>2})  {_ctext(est, coef, rv)}\n", "text")
    # dependent/omitted constraints
    V = est.V
    if est.cmd == "regress" and getattr(est, "extra", {}).get("rss") == 0 and not V.any():
        # after an exact fit F is missing (compat 2012)
        q, dfr = len(cons), int(est.df_r)
        out.write(f"\n{f'F({q:>3},{dfr:>6}) =':>22}", "text")
        out.write(f"{'.':>8}\n", "result")
        out.write(f"{'Prob > F =':>22}", "text")
        out.write(f"{'.':>10}\n", "result")
        s.r = {"p": SYS, "df": float(q), "F": SYS, "df_r": float(dfr), "drop": 0.0}
        return
    d = R @ est.b - r
    RVR = R @ V @ R.T
    notes = []
    keep = []
    for i in range(len(cons)):
        if np.allclose(R[i] @ V @ R[i], 0) and np.allclose(d[i], 0):
            notes.append(i + 1)
        else:
            keep.append(i)
    # linear dependence among the constraints
    sel = []
    for i in keep:
        trial = sel + [i]
        sub = RVR[np.ix_(trial, trial)]
        if np.linalg.matrix_rank(sub, tol=1e-12 * max(1.0, np.abs(sub).max())) == len(trial):
            sel.append(i)
        else:
            notes.append(i + 1)
    q = len(sel)
    for i in sorted(notes):
        out.write(f"       Constraint {i} dropped\n", "text")   # VERIFY
    if q == 0:
        out.write("\n", "text")
        raise StataError(111, "no restrictions")   # VERIFY
    W = float(d[sel] @ np.linalg.solve(RVR[np.ix_(sel, sel)], d[sel]))
    out.write("\n", "text")
    s.r = {}
    if est.stat == "t" and est.df_r:
        F = W / q
        dfr = est.df_r
        if adjusted:
            from .svyreg import adjusted_wald
            F, dfr = adjusted_wald(W, q, est.df_r)   # VERIFY r(df_r) (the denominator df here)
        p = float(st.f.sf(F, q, dfr))
        out.write(f"{'F(' + format(q, '>3') + ',' + format(int(dfr), '>6') + ') =':>22}", "text")
        out.write(f"{F:>8.2f}\n", "result")
        out.write(f"{'Prob > F =':>22}", "text")
        out.write(f"{p:>10.4f}\n", "result")
        s.r = {"drop": 0.0, "df_r": float(dfr), "F": F, "df": float(q), "p": p}
    else:
        p = float(_chi2_tail(W, q))
        out.write(f"{'chi2(' + format(q, '>3') + ') =':>22}", "text")
        out.write(f"{W:>8.2f}\n", "result")
        out.write(f"{'Prob > chi2 =':>22}", "text")
        out.write(f"{p:>10.4f}\n", "result")
        s.r = {"drop": 0.0, "chi2": W, "df": float(q), "p": p}
    s.r = dict(reversed(list(s.r.items())))


def _split_parens(text: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in text:
        if ch == "(":
            depth += 1
            if depth == 1:
                cur = ""
                continue
        if ch == ")":
            depth -= 1
            if depth == 0:
                out.append(cur)
                continue
        if depth >= 1:
            cur += ch
    return out


def cmd_test(s: "Session", args: str) -> None:
    est = current(s)
    head, comma, opts = args.partition(",")
    o = match_options(opts, {"accumulate": 3, "notest": 5, "mtest": 2, "coef": 4, "nosvyadjust": 5}) \
        if comma and opts.strip() else {}
    text = head.strip()
    if not text:
        raise StataError(198, "invalid syntax")
    eqm = re.fullmatch(r"\[([^\]]+)\]\s*:\s*(.+)", text)
    if eqm:
        # test [eq]: varlist, each coefficient of the equation = 0
        eq = eqm.group(1).strip()
        exprs = [f"[{eq}]{nm}" for nm in _coef_names(s, est, eqm.group(2))]
    elif text.startswith("("):
        exprs = _split_parens(text)
    elif "=" in text or re.search(r"[-+*/]|_b\[|\[", text):
        exprs = [text]
    else:
        # test varlist: each coefficient = 0 (accepts factor variables and wildcards)
        exprs = _coef_names(s, est, text)
    multi = est.eqnames and len(set(est.eqnames)) > 1
    if multi and not eqm and not text.startswith("(") and "=" not in text and not re.search(r"[-+*/\[]", text):
        # several equations: the variable in all equations in which it is estimated (VERIFY the
        # order and mlogit's base equations)
        cons = []
        for e in exprs:
            for i, (nm, eq) in enumerate(zip(est.names, est.eqnames)):
                if _same(nm, e):
                    cons.append(({i: 1.0}, 0.0))   # the base one comes out as "dropped"
        if not cons:
            raise StataError(111, f"{exprs[0]} not found")
    else:
        cons = [_constraint(s, est, e) for e in exprs]
    if o.get("accumulate"):
        cons = getattr(s, "_test_accum", []) + cons
    s._test_accum = cons
    if o.get("notest"):
        out = s.output
        out.write("\n", "text")
        for i, (coef, rv) in enumerate(cons):
            out.write(f" ({i + 1:>2})  {_ctext(est, coef, rv)}\n", "text")
        return
    _wald(s, est, cons, svyadjust=not o.get("nosvyadjust"))


def _coef_names(s: "Session", est: Estimates, text: str) -> list[str]:
    """Coefficient names from a varlist (with factor variables)."""
    names = []
    for tok in text.split():
        if re.match(r"^\d+\.\w+$", tok):
            names.append(tok)
            continue
        if "#" in tok or re.match(r"^[ibcLFDS]\w*\.", tok, re.I):
            terms = fvars.expand_fv(s.data, tok)
            for c in est.cols:
                t = est.terms[c.term] if c.term < len(est.terms) else None
                if t is not None and any(t.key() == tt.key() for tt in terms) and not c.base:
                    names.append(c.name)
            if not names and re.match(r"^\d+\.", tok):
                names.append(tok)
            continue
        names.append(tok)
    return names


def cmd_testparm(s: "Session", args: str) -> None:
    est = current(s)
    head, comma, opts = args.partition(",")
    o = match_options(opts, {"equal": 2, "equation": 2, "nosvyadjust": 5}) \
        if comma and opts.strip() else {}
    terms = fvars.expand_fv(s.data, head)
    keys = {t.key() for t in terms}
    idx = []
    for i, c in enumerate(est.cols):
        if est.terms[c.term].key() in keys and not c.base and not c.omitted:
            idx.append(i)
    if not idx:
        raise StataError(111, "no such variables")   # VERIFY
    if o.get("equal"):
        cons = []
        for j in idx[1:]:
            cons.append(({idx[0]: -1.0, j: 1.0}, 0.0))
    else:
        cons = [({i: 1.0}, 0.0) for i in idx]
    _wald(s, est, cons, svyadjust=not o.get("nosvyadjust"))


def cmd_lincom(s: "Session", args: str) -> None:
    est = current(s)
    head, comma, opts = args.partition(",")
    o = match_options(opts, {"level": 1, "eform": 2, "or": 2, "hr": 2, "irr": 2, "rrr": 2}) \
        if comma and opts.strip() else {}
    coef, r = _constraint(s, est, head)
    # lincom estimates the combination (without the right-hand side): R b - r
    out = s.output
    out.write("\n", "text")
    out.write(f" ( 1)  {_ctext(est, coef, r)}\n", "text")
    out.write("\n", "text")
    R = np.zeros(len(est.b))
    for j, v in coef.items():
        R[j] = v
    val = float(R @ est.b - r)
    se = float(np.sqrt(max(R @ est.V @ R, 0)))
    lev = float(o["level"]) if o.get("level") else getattr(est, "level", 95.0)
    eform = next((k for k in ("or", "hr", "irr", "rrr", "eform") if o.get(k)), "")
    title = {"or": "Odds Ratio", "hr": "Haz. Ratio", "irr": "IRR", "rrr": "RRR",
             "eform": "exp(b)"}.get(eform, "Coef.")
    if eform:
        from .results import crit, pvalue
        c = crit(est.stat, lev, est.df_r)
        tv = val / se if se > 0 else SYS
        p = pvalue(est.stat, tv, est.df_r)
        ev, ese = np.exp(val), np.exp(val) * se
        _eform_line(s, est, ev, ese, tv, p, np.exp(val - c * se), np.exp(val + c * se), lev, title)
    else:
        # a model with several dependent variables (sem, sureg) leaves the header blank (case 1909)
        dep = est.depvar if len(str(est.depvar).split()) <= 1 else ""
        coef_table(s, dep, [CoefRow("coef", "(1)", val, se)], stat=est.stat, df=est.df_r,
                   level=lev)
    # r(): only estimate, se and df in Stata 14 (compat 0504); the list comes out reversed
    # with eform, r(estimate) and r(se) are the exponentiated estimate and its standard error (Stata 14)
    s.r = {"estimate": float(np.exp(val)), "se": float(np.exp(val) * se)} if eform else {"estimate": val, "se": se}
    if est.df_r:
        s.r["df"] = float(est.df_r)


def _eform_line(s, est, ev, ese, tv, p, lo, hi, lev, title):
    from .results import LINE
    out = s.output
    stat_h = "t    P>|t|" if est.stat == "t" else "z    P>|z|"
    out.write(LINE + "\n", "text")
    out.write(f"{est.depvar[:12]:>12} | {title:>10}   Std. Err.      {stat_h}     "
              f"[{lev:g}% Conf. Interval]\n", "text")
    out.write("-" * 13 + "+" + "-" * 64 + "\n", "text")
    out.write(f"{'(1)':>12} |  {g9(ev):>9}  {g9(ese):>9}  {tv:>7.2f}  {p:>6.3f}    {g9(lo):>9}   "
              f"{g9(hi):>9}\n", "result")
    out.write(LINE + "\n", "text")


# ---------------------------------------------------------------------------
# estimates store / restore / dir / drop / clear / replay / table
# ---------------------------------------------------------------------------

def _stored(s: "Session") -> dict:
    if not hasattr(s, "_stored_estimates"):
        s._stored_estimates = {}
    return s._stored_estimates


def _snapshot(s: "Session") -> dict:
    import copy
    return {"e": copy.deepcopy(s.e), "est": copy.deepcopy(getattr(s, "_estimates", None)),
            "sample": None if s.data.esample is None else s.data.esample.copy()}


def _restore(s: "Session", snap: dict) -> None:
    import copy
    s.e = copy.deepcopy(snap["e"])
    s._estimates = copy.deepcopy(snap["est"])
    s.data.esample = None if snap["sample"] is None else snap["sample"].copy()


def cmd_estimates(s: "Session", args: str) -> None:
    sub, _, rest = args.strip().partition(" ")
    st_ = _stored(s)
    out = s.output
    if sub in ("store", "sto"):
        head, comma, opts = rest.partition(",")
        name = head.strip()
        if not name:
            raise StataError(198, "invalid syntax")
        if not re.fullmatch(r"[A-Za-z_]\w*", name):
            raise StataError(198, f"{name} invalid name")
        if not s.e or "cmd" not in s.e:
            raise StataError(301, "last estimates not found")
        cur = getattr(s, "_estimates", None)
        if cur is not None and cur.cmd == "bayesmh" and not (cur.extra or {}).get("saving"):
            # as Stata 14 (case 1909); VERIFY the return code
            raise StataError(198, "you must save simulation results using bayesmh, saving() before using "
                                  "estimates store")
        snap = _snapshot(s)
        st_.pop(name, None)
        st_[name] = snap
        return
    if sub in ("restore", "res"):
        name = rest.split(",")[0].strip()
        if name not in st_:
            raise StataError(111, f"estimation result {name} not found")
        _restore(s, st_[name])
        s.e["_estimates_name"] = name   # VERIFY: e(_estimates_name)
        s.output.write(f"(results {name} are active now)\n", "text")
        return
    if sub in ("dir",):
        if not st_:
            return
        _est_dir(s, st_)
        return
    if sub in ("drop",):
        names = rest.split()
        if names == ["_all"]:
            st_.clear()
            return
        for n in names:
            if n not in st_:
                raise StataError(111, f"estimation result {n} not found")
            del st_[n]
        return
    if sub in ("clear",):
        st_.clear()
        return
    if sub in ("replay", "rep"):
        names = rest.split(",")[0].split()
        saved = _snapshot(s)
        try:
            for n in names or ["."]:
                if n != ".":
                    if n not in st_:
                        raise StataError(111, f"estimation result {n} not found")
                    _restore(s, st_[n])
                    w = int(s.settings.get("linesize", 80))   # VERIFY with the default 80
                    lab = f"Model {n}"
                    out.write("\n" + "-" * w + "\n", "text")
                    out.write(lab + "\n", "result")
                    out.write("-" * w + "\n", "text")
                est = current(s)
                _display(s, est)
        finally:
            _restore(s, saved)
        return
    if sub in ("table", "tab"):
        from .esttable import estimates_table
        estimates_table(s, rest)
        return
    raise StataError(198, f"{sub}: unknown subcommand")   # VERIFY


def _est_dir(s: "Session", st_: dict) -> None:
    """Stata 14 layout (compat 0504): the title column is the title given by
    estimates title, not e(title)."""
    out = s.output
    out.write("\n", "text")
    out.write("-" * 55 + "\n", "text")
    out.write(f"{'name':>12} | {'command':<12} {'depvar':<12} {'npar':>4}  title \n", "text")
    out.write("-" * 13 + "+" + "-" * 41 + "\n", "text")
    for name, snap in st_.items():
        e = snap["e"]
        b = e.get("b")
        npar = b.cols if b is not None else 0
        out.write(f"{name:>12} | ", "text")
        out.write(f"{e.get('cmd', ''):<12} {e.get('depvar', ''):<12} {npar:>4}  "
                  f"{snap.get('title', '')}\n", "result")
    out.write("-" * 55 + "\n", "text")
