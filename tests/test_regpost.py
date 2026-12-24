"""Postestimation after regress: the examples of the manual ([R] regress postestimation time
series, [R] regress postestimation), closed forms and the messages checked in cases 2015 to 2017."""

import numpy as np
import pytest

from opendta.core import regdiag

# Klein (1950), 1920 to 1941: the data of the examples of [R] regress postestimation time series
CONSUMP = [39.8, 41.9, 45, 49.2, 50.6, 52.6, 55.1, 56.2, 57.3, 57.8, 55, 50.9, 45.6, 46.5, 48.7, 51.3, 57.7, 58.7,
           57.5, 61.6, 65, 69.7]
WAGEGOVT = [2.2, 2.7, 2.9, 2.9, 3.1, 3.2, 3.3, 3.6, 3.7, 4, 4.2, 4.8, 5.3, 5.6, 6, 6.1, 7.4, 6.7, 7.7, 7.8, 8, 8.5]


@pytest.fixture
def klein(run):
    rows = "\n".join(f"{1920 + i} {c} {w}" for i, (c, w) in enumerate(zip(CONSUMP, WAGEGOVT)))
    run(f"clear\ninput yr consump wagegovt\n{rows}\nend\ntsset yr\nquietly regress consump wagegovt")
    return run


@pytest.fixture
def data(run):
    run("""clear
set seed 1
set obs 40
gen x = round(10 * runiform(), .1)
gen z = round(5 * runiform(), .1)
gen g = 1 + mod(_n, 3)
gen y = 2 + x - z + (g == 2) + round((1 + x / 5) * rnormal(), .01)
quietly regress y x z i.g""")
    return run


def values(run, name):
    return run.session.data.get(name).data


# --- examples of the manual -------------------------------------------------

def test_manual_durbinalt(klein):
    out = klein("estat durbinalt, small")
    assert "35.035           (  1,   19 )              0.0000" in out
    out = klein("quietly regress consump wagegovt L.consump L2.consump\nestat durbinalt, small lags(1/2)")
    assert "0.080           (  1,   15 )              0.7805" in out
    assert "0.260           (  2,   14 )              0.7750" in out


def test_manual_bgodfrey(klein):
    out = klein("estat bgodfrey, small lags(1)")
    assert "14.264           (  1,   19 )              0.0013" in out
    out = klein("quietly regress consump wagegovt L.consump L2.consump\nestat bgodfrey, small lags(1/2)")
    assert "0.107" in out and "0.7484" in out and "0.358" in out and "0.7056" in out


def test_manual_archlm(klein):
    out = klein("estat archlm, lags(1 2 3)")
    assert [ln.split()[2] for ln in out.splitlines() if "|" in ln and ln.split()[0].isdigit()] == \
        ["5.543", "9.431", "9.039"]


def test_manual_effect_sizes():
    """The table of [R] regress postestimation, example 7, from its sums of squares."""
    s2 = 87568400.9 / 185
    want = {(12346897.6, 3): (.1235736, .0399862, .2041365, .1093613, .0244184, .1912306),
            (7298536.6, 1): (.0769345, .0193577, .1579213, .0719449, .0140569, .1533695),
            (8749453.3, 2): (.0908394, .0233037, .1700334, .0810106, .0127448, .1610608)}
    for (ss, df), v in want.items():
        got = regdiag.effect_size(ss / df / s2, df, 185, 95)
        assert np.allclose(list(got.values()), v, atol=6e-7)


# --- closed forms -----------------------------------------------------------

def test_influence_is_the_effect_of_deleting_the_observation(data):
    data("predict d, dfbeta(x)\npredict f, dfits\npredict c, covratio\npredict h, hat\npredict r, residuals")
    b, se = data.eval("_b[x]"), data.eval("_se[x]")
    X = np.column_stack([values(data, "x"), values(data, "z"), values(data, "g") == 2, values(data, "g") == 3,
                         np.ones(40)]).astype(float)
    y = values(data, "y")
    XXi = np.linalg.inv(X.T @ X)
    s2 = (se ** 2) / XXi[0, 0]
    i = 6
    Xd, yd = np.delete(X, i, 0), np.delete(y, i)
    bd, rss = np.linalg.lstsq(Xd, yd, rcond=None)[:2]
    s2d = float(rss[0]) / (39 - 5)
    h = values(data, "h")[i]
    assert values(data, "d")[i] == pytest.approx((b - bd[0]) / np.sqrt(s2d * XXi[0, 0]), rel=1e-5)
    full = np.linalg.lstsq(X, y, rcond=None)[0]
    assert values(data, "f")[i] == pytest.approx(X[i] @ (full - bd) / np.sqrt(s2d * h), rel=1e-5)
    ratio = np.linalg.det(s2d * np.linalg.inv(Xd.T @ Xd)) / np.linalg.det(s2 * XXi)
    assert values(data, "c")[i] == pytest.approx(ratio, rel=1e-5)


def test_interval_predictions_by_simulation():
    xb, s = np.array([1.0]), 2.0
    a, b = np.array([0.0]), np.array([4.0])
    u = np.random.default_rng(1).normal(1.0, 2.0, 400_000)
    inside = (u > 0) & (u < 4)
    got = regdiag.interval_predictions(xb, s, a, b)
    assert got["pr"][0] == pytest.approx(inside.mean(), abs=.005)
    assert got["e"][0] == pytest.approx(u[inside].mean(), abs=.01)
    assert got["ystar"][0] == pytest.approx(np.clip(u, 0, 4).mean(), abs=.01)
    free = regdiag.interval_predictions(xb, s, np.array([-np.inf]), np.array([np.inf]))
    assert (free["pr"][0], free["e"][0], free["ystar"][0]) == (1, 1, 1)


def test_white_is_n_r2_of_the_squared_residuals(data):
    data("quietly regress y x z\npredict r, residuals\nestat imtest, white\nscalar w = r(chi2)\n"
         "gen double r2 = r^2\nquietly regress r2 c.x##c.x c.z##c.z c.x#c.z")
    assert data.eval("w") == pytest.approx(data.eval("e(N) * e(r2)"), rel=1e-6)


def test_adjusted_pvalues():
    p = np.array([.01, .04, np.nan, .03])
    assert np.allclose(regdiag.adjust_pvalues(p, "bonferroni"), [.03, .12, np.nan, .09], equal_nan=True)
    assert np.allclose(regdiag.adjust_pvalues(p, "holm"), [.03, .04, np.nan, .06], equal_nan=True)
    assert np.allclose(regdiag.adjust_pvalues(p, "sidak"), 1 - (1 - p) ** 3, equal_nan=True)


def test_median_bands():
    x = np.arange(10.0)
    kx, ky = regdiag.median_bands(x, 2 * x, 3)
    assert kx.tolist() == [1, 4, 7.5] and ky.tolist() == [2, 8, 15]


# --- commands ---------------------------------------------------------------

def test_hettest_mtest_and_weights(data):
    out = data("estat hettest, rhs mtest(bonferroni)")
    assert "simultaneous |" in out and "# Bonferroni-adjusted p-values" in out
    data("estat hettest\nscalar a = r(chi2)\ngen w = 1 + mod(_n, 2)\nquietly regress y x z i.g [fw=w]\n"
         "estat hettest\nscalar b = r(chi2)\nexpand w\nquietly regress y x z i.g\nestat hettest")
    assert data.eval("b") == pytest.approx(data.eval("r(chi2)"), rel=1e-9)
    assert data.eval("a") != pytest.approx(data.eval("b"), rel=1e-3)


def test_dfbeta_names_and_labels(data):
    out = data("dfbeta x i.g")
    assert "                       _dfbeta_1: dfbeta(x)\n" in out
    assert "                       _dfbeta_3: dfbeta(3.g)\n" in out
    assert data.session.data.get("_dfbeta_2").label == "Dfbeta 2.g"
    data("dfbeta z, stub(db)")
    assert data.session.data.has("db1")


@pytest.mark.parametrize("model, command, rc, message", [
    ("regress y x, vce(robust)", "predict q, hat", 198, "option hat not allowed after robust estimation"),
    ("regress y x [aw=z]", "predict q, dfits", 135, "not possible with weighted data"),
    ("regress y x", "predict q, dfbeta(z)", 111, "variable z not found in list of covariates"),
    ("regress y x", "predict q, pr(1)", 198, "invalid syntax"),
    ("regress y x", "cprplot z", 398, "z is not in the model"),
    ("regress y x", "avplot x z", 103, "too many variables specified"),
    ("regress y x, noconstant", "avplots", 301, "not appropriate after regress, nocons"),
    ("regress y x, vce(robust)", "estat esize", 198, "estat esize only works with vce(ols)"),
    ("regress y x", "estat bgodfrey", 111, "time variable not set, use tsset varname ..."),
    ("logit g x if g < 3", "estat imtest", 321, "subcommand estat imtest is unrecognized"),
    ("logit g x if g < 3", "dfbeta", 301, "last estimates not found"),
])
def test_messages(data, model, command, rc, message):
    data("replace g = g - 1\nquietly " + model)
    out = data(command)
    assert message in out and data.rc == rc


def test_avplot_slope_is_the_coefficient(data):
    data("avplot x")
    assert data.eval("r(coef)") == pytest.approx(data.eval("_b[x]"))
    assert data.eval("r(se)") == pytest.approx(data.eval("_se[x]"))
    from opendta.graphics.store import store
    pts = store(data.session).get().panels[0].layers[0]
    assert np.polyfit(pts.x, pts.y, 1)[0] == pytest.approx(data.eval("_b[x]"))
    data("gen v = z^2\navplot v\nscalar b = r(coef)\nscalar s = r(se)\nquietly regress y x z i.g v")
    assert data.eval("b") == pytest.approx(data.eval("_b[v]"), rel=1e-6)
    assert data.eval("s") == pytest.approx(data.eval("_se[v]"), rel=1e-6)


def test_plots_draw(data):
    from opendta.graphics.store import store
    for cmd, layers in (("cprplot x, lowess mspline", 4), ("acprplot x", 2), ("lvr2plot", 1), ("rvfplot", 1),
                        ("rvpplot x", 1), ("cprplot x, addplot(scatter y x)", 3)):
        data(cmd)
        assert data.rc == 0, cmd
        assert len(store(data.session).get().panels[0].layers) == layers
    data("avplots, cols(2)")
    assert len(store(data.session).get().children) == 4
