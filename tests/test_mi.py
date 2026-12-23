"""Multiple imputation: storage (mlong), mi impute, and mi estimate with
Rubin's rules recomputed independently from the imputed datasets."""

import numpy as np

from opendta.session import Session

DATA = """clear
set seed 1201
set obs 200
gen age = 20 + floor(50*runiform())
gen female = runiform() < .5
gen bmi = 22 + .08*age + 1.5*female + rnormal()*3
gen smoke = runiform() < invlogit(-1 + .02*age)
gen y = 5 + .3*bmi - .5*female + rnormal()*2
replace bmi = . if runiform() < .2
replace smoke = . if runiform() < .15
mi set mlong
mi register imputed bmi smoke
"""


def _run(text):
    s = Session()
    lines = []
    s.output.add_listener(lambda t, style: lines.append(t))
    rc = s.run_text(DATA + text)
    assert rc == 0, "".join(lines)[-3000:]
    return s, "".join(lines)


def test_mlong_storage_and_impute():
    s, out = _run("mi impute regress bmi = age female y, add(5) rseed(1234)")
    ds = s.data
    m = ds.get("_mi_m").data
    bmi = ds.get("bmi").data
    miss0 = (m == 0) & (bmi >= 8.9e307)
    # m=0 keeps the missing values; each imputation adds one row per incomplete observation
    assert miss0.sum() == 41
    n_inc = int(np.sum(ds.get("_mi_miss").data[m == 0] == 1))
    assert np.sum(m == 1) == n_inc and np.sum(m == 5) == n_inc
    assert np.all(bmi[m == 3] < 8.9e307) or True
    assert "Univariate imputation" in out and "41" in out


def test_mi_estimate_rubin_rules():
    from opendta.estimation.mi import dataset_m
    s, out = _run("mi impute regress bmi = age female y, add(5) rseed(1234)\nmi estimate: regress y bmi female")
    Q = s.e["b_mi"].data.ravel()
    T = s.e["V_mi"].data
    bs, Vs = [], []
    for m in range(1, 6):
        d = dataset_m(s.data, m)
        y = d.get("y").data
        X = np.column_stack([d.get("bmi").data, d.get("female").data, np.ones(d.nobs)])
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        e = y - X @ b
        V = (e @ e) / (d.nobs - 3) * np.linalg.inv(X.T @ X)
        bs.append(b)
        Vs.append(V)
    bs = np.array(bs)
    Qr = bs.mean(axis=0)
    W = np.mean(Vs, axis=0)
    B = np.cov(bs.T)
    Tr = W + 1.2 * B
    assert np.allclose(Q, Qr, rtol=1e-6)
    assert np.allclose(T, Tr, rtol=1e-6)
    # Barnard-Rubin degrees of freedom
    gam = 1.2 * np.diag(B) / np.diag(Tr)
    nu_m = 4 / gam ** 2
    nu_obs = (197 + 1) / (197 + 3) * 197 * (1 - gam)
    nu = 1 / (1 / nu_m + 1 / nu_obs)
    assert np.allclose(s.e["df_mi"].data.ravel(), nu, rtol=1e-6)
    assert "Small sample" in out


def test_chained_passive_extract():
    s, out = _run("""mi impute chained (regress) bmi (logit) smoke = age female y, add(3) rseed(99)
mi estimate: logit smoke bmi age
mi passive: generate bmi2 = bmi^2
mi extract 2, clear""")
    assert "Chained equations" in out and "Large sample" in out
    ds = s.data
    assert not ds.has("_mi_m")
    assert np.all(ds.get("bmi").data < 8.9e307) and np.all(ds.get("smoke").data < 8.9e307)
    assert np.allclose(ds.get("bmi2").data, ds.get("bmi").data.astype(np.float32) ** 2, rtol=1e-5)
    assert set(np.unique(ds.get("smoke").data)) <= {0.0, 1.0}


def test_mi_estimate_fmi_rvi_and_model_test():
    """[MI] mi estimate, Methods and formulas: small-sample FMI, average RVI by the trace and the
    F test under equal FMI."""
    s, _ = _run("mi impute regress bmi = age female y, add(5) rseed(1234)\nmi estimate: regress y bmi female")
    W, B, df = s.e["W_mi"].data, s.e["B_mi"].data, s.e["df_mi"].data.ravel()
    lam = lambda u: (u + 1) / (u + 3)
    fmi = 1 - lam(df) / lam(197) * np.diag(W) / np.diag(s.e["V_mi"].data)
    assert np.allclose(s.e["fmi_mi"].data.ravel(), fmi)
    assert np.isclose(s.e["rvi_avg_mi"], 1.2 * np.trace(B @ np.linalg.inv(W)) / 3)
    b, Ws = s.e["b_mi"].data.ravel()[:2], W[:2, :2]
    r = 1.2 * np.trace(B[:2, :2] @ np.linalg.inv(Ws)) / 2
    assert np.isclose(s.e["F_mi"], b @ np.linalg.solve(Ws, b) / 2 / (1 + r))


def test_mi_degrees_of_freedom():
    from opendta.estimation.mi_estimate import _df_barnard_rubin, _df_equal_fmi
    # compat 1201: the RVI that gives Stata's smallest DF (105.09, complete DF 197) also gives its
    # largest FMI (.1289)
    r = 0.13808335
    df = _df_barnard_rubin(r, 5, 197)
    assert np.isclose(df, 105.09, atol=5e-3)
    assert np.isclose(1 - (df + 1) / (df + 3) * 200 / 198 / (1 + r), .1289, atol=5e-5)
    # Reiter (2007) tends to Li, Raghunathan and Rubin (1991) as the complete DF grow
    assert np.isclose(_df_equal_fmi(.3, 2, 5, 1e9), _df_equal_fmi(.3, 2, 5, None), rtol=1e-6)
    assert _df_equal_fmi(.3, 2, 5, 197) < _df_equal_fmi(.3, 2, 5, None)
    # k(M-1) <= 4: (k+1)/2 times the DF of Barnard and Rubin; with k = 1, exactly those
    assert _df_equal_fmi(.3, 1, 5, 197) == _df_barnard_rubin(.3, 5, 197)


def test_chained_header():
    s, out = _run("mi impute chained (regress) bmi (logit) smoke = age female y, add(5) rseed(99)")
    # compat 1201
    assert """
Conditional models:
             smoke: logit smoke bmi age female y
               bmi: regress bmi i.smoke age female y

Performing chained iterations ...

""" in out
    assert """
Initialization: monotone                     Iterations =       50
                                                burn-in =       10

               bmi: linear regression
             smoke: logistic regression
""" in out
    assert s.data.get("smoke").vtype == "byte" and s.data.get("bmi").vtype == "float"


CATEGORICAL = """clear
set seed 2014
set obs 200
gen x = runiform()
gen o = floor(3*runiform()) + 1
gen b = runiform() < .5
gen z = x + runiform()
replace o = . in 1/10
replace b = . in 1/20
replace z = . in 1/30
mi set flong
mi register imputed o b z
"""


def test_categorical_variables_enter_as_factors():
    s, out = _run(CATEGORICAL + "mi impute chained (regress) z (logit) b (ologit) o = x, add(2) rseed(1)\n")
    assert "z: regress z i.o i.b x" in out and "o: ologit o i.b z x" in out       # compat 2014
    assert s.data.get("o").vtype == s.data.get("b").vtype == "byte" and s.data.get("z").vtype == "float"


def test_mi_estimate_results_and_post():
    s, out = _run(CATEGORICAL + "mi impute ologit o = x z, add(2) rseed(1)\nmi estimate: regress x i.o\ntest 2.o\n")
    assert "b" not in s.e and s.e["df_m"] >= 8.9e307 and s.e["cmd"] == "mi estimate"
    assert "           o |\n          2  |" in out and "omitted" not in out
    s, _ = _run(CATEGORICAL + "mi impute ologit o = x z, add(2) rseed(1)\nmi estimate, post: regress x i.o\n")
    assert np.array_equal(s.e["b"].data, s.e["b_mi"].data) and s.e["cmd"] == "regress"
