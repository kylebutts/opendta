"""mi estimate ([MI] mi estimate): fits the model on each imputation and combines the results by
Rubin's rules."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import numpy as np

from ..core import missing as M
from ..core.errors import StataError
from ..lang.syntax import match_options
from ..lazy import lazy
from .mi import _with_data, dataset_m, nimp, require_mi
from .results import abbrev, g9

if TYPE_CHECKING:
    from ..session import Session

# imported on first use (start-up time; see opendta/lazy.py)
st = lazy("scipy.stats")

SYS = M.SYSMISS


def _df_barnard_rubin(r, Mn: int, nu_c: float | None):
    """Degrees of freedom for a relative variance increase r > 0: Rubin's in large samples, with the
    small-sample correction of Barnard and Rubin (1999) when nu_c is given."""
    df = (Mn - 1) * (1 + 1 / r) ** 2
    if nu_c is None:
        return df
    return 1 / (1 / df + (nu_c + 3) * (1 + r) / (nu_c * (nu_c + 1)))


def _df_equal_fmi(r: float, k: int, Mn: int, nu_c: float | None) -> float:
    """Denominator degrees of freedom of the equal-FMI F test of k coefficients ([MI] mi estimate,
    Methods and formulas): Li, Raghunathan and Rubin (1991) or, with nu_c, Reiter (2007)."""
    t = k * (Mn - 1)
    if t <= 4:
        return (k + 1) * _df_barnard_rubin(r, Mn, nu_c) / 2
    if nu_c is None:
        return 4 + (t - 4) * (1 + (1 - 2 / t) / r) ** 2
    a = r * t / (t - 2)
    v = (nu_c + 1) / (nu_c + 3) * nu_c
    c1, c2 = v - 2 * (1 + a), v - 4 * (1 + a)
    z = 1 / c2 + (a ** 2 * c1 / ((1 + a) ** 2 * c2)
                  + 8 * a ** 2 * c1 / ((1 + a) * c2 ** 2) + 4 * a ** 2 / ((1 + a) * c2)
                  + 4 * a ** 2 / (c2 * c1) + 16 * a ** 2 * c1 / c2 ** 3
                  + 8 * a ** 2 / c2 ** 2) / (t - 4)
    return 4 + 1 / z


def mi_estimate(s: "Session", opts: str, cmd: str) -> None:
    from .results import Estimates, post
    require_mi(s)
    ds = s.data
    o = match_options(opts, {"level": 1, "dots": 3, "noisily": 1, "nosmall": 5, "vartable": 4,
                             "imputations": 3, "cmdok": 5, "post": 4, "mcerror": 3, "dftable": 3}) \
        if opts.strip() else {}
    M_ = nimp(ds)
    if M_ < 2:
        raise StataError(2000, "insufficient imputations")   # VERIFY
    ms = list(range(1, M_ + 1))
    if isinstance(o.get("imputations"), str):
        from ..lang.words import parse_numlist
        ms = [int(v) for v in parse_numlist(o["imputations"])]
    out = s.output
    bs, Vs, Ns, dfr, es = [], [], [], [], []
    names = eqs = rows = None
    title, cmdname, vce = "", "", ""
    for m in ms:
        sub = dataset_m(ds, m)
        with _with_data(s, sub):
            if not o.get("noisily"):
                out.quiet_depth += 1
            try:
                rc = s.run(cmd, echo=False)
            finally:
                if not o.get("noisily"):
                    out.quiet_depth -= 1
            if rc:
                raise StataError(rc, "")
            e = s.e
            if "b" not in e:
                raise StataError(301, "estimation command required")   # VERIFY
            b = e["b"].data.ravel().copy()
            V = e["V"].data.copy()
            if names is None:
                names = list(e["b"].colnames)
                eqs = list(getattr(e["b"], "coleq", []) or ["_"] * len(names))
                rows = getattr(s._estimates, "rows", None)
                title = str(e.get("title", "") or "")
                cmdname = str(e.get("cmd", "") or "")
                vce = str(e.get("vce", "") or "")
            es.append(dict(e))
            bs.append(b)
            Vs.append(V)
            Ns.append(float(e.get("N", SYS)))
            dfr.append(float(e["df_r"]) if isinstance(e.get("df_r"), float) else None)
    Mn = len(ms)
    Bm = np.array(bs)
    Q = Bm.mean(axis=0)
    W = np.mean(Vs, axis=0)
    dev = Bm - Q
    B = dev.T @ dev / (Mn - 1)
    T = W + (1 + 1 / Mn) * B
    k = Q.size
    wdiag = np.diag(W)
    bdiag = np.diag(B)
    tdiag = np.diag(T)
    keep = wdiag > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(keep, (1 + 1 / Mn) * bdiag / wdiag, 0.0)
        small = dfr[0] is not None and not o.get("nosmall")
        nu_c = min(dfr) if small else None      # the smallest e(df_r) of the imputations
        df = _df_barnard_rubin(r, Mn, nu_c)
        if small:
            # Barnard and Rubin (1999, 953); compat 1201
            fmi = np.where(keep & (r > 0), 1 - (df + 1) / (df + 3) * (nu_c + 3) / (nu_c + 1) / (1 + r), 0.0)
        else:
            fmi = np.where(keep & (r > 0), (r + 2 / (df + 3)) / (r + 1), 0.0)
    # average RVI: tr(B W^-1)(1 + 1/M)/k, not the mean of the RVIs of the coefficients (compat 1201)
    kept = np.nonzero(keep)[0]
    rvi = SYS
    if kept.size:
        ix = np.ix_(kept, kept)
        rvi = float((1 + 1 / Mn) * np.trace(B[ix] @ np.linalg.pinv(W[ix])) / kept.size)
    # model test of the slopes (equal FMI)
    sl = [i for i in range(k) if names[i] != "_cons" and keep[i] and not names[i].startswith(("o.", "b."))
          and "b." not in names[i] and eqs[i] in (eqs[0], "_")]
    if cmdname in ("mlogit",):
        sl = [i for i in range(k) if names[i] != "_cons" and keep[i] and "b." not in names[i]]
    kk = len(sl)
    F = df1 = df2 = pF = rbar = SYS
    if kk:
        Ws, Bs = W[np.ix_(sl, sl)], B[np.ix_(sl, sl)]
        rbar = (1 + 1 / Mn) * np.trace(Bs @ np.linalg.inv(Ws)) / kk
        Tt = (1 + rbar) * Ws
        F = float(Q[sl] @ np.linalg.solve(Tt, Q[sl])) / kk
        with np.errstate(divide="ignore"):
            df2 = float(_df_equal_fmi(rbar, kk, Mn, nu_c))
        df1 = kk
        pF = float(st.f.sf(F, df1, df2))
    N = float(np.mean(Ns))
    level = float(o["level"]) if o.get("level") else float(s.settings.get("level", "95"))
    est = Estimates(cmdname, names and "", names, Q, T, int(N), "t", None)
    est.eqnames = eqs
    est.level = level
    est.vcetype = ""
    est.mi = {"df": df, "r": r, "fmi": fmi, "M": Mn, "small": small, "nu_c": nu_c, "rvi": rvi, "F": F, "df1": df1,
              "df2": df2, "pF": pF, "N": N, "title": title, "vce": vce, "W": W, "B": B, "rows": rows}
    est.display = display_mi
    # the depvar comes from the command line (first word after the command name)
    est.depvar = cmd.split()[1] if len(cmd.split()) > 1 else ""
    combined = {"M": Mn, "Ns": Ns, "df_c": nu_c if small else SYS, "df_r": df2, "df_m": df1, "F": F, "rvi_F": rbar, "p": pF,
              "rvi": rvi, "fmi": fmi, "df": df, "r": r, "keep": keep, "W": W, "B": B, "level": level, "ms": ms,
              "vce": vce, "small": small}
    scalars, macros, mats = _results(est, es, cmd.strip(), opts.strip(), combined, bool(o.get("post")))
    post(s, est, scalars, macros, np.zeros(ds.nobs, dtype=bool), extra_mats=mats)
    if not o.get("post"):      # the combined estimates are only in e(b_mi) and e(V_mi)
        for name in ("b", "V"):
            del s.e[name]
        est.no_b = True
    s.data.esample = None
    display_mi(s, est)


# order in which Stata lists the results of the command itself after mi estimate, and the ones it
# always sets to missing (compat 2010 and 2014: regress, logit and ologit; VERIFY the others)
_SCALARS = ("p df_m ic ll rmse mss r2 rss k_autoCns version converged k_dv k rc k_eq_model N_cd N df_r r2_a k_aux "
            "N_cds ll_0 r2_p rank F chi2 k_cat N_cdf k_eq").split()
_MACROS = ("cmdline technique user crittype opt depvar singularHmethod ml_method chi2type marginsprop marginsnotok title "
           "depvar_outcomes marginsderiv model vce marginsdefault which").split()
_MATS = "ilog rules gradient mns cat".split()
_ALWAYS_MISSING = ("df_m", "rank", "ll_0")
_MOVED = ("estat_cmd", "marginsok", "predict")      # stored as e(_estat_cmd_mi)...
_DROPPED = ("cmd", "properties", "b", "V", *_MOVED)


def _results(est, es: list[dict], cmd: str, opts: str, x: dict, posted: bool) -> tuple[list, list, list]:
    """e() of mi estimate: the results of the command that do not vary between imputations, and the
    combined ones, in Stata's order."""
    from ..commands.matrix import Matrix
    first = es[0]

    def ordered(names, order):
        return sorted(names, key=lambda n: order.index(n) if n in order else len(order))
    sc = ordered([n for n, v in first.items() if isinstance(v, float)], _SCALARS)
    vary = [n for n in sc if any(e.get(n) != first[n] for e in es)]
    own = [(n, SYS if n in vary or n in _ALWAYS_MISSING else first[n]) for n in sc]
    mc = ordered([n for n, v in first.items() if isinstance(v, str) and n not in _DROPPED], _MACROS)
    mt = ordered([n for n, v in first.items() if isinstance(v, Matrix) and n not in _DROPPED], _MATS)
    mvary = [n for n in mt if any(n not in e or not np.array_equal(e[n].data, first[n].data) for e in es)]
    dfs, Ns = x["df"][x["keep"]], x["Ns"]

    def num(v):
        return float(v) if np.isfinite(v) else SYS
    head = [("_dfnote_mi", 0.0)]
    tail = [("mcerror_mi", 0.0), ("N_min_mi", min(Ns)), ("N_max_mi", max(Ns)), ("cilevel_mi", x["level"])]
    reparm = [("reparm_rc_mi", SYS)]
    kexp, vary_s = [("k_exp_mi", 0.0)], [("esampvary_mi", float(min(Ns) != max(Ns)))]
    core = [("M_mi", float(x["M"])), ("N_mi", float(np.mean(Ns))), ("df_c_mi", x["df_c"]), ("df_r_mi", x["df_r"]),
            ("df_m_mi", float(x["df_m"])), ("F_mi", x["F"]), ("rvi_avg_F_mi", x["rvi_F"]), ("ufmi_mi", 0.0),
            ("p_mi", x["p"]), ("rvi_avg_mi", x["rvi"]), ("fmi_max_mi", float(np.max(x["fmi"][x["keep"]], initial=0.0))),
            ("df_max_mi", num(np.max(dfs, initial=0.0))), ("df_avg_mi", num(np.mean(dfs))),
            ("df_min_mi", num(np.min(dfs, initial=np.inf)))]
    keq = [("k_eq_model_mi", 1.0)]
    if posted:
        core = keq + [("caller_mi", 14.0)] + core[::-1]
        keq = []
    if x["small"]:
        combined = head + tail + kexp + reparm + vary_s + core + keq
    else:
        combined = head + kexp + vary_s + core + keq + reparm + tail[::-1]
    name = str(first.get("cmd", ""))
    sep = f", {opts}: " if opts else ": "
    mi = [("cmdline_mi", f"mi estimate {sep}{cmd}")]
    if not posted:
        mi += [(f"_{n}_mi", str(first.get(n, ""))) for n in _MOVED]
    mi += [("mi", "mi"), *([] if posted else [("cmd", "mi estimate")]), ("ecmd_mi", name), ("cmd_mi", name),
           ("prefix_mi", "mi estimate"), ("title_mi", "Multiple-imputation estimates"), ("wvce_mi", x["vce"]),
           ("modeltest_mi", "Equal FMI"), ("dfadjust_mi", "Small sample" if x["small"] else "Large sample"),
           ("rc_mi", " ".join("0" for _ in x["ms"])), ("m_est_mi", " ".join(map(str, x["ms"]))),
           ("m_mi", " ".join(map(str, x["ms"]))), ("names_vvm_mi", " ".join(sorted(mvary))),
           ("names_vvs_mi", " ".join(vary))]
    cmdm = [(n, first[n]) for n in mc]
    macros = mi + cmdm
    if posted:
        macros = [("prefix", "mi estimate"), ("cmd", name)] + cmdm[::-1] + mi[::-1] + [("properties", "b V")]
    nm = list(est.names)

    def row(v):
        return Matrix(np.asarray(v, dtype=float).reshape(1, -1), ["r1"], list(nm))
    r, fmi = x["r"], x["fmi"]
    own_mats = [(n, Matrix(np.array([[SYS]])) if n in mvary else first[n]) for n in mt]
    mats = [("b_mi", row(est.b)), ("V_mi", Matrix(np.array(est.V), nm, list(nm))), ("B_mi", Matrix(x["B"], nm, list(nm))),
            ("W_mi", Matrix(x["W"], nm, list(nm))), ("df_mi", row(np.where(np.isfinite(x["df"]), x["df"], SYS))),
            ("rvi_mi", row(r)), ("pise_mi", row(100 * (np.sqrt(1 + r) - 1))), ("fmi_mi", row(fmi)),
            ("re_mi", row(1 / (1 + fmi / x["M"])))]
    if posted:
        mats.reverse()
    return own + combined, macros, mats + own_mats


def display_mi(s: "Session", est, *, header: bool = True, table: bool = True, level=None, **_kw) -> None:
    out = s.output
    X = est.mi
    lev = level or est.level
    if header:
        def right(left, lab, val):
            out.write(f"{left:<48}{lab:<18}= ", "text")
            out.write(f"{val:>10}\n", "result")
        keep = np.diag(X["W"]) > 0
        out.write("\n", "text")
        right("Multiple-imputation estimates", "Imputations", f"{X['M']:,}")
        right(X["title"], "Number of obs", f"{int(round(X['N'])):,}")
        right("", "Average RVI", f"{X['rvi']:.4f}")
        right("", "Largest FMI", f"{np.max(X['fmi'][keep]):.4f}")
        if X["small"]:
            right("", "Complete DF", f"{int(X['nu_c']):,}")
        dfs = X["df"][keep]

        def dfv(v):
            return f"{v:,.2f}" if np.isfinite(v) else "."
        left = "DF adjustment:" + f"{'Small sample' if X['small'] else 'Large sample':>15}"
        right(left, "DF:     min", dfv(np.min(dfs)))
        right("", "        avg", dfv(np.mean(dfs)))
        right("", "        max", dfv(np.max(dfs)))
        vce = {"ols": "OLS", "oim": "OIM", "robust": "Robust", "cluster": "Robust", "opg": "OPG"}.get(
            X["vce"].lower(), X["vce"].upper() if X["vce"] else "OLS")
        if X["F"] < SYS:
            right("Model F test:" + f"{'Equal FMI':>16}", f"F({int(X['df1']):>4},{X['df2']:>7.1f})",
                  f"{X['F']:.2f}")
            right("Within VCE type:" + f"{vce:>13}", "Prob > F", f"{X['pF']:.4f}")
        else:
            out.write("Within VCE type:" + f"{vce:>13}\n", "text")
        out.write("\n", "text")
    if not table:
        return
    se = np.sqrt(np.maximum(np.diag(est.V), 0))
    ci = f"[{lev:g}% Conf. Interval]"
    out.write("-" * 78 + "\n", "text")
    out.write(f"{est.depvar[:12]:>12} |      Coef.   Std. Err.      t    P>|t|     {ci:>20}\n", "text")
    out.write("-" * 13 + "+" + "-" * 64 + "\n", "text")
    a = 1 - lev / 100
    eq_prev = None
    cut = [bool(re.fullmatch(r"cut\d+", q)) for q in est.eqnames]      # shown as /cut1 (compat 2014)
    multi = len({q for q, c in zip(est.eqnames, cut) if not c}) > 1
    # with factor variables, the rows of the command's own table: header, levels and blank lines
    fv = [r for r in X["rows"] or [] if r.kind in ("header", "blank", "coef", "omitted", "base")]
    if any(r.kind == "header" for r in fv) and not multi and not any(cut):
        lines = [(None if r.kind in ("header", "blank") else est.names.index(r.name or r.label.strip()), r.label)
                 for r in fv]
    else:
        lines = list(enumerate(est.names))
    for i, nm in lines:
        if i is None:
            out.write(f"{abbrev(nm):>12} |\n", "text")
            continue
        if cut[i]:
            if i and not cut[i - 1]:
                out.write("-" * 13 + "+" + "-" * 64 + "\n", "text")
            nm = "/" + est.eqnames[i]
        elif multi and est.eqnames[i] != eq_prev:
            if eq_prev is not None:
                out.write("-" * 13 + "+" + "-" * 64 + "\n", "text")
            out.write(f"{est.eqnames[i][:12]:<12} |\n", "result")
            eq_prev = est.eqnames[i]
        lab = nm
        out.write(f"{abbrev(lab):>12} |", "text")
        b, sd, d = est.b[i], se[i], X["df"][i]
        if sd <= 0 or not np.isfinite(sd):
            out.write("          0  (omitted)\n" if "o." in nm or "b." in nm else
                      f"  {g9(b):>9}          .        .       .            .           .\n", "result")
            continue
        tv = b / sd
        dd = d if np.isfinite(d) else 1e12
        p = float(2 * st.t.sf(abs(tv), dd))
        c = float(st.t.ppf(1 - a / 2, dd))
        out.write(f"  {g9(b):>9}  {g9(sd):>9}  {tv:>7.2f}  {p:>6.3f}    {g9(b - c * sd):>9}   {g9(b + c * sd):>9}\n",
                  "result")
    out.write("-" * 78 + "\n", "text")
