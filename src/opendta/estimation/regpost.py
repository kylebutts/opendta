"""Postestimation after regress and anova: estat hettest, szroeter, imtest, esize, vif, archlm,
bgodfrey, durbinalt and the command dfbeta ([R] regress postestimation, [R] regress
postestimation time series). The statistics are in core/regdiag.py; messages, layouts and
returned results were observed in Stata (compat 2015 and 2016)."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np

from ..core import missing as M
from ..core import regdiag
from ..core.errors import StataError
from ..core.stats import chi2_tail
from ..lang.functions import _abbrev
from ..lang.syntax import find_top, match_options
from ..lazy import lazy
from . import fvars
from .results import current, g9, level_text

# imported on first use (start-up time; see opendta/lazy.py)
st = lazy("scipy.stats")

if TYPE_CHECKING:
    from ..session import Session

SYS = M.SYSMISS


def split_opts(rest: str, spec: dict) -> tuple[str, dict]:
    c = find_top(rest, ",")
    body, opt = (rest, "") if c == -1 else (rest[:c], rest[c + 1:])
    return body.strip(), (match_options(opt, spec) if opt.strip() else {})


def is_ols(est, *also: str) -> bool:
    return est.cmd in ("regress", "anova", *also)


def wtype_of(est) -> str:
    return getattr(est, "wtype", "")


def vce_kind(s: "Session", est) -> str:
    """"" (the usual VCE), robust (robust, cluster and pweights), hc, bootstrap or svy."""
    if s.e.get("prefix") == "svy":
        return "svy"
    if getattr(est, "boot", None) is not None:
        return "bootstrap"
    vt = getattr(est, "vcetype", "")
    return "hc" if vt.startswith("Robust HC") else ("robust" if vt else "")


class Fit:
    """What the diagnostics need of the last regression: the estimated columns of X (the constant
    last), y, the residuals and the weights in the estimation sample."""

    def __init__(self, s: "Session", est):
        from .postest import design_all, esample
        self.s, self.est = s, est
        self.mask = esample(s)
        live = [not (c.base or c.omitted) for c in est.cols] + [True] * bool(est.constant)
        X, _ = design_all(s, est)
        self.X = X[self.mask][:, live]
        self.cols = [c for c in est.cols if not (c.base or c.omitted)]
        self.y = fvars.comp_values(s.data, est.depcomp)[self.mask]
        self.yhat = self.X @ est.b[live]
        self.e = self.y - self.yhat
        self.n = len(self.y)
        self.w = self.weights()

    def weights(self) -> np.ndarray | None:
        """aweights and pweights add up to the number of observations; the others stay as they are."""
        wexp = getattr(self.est, "wexp", "")
        if not wexp:
            return None
        from ..commands._util import eval_vector
        w = np.broadcast_to(np.asarray(eval_vector(self.s, wexp), dtype=float), (self.s.data.nobs,))[self.mask]
        return w * len(w) / w.sum() if wtype_of(self.est) in ("aweight", "pweight") else w.copy()

    @property
    def covariates(self) -> np.ndarray:
        return self.X[:, :-1] if self.est.constant else self.X


def _bname(est, c) -> str:
    """Name of a column in e(b), with the marks of the omitted ones (o.x)."""
    return next((n for n, d in zip(est.names, est.cols) if d is c), c.name)


def _store(s: "Session", *items) -> None:
    """r() from (name, value) pairs given in the order return list shows them."""
    s.r = dict(reversed([(k, SYS if isinstance(v, float) and math.isnan(v) else v) for k, v in items]))


def _mat(rows, rownames: list[str], colnames: list[str], coleq: str = ""):
    from ..commands.matrix import Matrix
    a = np.array(rows, dtype=float).reshape(len(rownames), len(colnames))
    m = Matrix(np.where(np.isnan(a), SYS, a), rownames, colnames)
    if coleq:
        m.coleq = [coleq] * len(colnames)
    return m


# ---------------------------------------------------------------------------
# labels of the terms in the narrow tables of hettest, szroeter and vif
# ---------------------------------------------------------------------------

def _head_lines(head: str) -> list[str]:
    """The name of a term in 13 columns: an interaction that does not fit goes one factor per
    line, and c. on a line of its own when even that does not fit."""
    if len(head) <= 12:
        return [f"{head:>12} "]
    parts = head.split("#")
    lines = []
    for i, p in enumerate(parts):
        end = "#" if i < len(parts) - 1 else " "
        if len(p) > 12 and p.startswith("c."):
            lines.append(f"{'c.':>12} ")
            p = p[2:]
        lines.append(f"{_abbrev(p, 12):>12}{end}")
    return lines


def _level_lines(ds, col, numeric: bool) -> list[str]:
    """The level of a factor or the cell of an interaction: value labels, or the numbers."""
    texts, labelled = [], False
    k = 0
    for p in col.name.split("#"):
        if not p[0].isdigit():
            continue
        lv = col.cell[k]
        k += 1
        v = ds.get(p.split(".", 1)[1])
        lab = "" if numeric else ds.value_labels.get(v.value_label or "", {}).get(int(lv), "")
        labelled |= bool(lab)
        texts.append(lab or fvars._level_text(lv))
    if not labelled:
        return [f"{' '.join(texts):>11}  "]
    if len("#".join(texts)) <= 11:
        return [f"{'#'.join(texts):>11}  "]
    texts = [t if len(t) <= 11 else t[:9] + ".." for t in texts]
    return [f"{t:>11} #" for t in texts[:-1]] + [f"{texts[-1]:>11}  "]


def term_labels(ds, cols: list, numeric: bool = False) -> list[list[str]]:
    """For each column, the lines of 13 characters that come before the bar: the last one is that
    of its values, the others are the name of the term, given with its first column."""
    out = []
    i = 0
    while i < len(cols):
        c = cols[i]
        j = i + 1
        while c.group and j < len(cols) and cols[j].group == c.group:
            j += 1
        kind = c.group[0] if c.group else ""
        if kind == "v" and all(g.rowlab == "--." for g in cols[i:j]):
            kind = ""
        for g in cols[i:j]:
            head = _head_lines(c.labels[0] if kind == "t" else c.group[1]) if kind and g is c else []
            if kind == "t" and j - i == 1 and "#" not in g.name and \
                    (numeric or not ds.get(g.labels[0]).value_label):
                head, row = [], [f"{_abbrev(fvars._level_text(g.cell[0]) + '.' + g.labels[0], 12):>12} "]
            elif kind == "t":
                row = _level_lines(ds, g, numeric)
            elif kind == "v":
                row = [f"{g.rowlab:>12} "]
            else:
                row = _head_lines(g.labels[0])
            out.append(head + row)
        i = j
    return out


# ---------------------------------------------------------------------------
# hettest, szroeter
# ---------------------------------------------------------------------------

_MTEST = {"bonferroni": 1, "holm": 1, "sidak": 1, "noadjust": 2}


def _mtest_method(o: dict) -> str:
    v = o.get("mtest")
    if not isinstance(v, str):
        return "noadjust"
    for full, minimum in _MTEST.items():
        if len(v.strip()) >= minimum and full.startswith(v.strip()):
            return full
    raise StataError(198, f"invalid mtest(): {v}")


def _test_columns(f: Fit, body: str, rhs: bool) -> tuple[list, np.ndarray, str]:
    """The columns tested, their values in the estimation sample (0 for the ones that are not
    estimated) and their description: the variables typed, then those of the model."""
    ds = f.s.data
    terms = fvars.expand_fv(ds, body) if body else []
    cols = fvars.build_design(ds, terms, f.mask) if terms else []
    desc = [fvars.general_name(t) for t in terms]
    if rhs:
        have = {c.name for c in cols}
        new = [c for c in f.est.cols if c.name not in have]
        live = {id(c): j for j, c in enumerate(f.cols)}
        vals = [f.X[:, live[id(c)]] if id(c) in live else np.zeros(f.n) for c in new]
        desc += [_bname(f.est, c) for c in new]
    else:
        new, vals = [], []
    first = [np.zeros(f.n) if c.values is None else c.values for c in cols]
    miss = [fvars.term_missing(ds, [t])[f.mask] for t in terms]
    first = [np.where(miss[c.term], np.nan, v) for c, v in zip(cols, first)]
    Z = np.column_stack(first + vals) if first or vals else np.zeros((f.n, 0))
    return cols + new, Z, " ".join(desc)


def _single_tests(f: Fit, cols: list, Z: np.ndarray, sigma2: float, method: str, ranks: bool):
    """One test for each column: rows (chi2, df, p, adjusted p)."""
    w = np.ones(f.n) if f.w is None else f.w
    rows = []
    for j, c in enumerate(cols):
        z = Z[:, j]
        ok = ~np.isnan(z)
        dead = c.base or c.omitted or not ok.any() or np.ptp(z[ok]) == 0
        if dead:
            rows.append([math.nan if ranks else 0.0, 1.0 if ranks else 0.0, math.nan])
            continue
        z = st.rankdata(z[ok]) if ranks else z[ok]
        t = regdiag.score_test(f.e[ok], z[:, None], w[ok], sigma2)
        rows.append([t["chi2"], 1.0, t["p"]])
    R = np.array(rows, dtype=float).reshape(-1, 3)
    return np.column_stack([R, regdiag.adjust_pvalues(R[:, 2], method)])


def _mtest_table(s: "Session", cols: list, R: np.ndarray, method: str, simultaneous: dict | None) -> None:
    out = s.output
    line, sep = "-" * 39 + "\n", "-" * 13 + "+" + "-" * 25 + "\n"
    out.write("\n" + line, "text")
    out.write("    Variable |      chi2   df      p \n", "text")
    out.write(sep, "text")

    def row(label: str, chi2: float, df: float, p: float, mark: str) -> None:
        out.write(f"{label}|", "text")
        c = f"{chi2:.2f}" if not math.isnan(chi2) else "."
        q = f"{p:.4f}" if not math.isnan(p) else "."
        out.write(f"{c:>10}{df:>5.0f}   {q:>6}{mark}\n", "result")

    shown = [j for j, c in enumerate(cols) if not (c.base or c.omitted)]
    for j, lines in zip(shown, term_labels(s.data, [cols[j] for j in shown])):
        for h in lines[:-1]:
            out.write(f"{h}|\n", "text")
        row(lines[-1], R[j, 0], R[j, 1], R[j, 3], " #")
    if simultaneous is not None:
        out.write(sep, "text")
        row("simultaneous ", simultaneous["chi2"], simultaneous["df"], simultaneous["p"], "")
    out.write(line, "text")
    note = {"noadjust": "unadjusted"}.get(method, method.capitalize() + "-adjusted")
    out.write(f"{f'# {note} p-values':>39}\n", "text")


def _mtest_matrix(est, cols: list, R: np.ndarray, method: str, always: bool = False):
    """r(mtest): the column of the adjusted p-values has a name only when every column is tested."""
    names = ["chi2", "df", "p"]
    if method != "noadjust" or always:
        full = all(not (c.base or c.omitted) for c in cols) and not always
        names.append("adjustp" if full else "c1")
    return _mat(R[:, :len(names)], [_bname(est, c) for c in cols], names)


def estat_hettest(s: "Session", est, rest: str) -> None:
    body, o = split_opts(rest, {"rhs": 1, "iid": 2, "fstat": 1, "normal": 3, "mtest": 1})
    if wtype_of(est) == "pweight":
        raise StataError(101, "hettest not appropriate with pweighted data")
    kind = vce_kind(s, est)
    if kind == "robust":
        raise StataError(498, "hettest not appropriate after robust cluster()")
    if kind == "bootstrap":
        raise StataError(198, "option resid not allowed")
    if not est.constant:
        raise StataError(301, "not appropriate after regress, nocons")
    iid, fstat = bool(o.get("iid")), bool(o.get("fstat"))
    if o.get("normal") and (iid or fstat):
        raise StataError(498, "normal cannot be specified with iid or fstat")
    if o.get("mtest") and (iid or fstat):
        raise StataError(498, f"{'iid' if iid else 'fstat'} may not be specified with mtest or mtest2()")
    method = _mtest_method(o)
    f = Fit(s, est)
    rhs = bool(o.get("rhs"))
    cols, Z, desc = _test_columns(f, body, rhs)
    if not cols:
        Z, desc = f.yhat[:, None], f"fitted values of {est.depvar}"
    w = np.ones(f.n) if f.w is None else f.w
    sigma2 = float(w @ (f.e * f.e) / w.sum())
    ok = ~np.isnan(Z).any(axis=1)
    test = regdiag.score_test(f.e[ok], Z[ok], w[ok], sigma2, "fstat" if fstat else "iid" if iid else "normal")
    out = s.output
    out.write("\nBreusch-Pagan / Cook-Weisberg test for heteroskedasticity \n", "text")
    out.write("         Ho: Constant variance\n", "text")
    # mtest needs more than one variable typed, or rhs (compat 2015)
    if o.get("mtest") and cols and (rhs or len({c.term for c in cols}) > 1):
        R = _single_tests(f, cols, Z, sigma2, method, ranks=False)
        _mtest_table(s, cols, R, method, test)
        _store(s, ("p", test["p"]), ("df", float(test["df"])), ("chi2", test["chi2"]), ("mtmethod", method),
               ("mtest", _mtest_matrix(est, cols, R, method)))
        return
    out.write(f"         Variables: {desc}\n\n", "text")
    if fstat:
        label = f"F({test['df']} , {test['df_r']:.0f})"
        out.write(f"         {label:<12} =  {test['F']:>7.2f}\n", "text")
        out.write(f"         Prob > F     =   {test['p']:.4f}\n", "text")
        _store(s, ("p", test["p"]), ("df_r", float(test["df_r"])), ("df_m", float(test["df"])), ("F", test["F"]))
        return
    _chi2_lines(out, test)
    _store(s, ("p", test["p"]), ("df", float(test["df"])), ("chi2", test["chi2"]))


def _chi2_lines(out, test: dict) -> None:
    p = "." if math.isnan(test["p"]) else f"{test['p']:.4f}"
    label = f"chi2({test['df']})"
    out.write(f"         {label:<12} =  {test['chi2']:>7.2f}\n", "text")
    out.write(f"         Prob > chi2  =   {p:>6}\n", "text")


def estat_szroeter(s: "Session", est, rest: str) -> None:
    body, o = split_opts(rest, {"rhs": 1, "mtest": 1})
    if getattr(est, "wexp", ""):
        raise StataError(101, "szroeter does not allow weights")
    if getattr(est, "clustvar", ""):
        raise StataError(498, "szroeter does not allow cluster()")
    method = _mtest_method(o)
    f = Fit(s, est)
    rhs = bool(o.get("rhs"))
    cols, Z, desc = _test_columns(f, body, rhs)
    out = s.output
    if not cols:
        out.write("(no test to perform)\n", "text")
        return
    f.e = f.e.astype(np.float32).astype(float)       # the residuals are stored as float (compat 2015)
    R = _single_tests(f, cols, Z, float(f.e @ f.e) / f.n, method, ranks=True)
    single = len(cols) == 1 and not rhs
    out.write("\nSzroeter's test for homoskedasticity\n\n    Ho: variance constant\n", "text")
    out.write(f"    Ha: variance monotonic in {desc if single else 'variable'}\n", "text")
    if single:
        out.write("\n", "text")
        test = {"chi2": R[0, 0], "df": 1, "p": R[0, 2]}
        _chi2_lines(out, test)
        _store(s, ("p", test["p"]), ("df", 1.0), ("chi2", test["chi2"]),
               ("mtest", _mtest_matrix(est, cols, R, "noadjust")))
        return
    _mtest_table(s, cols, R, method, None)
    _store(s, ("mtmethod", method), ("mtest", _mtest_matrix(est, cols, R, method, always=True)))


# ---------------------------------------------------------------------------
# imtest
# ---------------------------------------------------------------------------

def estat_imtest(s: "Session", est, rest: str) -> None:
    body, o = split_opts(rest, {"white": 1, "preserve": 3})
    if body:
        raise StataError(101, "varlist not allowed")
    if getattr(est, "wexp", ""):
        raise StataError(101, "imtest does not support weights")
    if getattr(est, "clustvar", ""):
        raise StataError(498, "imtest does not support cluster()")
    f = Fit(s, est)
    out = s.output
    if not f.cols:
        out.write("(imtest not allowed without covariates)\n", "text")
        return
    t = regdiag.im_test(f.e, f.covariates)
    items = [(f"{k}_{c}", float(t[f"{k}_{c}"])) for c in "tksh" for k in ("df", "chi2")]
    if o.get("white"):
        out.write("\nWhite's test for Ho: homoskedasticity\n", "text")
        out.write("         against Ha: unrestricted heteroskedasticity\n\n", "text")
        label = f"chi2({t['df_h']})"
        out.write(f"         {label:<12} = {t['chi2_h']:>9.2f}\n", "text")
        out.write(f"         Prob > chi2  = {t['p_h']:>9.4f}\n", "text")
        items += [("p", t["p_h"]), ("df", float(t["df_h"])), ("chi2", t["chi2_h"])]
    out.write("\nCameron & Trivedi's decomposition of IM-test\n\n", "text")
    out.write("-" * 51 + "\n", "text")
    out.write("              Source |       chi2     df      p\n", "text")
    sep = "-" * 21 + "+" + "-" * 29 + "\n"
    for name, k in (("Heteroskedasticity", "h"), ("Skewness", "s"), ("Kurtosis", "k"), ("Total", "t")):
        if k in "ht":
            out.write(sep, "text")
        out.write(f"{name:>20} |", "text")
        out.write(f"{t['chi2_' + k]:>11.2f}{t['df_' + k]:>7}{t['p_' + k]:>10.4f}\n", "result")
    out.write("-" * 51 + "\n", "text")
    _store(s, *items)


# ---------------------------------------------------------------------------
# esize
# ---------------------------------------------------------------------------

def _marginal_row(est, j: int) -> np.ndarray:
    """Row of the linear combination tested for coefficient j: the coefficient plus the mean, over
    the levels of the other factors, of those of the interactions that contain it. It is the test
    of the partial sums of squares of anova (compat 2015)."""
    c, t = est.cols[j], est.terms[est.cols[j].term]
    key = [k.key() for k in t.comps]
    cell = dict(zip([k.key() for k in t.comps if k.factor], c.cell))
    row = np.zeros(len(est.b))
    row[j] = 1.0
    for i, u in enumerate(est.terms):
        rest = [k for k in u.comps if k.key() not in key]
        if len(rest) != len(u.comps) - len(key) or not rest or not all(k.factor for k in rest):
            continue
        names = [k.key() for k in u.comps if k.factor]
        js = [q for q, d in enumerate(est.cols) if d.term == i
              and all(lv == cell.get(n, lv) for n, lv in zip(names, d.cell))]
        row[js] += 1 / len(js)
    return row


def _term_tests(s: "Session", est) -> list[tuple]:
    """(first column, F, df, denominator df) of each term: a Wald test after regress, that of the
    table after anova."""
    groups: dict[int, list[int]] = {}
    for j, c in enumerate(est.cols):
        groups.setdefault(c.term, []).append(j)
    df_r = float(est.extra["df_r"])
    out = []
    for k, js in enumerate(groups.values(), start=1):
        first = est.cols[js[0]]
        if est.cmd == "anova":
            out.append((first, float(s.e[f"F_{k}"]), float(s.e[f"df_{k}"]), float(s.e.get(f"dfdenom_{k}", df_r))))
            continue
        if first.group and first.group[0] == "v":
            # x and L.x are tested together, on both rows (compat 2015)
            js = [j for j, c in enumerate(est.cols) if c.group == first.group]
        L = [_marginal_row(est, j) for j in js if not (est.cols[j].base or est.cols[j].omitted)]
        F = math.nan
        if L:
            R = np.array(L)
            b = R @ est.b
            F = float(b @ np.linalg.solve(R @ est.V @ R.T, b)) / len(L)
        out.append((first, F, float(len(L)), df_r))
    return out


def estat_esize(s: "Session", est, rest: str) -> None:
    body, o = split_opts(rest, {"omega": 2, "level": 1})
    if body:
        raise StataError(101, "varlist not allowed")
    if vce_kind(s, est):
        raise StataError(198, "estat esize only works with vce(ols)")
    try:
        lev = float(o["level"]) if o.get("level") else float(s.settings.get("level", 95))
    except (TypeError, ValueError):
        raise StataError(198, "invalid level()")
    if not 10 <= lev <= 99.99:
        raise StataError(198, "level() must be between 10 and 99.99 inclusive")
    x = est.extra
    df_m, df_r = float(x.get("anova_df_m", x["df_m"])), float(x["df_r"])
    tests = _term_tests(s, est)
    # the width that the first column of each term would need, less one (compat 2015)
    w = max([19] + [len(_bname(est, c)) - 1 for c, *_ in tests])
    keys = ("eta2", "lb_eta2", "ub_eta2", "omega2", "lb_omega2", "ub_omega2")
    out = s.output
    line, sep = "-" * (w + 48) + "\n", "-" * (w + 1) + "+" + "-" * 46 + "\n"
    out.write("\nEffect sizes for linear models\n\n" + line, "text")
    title = "Omega-Squared" if o.get("omega") else "Eta-Squared"
    ci = f"[{level_text(lev)}% Conf. Interval]"
    out.write(f"{'Source':>{w}} | {title:>13}{'df':>7}{ci:>25}\n" + sep, "text")
    rows = []
    for c, F, df, dfd in [(None, float(x["F"]) if df_m else 0.0, df_m, df_r), *tests]:
        size = regdiag.effect_size(F, df, dfd, lev)
        rows.append([size[k] for k in keys] + [df, dfd, F])
        v = [g9(SYS if math.isnan(size[k]) else size[k]) for k in (keys[3:] if o.get("omega") else keys[:3])]
        if c is None:
            name = "Model"
        elif c.group and c.group[0] == "v" and c.rowlab != "--.":
            out.write(f"{c.group[1]:>{w}} \n", "text")
            name = c.rowlab
        else:
            name = _abbrev(c.labels[0], w)
        out.write(f"{name:>{w}} |", "text")
        out.write(f"{v[0]:>11}{df:>10.0f}{v[1]:>13}{v[2]:>12}\n", "result")
        if c is None:
            out.write(" " * (w + 1) + "|\n", "text")
    out.write(line, "text")
    _store(s, ("level", lev), ("esize", _mat(rows, ["Model"] + [_bname(est, c) for c, *_ in tests],
                                             [*keys, "df_num", "df_den", "F"])))


# ---------------------------------------------------------------------------
# vif
# ---------------------------------------------------------------------------

def vif_values(X: np.ndarray, uncentered: bool = False) -> np.ndarray:
    """Variance inflation factor of each column of X: 1/(1 - R2) of the regression of the
    column on the others; R2 is centered (with a constant) unless uncentered."""
    out = []
    for j in range(X.shape[1]):
        y, Z = X[:, j], np.delete(X, j, axis=1)
        if not uncentered:
            Z = np.column_stack([Z, np.ones(len(y))])
        _, e, _ = regdiag.ols(Z, y)
        tss = y @ y if uncentered else ((y - y.mean()) @ (y - y.mean()))
        out.append(tss / (e @ e) if e @ e > 0 else math.inf)
    return np.array(out)


def estat_vif(s: "Session", est, rest: str) -> None:
    """The rows go from the largest to the smallest VIF, or in the order of the model when it has
    factor variables or interactions (compat 2015). VERIFY: the order of ties, and the rounding of
    1/VIF: .3108195012 appears as 0.310819."""
    _, o = split_opts(rest, {"uncentered": 3})
    if vce_kind(s, est) == "bootstrap":
        raise StataError(321, "estat vif is not allowed after bootstrap")   # VERIFY the return code
    unc = bool(o.get("uncentered"))
    if not est.constant and not unc:
        raise StataError(301, "not appropriate after regress, nocons;\n"
                              "use option uncentered to get uncentered VIFs")
    f = Fit(s, est)
    X = f.covariates
    out = s.output
    out.write("\n    Variable |       VIF       1/VIF  \n-------------+----------------------\n", "text")
    if not f.cols and not unc:
        raise StataError(198, "invalid syntax")
    if f.w is not None:
        X = X - (0 if unc else f.w @ X / f.w.sum())
        X = X * np.sqrt(f.w)[:, None]
        v = vif_values(np.column_stack([X, np.sqrt(f.w)]) if unc and est.constant else X, True)
    else:
        v = vif_values(f.X if unc else X, unc)
    names = [c.name for c in f.cols]
    if len(v) > len(names):
        names.append("intercept")
    order = list(range(len(v)))
    if not any("#" in c.name or (c.group and c.group[0] == "t") for c in f.cols):
        order.sort(key=lambda j: -np.float32(v[j]))
    labels = term_labels(s.data, [f.cols[j] for j in order if j < len(f.cols)], numeric=True)
    for i, j in enumerate(order):
        if names[j] == "intercept":
            labels.insert(i, [f"{'intercept':>12} "])
        for h in labels[i][:-1]:
            out.write(f"{h}|\n", "text")
        out.write(f"{labels[i][-1]}| {v[j]:>9.2f}    {1 / v[j]:.6f}\n", "text")
    out.write("-------------+----------------------\n", "text")
    out.write(f"{'Mean VIF':>12} | {v.mean():>9.2f}\n", "text")
    # compat 2008: r(vif_#) holds the float value, and return list shows them from the last
    r = {}
    for i, j in enumerate(order, 1):
        r[f"vif_{i}"] = float(np.float32(v[j]))
        r[f"name_{i}"] = names[j]
    s.r = r


# ---------------------------------------------------------------------------
# archlm, bgodfrey, durbinalt
# ---------------------------------------------------------------------------

def _serial_setup(s: "Session", est, o: dict) -> tuple[Fit, list[int], np.ndarray, int]:
    """The fit, the lags asked for, a matrix with the lags 1 to max of the residuals (NaN where
    they do not exist) and the number of gaps in the sample."""
    from ..lang.words import check_numlist, parse_numlist
    from .tsops import shift, ts_info
    ds = s.data
    info = ts_info(ds)
    if info is None:
        raise StataError(111, "time variable not set, use tsset varname ...")
    lags = [1.0]
    if o.get("lags"):
        try:
            lags = parse_numlist(str(o["lags"]))
            check_numlist(lags, integer=True)
            if min(lags) < 1:
                raise StataError(125, "invalid numlist has elements outside of allowed range")
        except StataError as err:
            raise StataError(err.rc, f"lags() invalid -- {err.message}")
    lags = sorted({int(x) for x in lags})
    f = Fit(s, est)
    if info.panel and len(np.unique(ds.get(info.panel).data[f.mask])) > 1:
        raise StataError(459, "sample may not include multiple panels")
    e_all = np.full(ds.nobs, SYS)
    e_all[f.mask] = f.e
    L = np.column_stack([shift(ds, e_all, k)[f.mask] for k in range(1, max(lags) + 1)])
    L = np.where(L < SYS, L, np.nan)
    return f, lags, L, int(np.isnan(L[:, 0]).sum()) - 1


def _too_large(p: int) -> StataError:
    return StataError(198, f"lags({p}) is too large for the number of observations in the sample")


def _lag_table(s: "Session", f: Fit, title: str, foot: str, name: str, rows: list, lags: list[int], gaps: int) -> None:
    """rows: (statistic, p, df_r or None) for each lag order; name is that of the matrix in r()."""
    out = s.output
    small = name == "F"
    if gaps:
        out.write("\nNumber of gaps in sample:  ", "text")
        out.write(f"{gaps}\n", "result")
    out.write(f"{title}\n" + "-" * 75 + "\n", "text")
    out.write("    lags(p)  |          " + ("F                  df                 Prob > F\n" if small else
                                            "chi2               df                 Prob > chi2\n"), "text")
    out.write("-" * 13 + "+" + "-" * 61 + "\n", "text")
    for p, (stat, pv, df_r) in zip(lags, rows):
        a, q = (f"{v:.{d}f}" if not math.isnan(v) else "." for v, d in ((stat, 3), (pv, 4)))
        out.write(f"{p:>8}     |", "text")
        mid = f"{f'({p:>3},{df_r:>5} )':>23}{q:>20}" if small else f"{p:>16}{q:>25}"
        out.write(f"{a:>{13 if small else 15}}{mid}\n", "result")
    out.write("-" * 75 + "\n" + foot, "text")
    names = [str(p) for p in lags]
    mats = [(name, [r[0] for r in rows])]
    if small:
        mats.append(("df_r", [float(r[2]) for r in rows]))
    mats = [("p", [r[1] for r in rows]), ("df", [float(p) for p in lags]), *mats]
    k = f.X.shape[1]
    N = float(f.w.sum()) if wtype_of(f.est) == "fweight" else float(f.n)
    _store(s, ("k", float(k)), ("N", N), ("N_gaps", float(gaps)), ("lags", " ".join(names)),
           *((n, _mat(v, ["r1"], names, "lags")) for n, v in mats))


_SERIAL_FOOT = "                        H0: no serial correlation\n"


def estat_archlm(s: "Session", est, rest: str) -> None:
    body, o = split_opts(rest, {"lags": 1, "force": 5})
    if body:
        raise StataError(101, "varlist not allowed")
    if getattr(est, "clustvar", ""):
        raise StataError(198, "estat archlm does not work after regress, vce(cluster clustvar)")
    if vce_kind(s, est) == "robust" and not o.get("force"):
        raise StataError(198, "you must specify force after regress, vce(robust)")
    f, lags, L, gaps = _serial_setup(s, est, o)
    rows = []
    for p in lags:
        lm = regdiag.arch_lm(f.e ** 2, L[:, :p] ** 2)
        if math.isnan(lm):
            raise _too_large(p)
        rows.append((lm, float(chi2_tail(lm, p)), None))
    _lag_table(s, f, "LM test for autoregressive conditional heteroskedasticity (ARCH)",
               "         H0: no ARCH effects      vs.  H1: ARCH(p) disturbance\n", "arch", rows, lags, gaps)


def _serial(s: "Session", est, o: dict, title: str, stat: str) -> None:
    f, lags, L, gaps = _serial_setup(s, est, o)
    small, robust = bool(o.get("small")), bool(o.get("robust"))
    rows = []
    for p in lags:
        if (p > f.n - 2) if stat == "lm" else (f.n - p - f.X.shape[1] < 0):
            raise _too_large(p)
        t = regdiag.serial_test(f.e, L[:, :p], f.X, constant=bool(est.constant), zero=not o.get("nomiss0"),
                                robust=robust)
        x, df_r = t[stat], t["df_r"]
        if small or robust:
            F = x / p
            rows.append((F, float(st.f.sf(F, p, df_r)) if df_r > 0 else math.nan, df_r))
        else:
            rows.append((x, float(chi2_tail(x, p)), None))
    _lag_table(s, f, "\n" + title, _SERIAL_FOOT, "F" if small or robust else "chi2", rows, lags, gaps)


def estat_bgodfrey(s: "Session", est, rest: str) -> None:
    body, o = split_opts(rest, {"lags": 1, "nomiss0": 6, "small": 1})
    if body:
        raise StataError(101, "varlist not allowed")
    if vce_kind(s, est) == "robust":
        raise StataError(198, "This command does not work after  regress, robust")
    _serial(s, est, o, "Breusch-Godfrey LM test for autocorrelation", "lm")


def estat_durbinalt(s: "Session", est, rest: str) -> None:
    body, o = split_opts(rest, {"lags": 1, "nomiss0": 6, "robust": 1, "small": 1, "force": 5})
    if body:
        raise StataError(101, "varlist not allowed")
    if o.get("small") and o.get("robust"):
        raise StataError(198, "-small- cannot be specified with -robust-.")
    if est.cmd == "newey":
        if not o.get("force"):
            raise StataError(198, "You must specify force for this command to work after newey")
    elif getattr(est, "clustvar", ""):
        raise StataError(198, "This command does not work after specifying the cluster() option")
    elif vce_kind(s, est) == "robust" and not o.get("force"):
        raise StataError(198, "you must specify force after regress, robust")
    _serial(s, est, o, "Durbin's alternative test for autocorrelation", "wald")


# ---------------------------------------------------------------------------
# dfbeta
# ---------------------------------------------------------------------------

def not_after(s: "Session", est, option: str) -> StataError | None:
    """The error of a statistic that needs the usual VCE, after another one."""
    kind = vce_kind(s, est)
    if kind in ("robust", "svy", "bootstrap"):
        what = {"svy": "svy", "bootstrap": "bootstrap"}.get(kind, "robust")
        return StataError(198, f"option {option} not allowed after {what} estimation")
    if kind == "hc":
        return StataError(198, "option hat not allowed")
    return None


def dfbeta_columns(s: "Session", est, text: str) -> list[int]:
    """Positions in e(b) of the coefficients named in text, in the order of the model."""
    from .postest import _same
    found = set()
    for tok in fvars._split_tokens(text):
        hit = [[j for j, c in enumerate(est.cols) if _same(c.name, tok)]]
        if not hit[0]:
            terms = fvars.expand_fv(s.data, tok)
            hit = [[j for j, c in enumerate(est.cols) if est.terms[c.term].key() == t.key()] for t in terms]
            for t, js in zip(terms, hit):
                if not js:
                    raise StataError(111, f"variable {fvars.general_name(t)} not found in list of covariates")
        found.update(j for js in hit for j in js)
    return sorted(found)


def cmd_dfbeta(s: "Session", args: str) -> None:
    from ..core.dataset import Variable
    from .postest import predict_values
    from .results import _strip_b
    est = current(s)
    if not is_ols(est):
        raise StataError(301, "last estimates not found")
    body, o = split_opts(args, {"stub": 4})
    err = not_after(s, est, "dfbeta()")
    if err:
        raise err
    if getattr(est, "wexp", ""):
        raise StataError(398, "not possible after weighted regression")
    if not est.constant:
        raise StataError(301, "not appropriate after regress, nocons")
    stub = o["stub"].strip() if isinstance(o.get("stub"), str) else "_dfbeta_"
    if not stub[:1].isalpha() and stub[:1] != "_":
        raise StataError(198, f"{stub} invalid name")
    ds = s.data
    which = dfbeta_columns(s, est, body) if body else range(len(est.cols))
    for j in which:
        c = est.cols[j]
        if c.base or c.omitted:
            continue
        k = 1
        while ds.has(f"{stub}{k}"):
            k += 1
        shown = _strip_b(c.name)
        var = Variable(f"{stub}{k}", "float", predict_values(s, est, "dfbeta", j), label=f"Dfbeta {shown}")
        ds.add(var)
        miss = int(np.sum(var.data >= SYS))
        if miss:
            s.output.write(f"({miss:,} missing value{'s' if miss != 1 else ''} generated)\n", "text")
        s.output.write(f"{var.name:>32}: dfbeta({shown})\n", "text")
    s.notify_state()
