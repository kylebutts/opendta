"""Diagnostics of a linear regression ([R] regress postestimation, [R] regress postestimation
time series, [R] regress postestimation diagnostic plots, [R] esize): functions of arrays and
numbers, without the session and without printing. NaN is a value that does not exist."""

from __future__ import annotations

import math

import numpy as np

from ..lazy import lazy

# imported on first use (start-up time; see opendta/lazy.py)
st = lazy("scipy.stats")
opt = lazy("scipy.optimize")


def ols(X: np.ndarray, y: np.ndarray, w: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, int]:
    """Coefficients, residuals and rank of a (weighted) least-squares fit. The columns are scaled
    to unit length first, so that the rank does not depend on their units."""
    if X.shape[1] == 0:
        return np.zeros(0), y.copy(), 0
    r = np.ones(len(y)) if w is None else np.sqrt(w)
    A = X * r[:, None]
    scale = np.sqrt((A * A).sum(axis=0))
    scale[scale == 0] = 1.0
    b, _, rank, _ = np.linalg.lstsq(A / scale, y * r, rcond=1e-10)
    b = b / scale
    return b, y - X @ b, int(rank)


# ---------------------------------------------------------------------------
# heteroskedasticity
# ---------------------------------------------------------------------------

def score_test(e: np.ndarray, Z: np.ndarray, w: np.ndarray, sigma2: float, kind: str = "normal") -> dict:
    """Breusch-Pagan / Cook-Weisberg test that the variance does not depend on the columns of Z.
    `w` adds up to the number of observations and `sigma2` is the ML estimate of the variance.
    kind: normal (half the model sum of squares), iid (N R2, Koenker) or fstat (Wooldridge)."""
    u = e * e / sigma2
    N = w.sum()
    # centered, so that no large sums are subtracted (compat 0802: chi2 close to zero)
    uc = u - w @ u / N
    Zc = Z - (w @ Z) / N
    keep = [j for j in range(Z.shape[1]) if np.ptp(Z[:, j]) > 0]
    b, r, df = ols(Zc[:, keep], uc, w)
    ess = float((w * uc) @ (uc - r))
    if kind == "normal":
        chi2 = ess / 2
        return {"chi2": chi2, "df": df, "p": float(st.chi2.sf(chi2, df)) if df else math.nan}
    r2 = ess / float(w @ (uc * uc))
    if kind == "iid":
        chi2 = N * r2
        return {"chi2": chi2, "df": df, "p": float(st.chi2.sf(chi2, df)) if df else math.nan}
    df_r = N - df - 1
    F = (r2 / df) / ((1 - r2) / df_r)
    return {"F": F, "df": df, "df_r": df_r, "p": float(st.f.sf(F, df, df_r))}


def adjust_pvalues(p: np.ndarray, method: str) -> np.ndarray:
    """p-values adjusted for the tests that exist (not NaN). Holm's are p (m - rank + 1), not made
    monotone, as Stata reports them (compat 2015)."""
    m = int(np.sum(~np.isnan(p)))
    if method == "bonferroni":
        q = p * m
    elif method == "sidak":
        q = 1 - (1 - p) ** m
    elif method == "holm":
        order = np.argsort(p, kind="stable")           # NaN goes last
        rank = np.empty(len(p))
        rank[order] = np.arange(1, len(p) + 1)
        q = p * (m - rank + 1)
    else:
        return p
    return np.minimum(q, 1.0)


def im_test(e: np.ndarray, X: np.ndarray) -> dict:
    """Cameron and Trivedi's decomposition of the information matrix test, and White's test.
    X are the regressors without the constant; the auxiliary regressions have one even when the
    model does not (compat 2015)."""
    n = len(e)
    one = np.ones((n, 1))
    s2 = float(e @ e) / n

    def nr2(y: np.ndarray, Z: np.ndarray) -> tuple[float, int]:
        _, r, rank = ols(Z, y)
        return n * float(y @ (y - r)) / float(y @ y), rank

    k = X.shape[1]
    cross = [X[:, i] * X[:, j] for i in range(k) for j in range(i, k)]
    Z = np.column_stack([X, *cross])
    # centered: with the constant, the fit is the same and the rank is safer
    Z = Z - Z.mean(axis=0)
    h, df_h = nr2(e ** 2 - s2, Z)
    sk, df_s = nr2(e ** 3 - 3 * s2 * e, np.hstack([X, one]))
    ku, df_k = nr2(e ** 4 - 6 * s2 * e ** 2 + 3 * s2 ** 2, one)
    df_s -= 1
    out = {"chi2_h": h, "df_h": df_h, "chi2_s": sk, "df_s": df_s, "chi2_k": ku, "df_k": df_k,
           "chi2_t": h + sk + ku, "df_t": df_h + df_s + df_k}
    for t in "hskt":
        out[f"p_{t}"] = float(st.chi2.sf(out[f"chi2_{t}"], out[f"df_{t}"]))
    return out


# ---------------------------------------------------------------------------
# effect sizes
# ---------------------------------------------------------------------------

def _ncf_bound(F: float, df1: float, df2: float, target: float) -> float:
    """Noncentrality with P(F' <= F) = target; NaN if even the central F is below the target."""
    if not st.f.cdf(F, df1, df2) > target:
        return math.nan
    g = lambda lam: float(st.ncf.cdf(F, df1, df2, lam)) - target        # noqa: E731
    hi = max(1.0, F * df1)
    while g(hi) > 0:
        hi *= 2
    return float(opt.brentq(g, 0.0, hi, xtol=1e-12 * hi, rtol=1e-13))


def effect_size(F: float, df1: float, df2: float, level: float) -> dict:
    """Eta-squared and omega-squared of a term from its F test, with the limits that come from
    the noncentral F distribution ([R] esize)."""
    nan = math.nan
    if not df1:                                 # nothing is estimated (compat 2015)
        eta = nan if math.isnan(F) else 0.0
        return {"eta2": eta, "lb_eta2": nan, "ub_eta2": nan, "omega2": 0.0, "lb_omega2": nan, "ub_omega2": nan}
    omega = lambda x: x if math.isnan(x) else max(0.0, x - df1 / df2 * (1 - x))       # noqa: E731
    eta = F * df1 / (F * df1 + df2)
    tail = (1 - level / 100) / 2
    lims = []
    for target in (1 - tail, tail):
        lam = _ncf_bound(F, df1, df2, target)
        lims.append(lam / (lam + df1 + df2 + 1))
    return {"eta2": eta, "lb_eta2": lims[0], "ub_eta2": lims[1],
            "omega2": omega(eta), "lb_omega2": omega(lims[0]), "ub_omega2": omega(lims[1])}


# ---------------------------------------------------------------------------
# serial correlation and ARCH effects
# ---------------------------------------------------------------------------

def arch_lm(e2: np.ndarray, L: np.ndarray) -> float:
    """Engle's LM test: N R2 of the squared residuals on their lags, the columns of L; the
    observations without all the lags are left out. NaN when nothing is left to test."""
    ok = ~np.isnan(L).any(axis=1)
    y, Z = e2[ok], np.column_stack([L[ok], np.ones(int(ok.sum()))])
    if len(y) < 2:
        return math.nan
    _, r, _ = ols(Z, y)
    d = y - y.mean()
    return len(y) * (1 - float(r @ r) / float(d @ d))


def serial_test(e: np.ndarray, L: np.ndarray, X: np.ndarray, *, constant: bool = True, zero: bool = True,
                robust: bool = False) -> dict:
    """The two tests of serial correlation that regress the residuals on their lags (the columns
    of L) and on the regressors X (the constant included): lm = N R2 (Breusch-Godfrey) and wald,
    the chi2 of the lags (Durbin's alternative, robust or not). Lags that do not exist are 0,
    or the observation is left out if `zero` is false."""
    p = L.shape[1]
    if zero:
        L = np.nan_to_num(L)
    else:
        ok = ~np.isnan(L).any(axis=1)
        e, L, X = e[ok], L[ok], X[ok]
    Z = np.column_stack([L, X])
    n = len(e)
    b, r, rank = ols(Z, e)
    d = e - e.mean() if constant else e
    df_r = n - rank
    XX = np.linalg.pinv(Z.T @ Z)
    if robust:
        V = XX @ ((Z * (r * r)[:, None]).T @ Z) @ XX * (n / df_r if df_r > 0 else math.nan)
    else:
        V = XX * (float(r @ r) / df_r if df_r > 0 else math.nan)
    wald = float(b[:p] @ np.linalg.solve(V[:p, :p], b[:p])) if df_r > 0 else math.nan
    return {"lm": n * (1 - float(r @ r) / float(d @ d)), "wald": wald, "n": n, "df_r": df_r}


# ---------------------------------------------------------------------------
# influence
# ---------------------------------------------------------------------------

def dfits(rstudent: np.ndarray, h: np.ndarray) -> np.ndarray:
    return rstudent * np.sqrt(h / (1 - h))


def welsch(rstudent: np.ndarray, h: np.ndarray, n: float) -> np.ndarray:
    return rstudent * np.sqrt(h * (n - 1)) / (1 - h)


def covratio(rstandard: np.ndarray, h: np.ndarray, n: float, k: int) -> np.ndarray:
    return ((n - k - rstandard ** 2) / (n - k - 1)) ** k / (1 - h)


def dfbeta(rstudent: np.ndarray, h: np.ndarray, u: np.ndarray) -> np.ndarray:
    """DFBETA of a regressor; u are its residuals on the other regressors."""
    return rstudent * u / np.sqrt(float(u @ u) * (1 - h))


# ---------------------------------------------------------------------------
# predictions within limits
# ---------------------------------------------------------------------------

def interval_predictions(xb: np.ndarray, s: float, a: np.ndarray, b: np.ndarray) -> dict:
    """pr, e and ystar: the probability that xb + u falls in (a, b), its mean given that it does,
    and the mean of the value censored at a and b, for normal u with standard deviation s.
    a = -inf and b = inf are open limits."""
    with np.errstate(invalid="ignore", divide="ignore"):
        za, zb = (a - xb) / s, (b - xb) / s
        za = np.where(np.isinf(a), a, za)
        zb = np.where(np.isinf(b), b, zb)
        pa, pb = st.norm.cdf(za), st.norm.cdf(zb)
        pr = pb - pa
        e = xb - s * (st.norm.pdf(zb) - st.norm.pdf(za)) / pr
        low = np.where(np.isinf(a), 0.0, pa * np.where(np.isinf(a), 0.0, a))
        high = np.where(np.isinf(b), 0.0, st.norm.sf(zb) * np.where(np.isinf(b), 0.0, b))
        ystar = low + pr * e + high
    return {"pr": pr, "e": e, "ystar": ystar}


# ---------------------------------------------------------------------------
# plots
# ---------------------------------------------------------------------------

def added_variable(y: np.ndarray, x: np.ndarray, X: np.ndarray, w: np.ndarray | None = None):
    """Residuals of x and of y on the other regressors X, and the slope between them, which is the
    coefficient of x in the full model."""
    ex = ols(X, x, w)[1]
    ey = ols(X, y, w)[1]
    ww = np.ones(len(y)) if w is None else w
    return ex, ey, float((ww * ex) @ ey) / float((ww * ex) @ ex)


def median_bands(x: np.ndarray, y: np.ndarray, bands: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Medians of x and y in bands of equal width of x ([G-2] graph twoway mspline)."""
    n = len(x)
    if bands is None:
        bands = max(min(round(10 * math.log10(n)), round(math.sqrt(n))), min(2, n))
    lo, hi = float(x.min()), float(x.max())
    if hi == lo:
        return np.array([lo]), np.array([float(np.median(y))])
    g = np.minimum(((x - lo) / (hi - lo) * bands).astype(int), bands - 1)
    ids = np.unique(g)
    return (np.array([np.median(x[g == i]) for i in ids]), np.array([np.median(y[g == i]) for i in ids]))
