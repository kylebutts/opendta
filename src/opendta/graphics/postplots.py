"""Diagnostic and postestimation plots: marginsplot, lowess, qnorm,
pnorm, rvfplot, rvpplot, avplot, avplots, cprplot, acprplot, lvr2plot
([R] marginsplot, [R] lowess, [R] diagnostic plots, [R] regress
postestimation diagnostic plots).

The drawing is OpenDTA's engine; titles and axes follow the defaults
described in the manuals (VERIFY text details)."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np

from ..core.errors import StataError
from ..core.formats import format_value
from ..lang.syntax import parse_standard
from ..lazy import lazy
from . import data as D
from .model import Graph, Layer, Panel
from .opts import graph_options, split_layer_graph
from .twoway import layer_spec

# imported on first use (start-up time; see opendta/lazy.py)
st = lazy("scipy.stats")

if TYPE_CHECKING:
    from ..session import Session


# ---------------------------------------------------------------------------
# lowess (Cleveland 1979, without the robustness iterations, like Stata's lowess)
# ---------------------------------------------------------------------------

def lowess_fit(x: np.ndarray, y: np.ndarray, bwidth: float = 0.8, mean: bool = False,
               noweight: bool = False) -> np.ndarray:
    """Smoothed value at each x ([R] lowess, Methods and formulas): with the
    data sorted by x, the window of i goes from max(1, i-k) to min(i+k, N),
    k = floor((N·bwidth - 0.5)/2), cut at the ends (not shifted); tricube
    weights with Δ = 1.0001·max(x(i+) - x(i), x(i) - x(i-)); weighted local
    regression (or weighted mean with `mean`). Checked in compat 0804."""
    n = len(x)
    order = np.argsort(x, kind="stable")
    xs, ys = x[order], y[order]
    half = max(int(math.floor((n * bwidth - 0.5) / 2)), 0)
    out = np.empty(n)
    for i in range(n):
        d = np.abs(xs - xs[i])
        lo = max(0, i - half)
        hi = min(n, i + half + 1)
        sel = np.arange(lo, hi)
        delta = 1.0001 * max(xs[hi - 1] - xs[i], xs[i] - xs[lo])
        if noweight or delta <= 0:
            wts = np.ones(len(sel))
        else:
            u = d[sel] / delta
            wts = np.where(u < 1, (1 - u ** 3) ** 3, 0.0)
        if mean:
            out[i] = float(wts @ ys[sel] / wts.sum()) if wts.sum() > 0 else ys[i]
            continue
        W = wts.sum()
        if W <= 0:
            out[i] = ys[i]
            continue
        xm = wts @ xs[sel] / W
        ym = wts @ ys[sel] / W
        sxx = wts @ (xs[sel] - xm) ** 2
        b = (wts @ ((xs[sel] - xm) * (ys[sel] - ym))) / sxx if sxx > 0 else 0.0
        out[i] = ym + b * (xs[i] - xm)
    res = np.empty(n)
    res[order] = out
    return res


LOWESS_OPTS = {"mean": 4, "noweight": 3, "bwidth": 2, "logit": 3, "adjust": 3, "generate": 3, "nograph": 6,
               "lineopts": 5}


def lowess(s: "Session", text: str):
    from ..core.dataset import Variable
    p = parse_standard(text)
    lopts, graw = split_layer_graph(p.options, {**layer_spec(), **LOWESS_OPTS})
    names = s.expand_varlist(p.varlist)
    if len(names) != 2:
        raise StataError(102 if len(names) < 2 else 103,
                         "too few variables specified" if len(names) < 2 else "too many variables specified")
    yv, xv = names
    y, x = D.numeric(s, yv), D.numeric(s, xv)
    mask = D.base_mask(s, p) & D.valid(x) & D.valid(y)
    bw = float(lopts["bwidth"]) if isinstance(lopts.get("bwidth"), str) else 0.8
    fit = lowess_fit(x[mask], y[mask], bw, bool(lopts.get("mean")), bool(lopts.get("noweight")))
    if lopts.get("adjust"):
        fit = fit * (y[mask].mean() / fit.mean())
    if lopts.get("logit"):
        with np.errstate(divide="ignore", invalid="ignore"):
            fit = np.log(fit / (1 - fit))
    if isinstance(lopts.get("generate"), str):
        nm = lopts["generate"].split()[0]
        vals = np.full(s.data.nobs, D.SYS)
        vals[mask] = fit.astype(np.float32).astype(float)     # float variable, as in Stata
        s.data.add(Variable(nm, "float", vals))
    if lopts.get("nograph"):
        return None, graw
    o = np.argsort(x[mask], kind="stable")
    opts = graph_options(graw)
    layers = [Layer("scatter", x[mask].tolist(), y[mask].tolist(), {}, {"msymbol": "oh"}, D.var_title(s, yv)),
              Layer("line", x[mask][o].tolist(), fit[o].tolist(), {}, {}, "lowess")]
    opts.setdefault("title", {"lines": ["Lowess smoother"]})
    opts.setdefault("note", {"lines": [f"bandwidth = {bw:g}"]})
    opts["_xtitle"], opts["_ytitle"] = D.var_title(s, xv), D.var_title(s, yv)
    opts.setdefault("legend", {"off": True})
    return Graph(family="twoway", opts=opts, panels=[Panel("", layers)]), graw


# ---------------------------------------------------------------------------
# qnorm, pnorm
# ---------------------------------------------------------------------------

def _one_var(s: "Session", text: str, extra: dict):
    p = parse_standard(text)
    lopts, graw = split_layer_graph(p.options, {**layer_spec(), **extra})
    names = s.expand_varlist(p.varlist)
    if len(names) != 1:
        raise StataError(102 if not names else 103,
                         "too few variables specified" if not names else "too many variables specified")
    v = names[0]
    x = D.numeric(s, v)
    mask = D.base_mask(s, p) & D.valid(x)
    xs = np.sort(x[mask])
    if len(xs) < 2:
        raise StataError(2000, "no observations")
    return v, xs, lopts, graw


def qnorm(s: "Session", text: str):
    """Quantiles of x against those of the normal with the same mean and standard deviation;
    positions (i - .5)/n (VERIFY: does Stata use i/(n+1)?)."""
    v, xs, lopts, graw = _one_var(s, text, {"grid": 4})
    n = len(xs)
    q = st.norm.ppf((np.arange(1, n + 1) - 0.5) / n) * xs.std(ddof=1) + xs.mean()
    lo, hi = float(min(q.min(), xs.min())), float(max(q.max(), xs.max()))
    opts = graph_options(graw)
    layers = [Layer("scatter", q.tolist(), xs.tolist(), {}, {}, D.var_title(s, v)),
              Layer("line", [lo, hi], [lo, hi], {}, {"lcolor": "gs8"}, "")]
    opts["_xtitle"], opts["_ytitle"] = "Inverse Normal", D.var_title(s, v)
    opts.setdefault("legend", {"off": True})
    return Graph(family="twoway", opts=opts, panels=[Panel("", layers)]), graw


def pnorm(s: "Session", text: str):
    """P_i = Φ((x_i - mean)/sd) against i/(n+1) ([R] diagnostic plots)."""
    v, xs, lopts, graw = _one_var(s, text, {"grid": 4})
    n = len(xs)
    emp = np.arange(1, n + 1) / (n + 1)
    th = st.norm.cdf((xs - xs.mean()) / xs.std(ddof=1))
    opts = graph_options(graw)
    layers = [Layer("scatter", emp.tolist(), th.tolist(), {}, {}, D.var_title(s, v)),
              Layer("line", [0, 1], [0, 1], {}, {"lcolor": "gs8"}, "")]
    opts["_xtitle"], opts["_ytitle"] = "Empirical P[i] = i/(N+1)", f"Normal F[({v}-m)/s]"
    opts.setdefault("legend", {"off": True})
    return Graph(family="twoway", opts=opts, panels=[Panel("", layers)]), graw


# ---------------------------------------------------------------------------
# after regress and anova: rvfplot, rvpplot, avplot, avplots, cprplot, acprplot, lvr2plot
# ([R] regress postestimation diagnostic plots; messages and points: compat 2017)
# ---------------------------------------------------------------------------

_PLOT_OPTS = {"rlopts": 2, "addplot": 3}
_SMOOTH_OPTS = {**_PLOT_OPTS, "lowess": 3, "lsopts": 2, "mspline": 3, "msopts": 2}


def _fit(s: "Session"):
    """The last regression (estimation/regpost.py), if the residual plots apply to it."""
    from ..estimation.regpost import Fit, is_ols, vce_kind
    from ..estimation.results import current
    est = current(s)
    if not is_ols(est):
        raise StataError(301, "last estimates not found")
    if vce_kind(s, est) in ("bootstrap", "svy"):
        raise StataError(198, "option resid not allowed")
    if not est.constant:
        raise StataError(301, "not appropriate after regress, nocons")
    return Fit(s, est)


def _options(text: str, extra: dict = _PLOT_OPTS):
    """(varlist, this command's options, style of the points, graph options as text)."""
    p = parse_standard(text)
    lopts, graw = split_layer_graph(p.options, {**layer_spec(), **extra})
    return p.varlist.strip(), lopts, {k: v for k, v in lopts.items() if k not in extra}, graw


def _style(lopts: dict, name: str) -> dict:
    text = lopts.get(name)
    return split_layer_graph(text, {**layer_spec(), "bands": 1, "n": 1})[0] if isinstance(text, str) else {}


def _plot(s: "Session", layers: list, lopts: dict, graw: dict, xtitle: str, ytitle: str, note: str = "") -> Graph:
    from .twoway import build
    opts = graph_options(graw)
    opts["_xtitle"], opts["_ytitle"] = xtitle, ytitle
    if note:
        opts.setdefault("note", {"lines": [note]})
    opts.setdefault("legend", {"off": True})
    if isinstance(lopts.get("addplot"), str):
        layers = layers + build(s, lopts["addplot"])[0].panels[0].layers
    return Graph(family="twoway", opts=opts, panels=[Panel("", layers)])


def _ref_line(x: np.ndarray, y: np.ndarray, lopts: dict) -> Layer:
    o = [int(np.argmin(x)), int(np.argmax(x))]
    return Layer("line", x[o].tolist(), y[o].tolist(), {}, _style(lopts, "rlopts"), "")


def rvfplot(s: "Session", text: str):
    _v, lopts, style, graw = _options(text)
    f = _fit(s)
    graw.setdefault("yline", "0")
    layers = [Layer("scatter", f.yhat.tolist(), f.e.tolist(), {}, style, "Residuals")]
    return _plot(s, layers, lopts, graw, "Fitted values", "Residuals"), graw


def _model_variable(s: "Session", f, varlist: str) -> tuple[str, int]:
    """The variable of rvpplot, cprplot and acprplot, and the position of its coefficient."""
    if not varlist:
        raise StataError(100, "varlist required")
    if "." in varlist or "#" in varlist:
        raise StataError(101, "factor variables and time-series operators not allowed")
    names = s.expand_varlist(varlist)
    if len(names) > 1:
        raise StataError(103, "too many variables specified")
    j = next((j for j, c in enumerate(f.cols) if c.name == names[0]), None)
    if j is None and not any(c.var == names[0] for t in f.est.terms for c in t.comps):
        raise StataError(398, f"{names[0]} is not in the model")
    return names[0], -1 if j is None else j


def rvpplot(s: "Session", text: str):
    varlist, lopts, style, graw = _options(text)
    f = _fit(s)
    name, _j = _model_variable(s, f, varlist)
    graw.setdefault("yline", "0")
    x = D.numeric(s, name)[f.mask]
    layers = [Layer("scatter", x.tolist(), f.e.tolist(), {}, style, "Residuals")]
    return _plot(s, layers, lopts, graw, D.var_title(s, name), "Residuals"), graw


def _added_column(s: "Session", f, name: str) -> tuple[str, np.ndarray, int]:
    """(name, values, position in X or -1) of the variable of avplot, in the model or not."""
    from ..estimation import fvars
    from ..estimation.postest import _same
    from ..estimation.results import _strip_b
    for j, c in enumerate(f.cols):
        if _same(c.name, name):
            return _strip_b(c.name), f.X[:, j], j
    absent = StataError(398, f"{name} has missing values\nyou must reestimate including {name}")
    try:
        terms = fvars.expand_fv(s.data, name)
    except StataError:
        raise absent from None
    cols = fvars.build_design(s.data, terms, f.mask)
    if len(cols) > 1:
        raise StataError(103, "too many variables specified")
    if fvars.term_missing(s.data, terms)[f.mask].any():
        raise absent
    for j, c in enumerate(f.cols):
        if c.name == cols[0].name:          # an abbreviated name
            return c.name, f.X[:, j], j
    return cols[0].name, cols[0].values, -1


def _avplot(s: "Session", f, name: str, lopts: dict, style: dict, graw: dict) -> tuple[Graph, float, float]:
    from ..core.regdiag import added_variable
    from ..estimation.regpost import vce_kind
    name, x, j = _added_column(s, f, name)
    ex, ey, b = added_variable(f.y, x, f.X if j < 0 else np.delete(f.X, j, axis=1), f.w)
    kind = vce_kind(s, f.est)
    if ex @ ex <= 1e-20 * (x @ x):      # collinear with the model. VERIFY the standard error
        b, se = 0.0, 0.0
    elif j >= 0:
        k = [c is f.cols[j] for c in f.est.cols].index(True)
        se = math.sqrt(f.est.V[k, k])
    else:
        w = np.ones(f.n) if f.w is None else f.w
        r, df, sxx = ey - b * ex, f.est.extra["df_r"] - 1, float(w @ (ex * ex))
        # the slope of the residuals as they are plotted, stored as float (compat 2017)
        b = added_variable(ey.astype(np.float32).astype(float), ex.astype(np.float32).astype(float),
                           np.zeros((f.n, 0)), f.w)[2]
        if kind == "hc" or getattr(f.est, "clustvar", ""):
            raise StataError(198, "OpenDTA: avplot of a variable that is not in the model needs vce(ols) "
                                  "or vce(robust)")
        se = math.sqrt(float(w @ (r * r)) / df / sxx)
        if kind:        # vce(robust)
            sc = w * (ex * r) ** 2 if f.est.wtype == "fweight" else (w * ex * r) ** 2
            se = math.sqrt(float(sc.sum()) * (df + f.X.shape[1] + 1) / df) / sxx
    num = lambda v, fmt="%10.0g": format_value(v, fmt, pad=False).strip()       # noqa: E731
    t = num(b / se, "%9.2f") if se else "."
    note = f"coef = {num(b)}, {'(robust) ' if kind else ''}se = {num(se)}, t = {t}"
    layers = [Layer("scatter", ex.tolist(), ey.tolist(), {}, style, ""), _ref_line(ex, b * ex, lopts)]
    return _plot(s, layers, lopts, graw, f"e( {name} | X )", f"e( {f.est.depvar} | X )", note), b, se


def avplot(s: "Session", text: str):
    varlist, lopts, style, graw = _options(text)
    f = _fit(s)
    if not varlist:
        raise StataError(100, "varlist required")
    if len(varlist.split()) > 1:
        raise StataError(103, "too many variables specified")
    g, b, se = _avplot(s, f, varlist, lopts, style, graw)
    s.r = {"coef": b, "se": se}
    return g, graw


def avplots(s: "Session", text: str):
    _v, lopts, style, graw = _options(text, {**_PLOT_OPTS, "rows": 1, "cols": 1})
    f = _fit(s)
    own = {k: v for k, v in graw.items() if k not in ("name", "saving", "nodraw", "title")}
    kids = [_avplot(s, f, c.name, lopts, style, dict(own))[0] for c in f.cols]
    opts = graph_options(graw)
    opts.update({k: int(lopts[k]) for k in ("rows", "cols") if k in lopts})
    return Graph(family="combine", opts=opts, children=kids), graw


def _smooths(x: np.ndarray, y: np.ndarray, lopts: dict) -> list[Layer]:
    """The lowess and mspline curves of cprplot and acprplot."""
    from ..core.regdiag import median_bands
    out = []
    if lopts.get("lowess") or lopts.get("lsopts"):
        spec = {**layer_spec(), **LOWESS_OPTS}
        lo = split_layer_graph(lopts["lsopts"], spec)[0] if isinstance(lopts.get("lsopts"), str) else {}
        fit = lowess_fit(x, y, float(lo.get("bwidth", 0.8)), bool(lo.get("mean")), bool(lo.get("noweight")))
        o = np.argsort(x, kind="stable")
        out.append(Layer("line", x[o].tolist(), fit[o].tolist(), {},
                         {k: v for k, v in lo.items() if k not in LOWESS_OPTS}, "lowess"))
    if lopts.get("mspline") or lopts.get("msopts"):
        ms = _style(lopts, "msopts")
        kx, ky = median_bands(x, y, int(ms.pop("bands")) if ms.get("bands") else None)
        n = int(ms.pop("n", 10)) + 1
        gx, gy = kx, ky
        if len(kx) > 2:
            from scipy.interpolate import CubicSpline
            gx = np.concatenate([np.linspace(a, b, n, endpoint=False) for a, b in zip(kx, kx[1:])] + [kx[-1:]])
            gy = CubicSpline(kx, ky, bc_type="natural")(gx)     # VERIFY the end conditions
        out.append(Layer("line", gx.tolist(), gy.tolist(), {}, ms, "median spline"))
    return out


def _component_plot(s: "Session", text: str, augmented: bool):
    from ..core.regdiag import ols
    varlist, lopts, style, graw = _options(text, _SMOOTH_OPTS)
    f = _fit(s)
    name, j = _model_variable(s, f, varlist)
    if j < 0:
        raise StataError(398, f"{name} is not in the model")
    x = f.X[:, j]
    if augmented:       # the square of the variable enters the regression
        b, e, _ = ols(np.column_stack([f.X, x * x]), f.y, f.w)
        y = e + b[j] * x + b[-1] * x * x
        title = "Augmented component plus residual"
    else:
        b, e, _ = ols(f.X, f.y, f.w)
        y = e + b[j] * x
        title = "Component plus residual"
    c, r, _ = ols(np.column_stack([x, np.ones(f.n)]), y, f.w)
    layers = [Layer("scatter", x.tolist(), y.tolist(), {}, style, ""), _ref_line(x, y - r, lopts), *_smooths(x, y, lopts)]
    return _plot(s, layers, lopts, graw, D.var_title(s, name), title), graw


def cprplot(s: "Session", text: str):
    return _component_plot(s, text, False)


def acprplot(s: "Session", text: str):
    return _component_plot(s, text, True)


def lvr2plot(s: "Session", text: str):
    from ..estimation.postest import predict_values
    from ..estimation.regpost import is_ols, vce_kind
    from ..estimation.results import current
    varlist, lopts, style, graw = _options(text)
    if varlist:
        raise StataError(101, "varlist not allowed")
    est = current(s)
    if is_ols(est):
        kind = vce_kind(s, est)
        if kind == "robust":
            raise StataError(198, "leverage plot not available after robust estimation")
        if kind:
            raise StataError(198, "option hat not allowed")
    f = _fit(s)
    h = predict_values(s, est, "hat")[f.mask]
    x = f.e ** 2 / float(f.e @ f.e)
    graw.setdefault("yline", f"{float(h.mean())!r}")
    graw.setdefault("xline", f"{float(x.mean())!r}")
    layers = [Layer("scatter", x.tolist(), h.tolist(), {}, style, "")]
    return _plot(s, layers, lopts, graw, "Normalized residual squared", "Leverage"), graw


# ---------------------------------------------------------------------------
# marginsplot
# ---------------------------------------------------------------------------

def marginsplot(s: "Session", text: str):
    """Margins and intervals of the last margins. With at() varying one
    variable, it goes on the x axis; otherwise, the factor levels."""
    info = getattr(s, "_margins_plot", None)
    if not info:
        raise StataError(301, "previous command was not margins")   # VERIFY
    p = parse_standard(text)
    lopts, graw = split_layer_graph(p.options, {**layer_spec(), "noci": 4, "recast": 6, "recastci": 7,
                                                "xdimension": 4, "plotdimension": 4, "allxlabels": 4})
    res = info["results"]
    vals, lo, hi = info["vals"], info["lo"], info["hi"]
    ats = info["ats"]
    varying = [k for k in (ats[0] if ats else {}) if len({a.get(k) for a in ats}) > 1] if len(ats) > 1 else []
    series: dict[str, list] = {}
    xlabels: dict = {}
    if varying:
        xv = varying[0]
        for i, (head, lab, at_lab) in enumerate(res):
            key = f"{head}={lab}" if head else (lab if info["dydx"] else "")
            x = ats[int(at_lab) - 1][xv] if at_lab else 0.0
            series.setdefault(key, []).append((x, vals[i], lo[i], hi[i]))
        xtitle = xv
    else:
        heads = [h for h, _l, _a in res]
        two = [h for h in heads if "#" in h]
        positions: dict = {}
        for i, (head, lab, at_lab) in enumerate(res):
            if two and "#" in head:
                a, b_ = lab.split("#", 1)
                key = f"{head.split('#')[1]}={b_}"
                xkey = a
            else:
                key = ""
                xkey = lab if not head else lab
            if xkey not in positions:
                positions[xkey] = len(positions)
                xlabels[positions[xkey]] = xkey
            series.setdefault(key, []).append((float(positions[xkey]), vals[i], lo[i], hi[i]))
        xtitle = (two[0].split("#")[0] if two else (heads[0] if heads and heads[0] else ""))
    layers = []
    pal = 0
    for key, pts in series.items():
        pts.sort()
        xs = [q[0] for q in pts]
        layers.append(Layer("connected", xs, [q[1] for q in pts], {}, {"_pal": pal}, key or info["title"]))
        if not lopts.get("noci"):
            layers.append(Layer("rcap", xs, [q[2] for q in pts], {"y2": [q[3] for q in pts]}, {"_pal": pal}, ""))
        pal += 1
    opts = graph_options(graw)
    lev = info["level"]
    ttl = info["title"].title().replace("Of", "of")
    opts.setdefault("title", {"lines": [f"{ttl} with {lev:g}% CIs"]})
    ylab = info["expr"].split(",")[0]
    if info["dydx"]:
        ylab = f"Effects on {ylab}"
    opts["_ytitle"] = ylab
    opts["_xtitle"] = xtitle
    if xlabels:
        opts.setdefault("xlabel", {"ticks": [[float(k), v] for k, v in xlabels.items()]})
    if len(series) <= 1:
        opts.setdefault("legend", {"off": True})
    return Graph(family="twoway", opts=opts, panels=[Panel("", layers)]), graw
