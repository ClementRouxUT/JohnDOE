"""Least-squares model fitting, ANOVA, diagnostics and design-quality criteria."""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import numpy as np
from scipy import stats

from .models import coef_label, model_matrix, term_degree, term_label


@dataclass
class FitResult:
    terms: list
    names: list
    coef: np.ndarray
    se: np.ndarray
    tval: np.ndarray
    pval: np.ndarray
    vif: np.ndarray
    n: int
    p: int
    df_resid: int
    s: float                      # residual std. dev. used for tests
    sigma_source: str             # 'residual', 'known', 'none'
    df_error: int                 # df attached to s
    y: np.ndarray
    yhat: np.ndarray
    resid: np.ndarray
    leverage: np.ndarray
    stud_resid: np.ndarray
    cook: np.ndarray
    rows: np.ndarray              # indices of runs used (non-missing)
    XtX_inv: np.ndarray
    has_const: bool
    r2: float = np.nan
    r2adj: float = np.nan
    r2pred: float = np.nan
    press: float = np.nan
    rmse: float = np.nan
    anova: list = field(default_factory=list)       # rows: (source, SS, df, MS, F, p)
    lack_of_fit: list = field(default_factory=list)
    lenth: dict | None = None
    rank_deficient: bool = False
    response: str = ""

    @property
    def labels(self):
        return [coef_label(t) for t in self.terms]

    @property
    def term_texts(self):
        return [term_label(t, self.names) for t in self.terms]

    def predict(self, Xvars, level=0.95):
        """Return (yhat, half-width CI of mean, half-width prediction interval)."""
        F = model_matrix(Xvars, self.terms)
        yhat = F @ self.coef
        d = np.einsum("ij,jk,ik->i", F, self.XtX_inv, F)
        if self.df_error > 0 and np.isfinite(self.s):
            tq = stats.t.ppf(0.5 + level / 2, self.df_error)
            ci = tq * self.s * np.sqrt(d)
            pi = tq * self.s * np.sqrt(1 + d)
        else:
            ci = pi = np.full_like(yhat, np.nan)
        return yhat, ci, pi


def _group_replicates(X, decimals=6):
    keys = [tuple(np.round(r, decimals)) for r in X]
    groups: dict = {}
    for i, k in enumerate(keys):
        groups.setdefault(k, []).append(i)
    return list(groups.values())


def lenth(effects, level=0.95):
    """Lenth's pseudo standard error method for unreplicated designs."""
    b = np.abs(np.asarray(effects, float))
    m = len(b)
    if m < 2:
        return None
    s0 = 1.5 * np.median(b)
    sel = b[b < 2.5 * s0]
    pse = 1.5 * np.median(sel) if len(sel) else s0
    d = m / 3.0
    me = stats.t.ppf(0.5 + level / 2, d) * pse
    gamma = (1 + level ** (1.0 / m)) / 2
    sme = stats.t.ppf(gamma, d) * pse
    return {"PSE": pse, "ME": me, "SME": sme, "df": d}


def fit_model(Xvars, y, terms, names=None, sigma_known=None, df_known=None, response=""):
    Xvars = np.asarray(Xvars, float)
    y_all = np.asarray(y, float)
    rows = np.where(np.isfinite(y_all))[0]
    X = Xvars[rows]
    y = y_all[rows]
    n = len(y)
    F = model_matrix(X, terms)
    p = F.shape[1]
    if n == 0:
        raise ValueError("No response values entered for this response.")
    if n < p:
        raise ValueError(f"Not enough experiments: {n} results for {p} coefficients.")
    rank = np.linalg.matrix_rank(F)
    if rank < p:
        raise ValueError(f"The model matrix is singular (rank {rank} < {p} coefficients). "
                         "Some terms cannot be estimated with this design: remove terms.")
    XtX = F.T @ F
    XtX_inv = np.linalg.inv(XtX)
    coef = XtX_inv @ F.T @ y
    yhat = F @ coef
    resid = y - yhat
    df_resid = n - p
    sse = float(resid @ resid)

    # does the model span the constant (intercept or Scheffe mixture model)?
    ones = np.ones(n)
    proj = F @ np.linalg.lstsq(F, ones, rcond=None)[0]
    has_const = np.allclose(proj, ones, atol=1e-8)
    ybar = y.mean()
    sst = float(np.sum((y - ybar) ** 2)) if has_const else float(y @ y)
    ssr = sst - sse
    df_reg = p - 1 if has_const else p
    df_tot = n - 1 if has_const else n

    if sigma_known is not None and sigma_known > 0:
        s, df_err, src = float(sigma_known), int(df_known or 1000), "known"
    elif df_resid > 0:
        s, df_err, src = float(np.sqrt(sse / df_resid)), df_resid, "residual"
    else:
        s, df_err, src = np.nan, 0, "none"

    se = s * np.sqrt(np.diag(XtX_inv)) if np.isfinite(s) else np.full(p, np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        tval = coef / se
        pval = 2 * stats.t.sf(np.abs(tval), df_err) if df_err > 0 else np.full(p, np.nan)

    # inflation factors
    vif = np.full(p, np.nan)
    for j in range(p):
        if term_degree(terms[j]) == 0:
            continue
        col = F[:, j]
        ssc = np.sum((col - col.mean()) ** 2) if has_const else np.sum(col ** 2)
        vif[j] = XtX_inv[j, j] * ssc

    lev = np.einsum("ij,jk,ik->i", F, XtX_inv, F)
    with np.errstate(divide="ignore", invalid="ignore"):
        if df_resid > 0:
            s_res = np.sqrt(sse / df_resid)
            stud = resid / (s_res * np.sqrt(np.clip(1 - lev, 1e-15, None)))
            cook = stud ** 2 * lev / (p * np.clip(1 - lev, 1e-15, None))
        else:
            stud = np.full(n, np.nan)
            cook = np.full(n, np.nan)
        loo = resid / (1 - lev)
        press = float(np.sum(loo ** 2)) if np.all(lev < 1 - 1e-9) else np.nan

    res = FitResult(terms=list(terms), names=list(names or [f"X{j + 1}" for j in range(X.shape[1])]),
                    coef=coef, se=se, tval=tval, pval=pval, vif=vif, n=n, p=p,
                    df_resid=df_resid, s=s, sigma_source=src, df_error=df_err, y=y, yhat=yhat,
                    resid=resid, leverage=lev, stud_resid=stud, cook=cook, rows=rows,
                    XtX_inv=XtX_inv, has_const=has_const, response=response)
    if sst > 0:
        res.r2 = 1 - sse / sst
        if df_resid > 0:
            res.r2adj = 1 - (sse / df_resid) / (sst / df_tot)
        if np.isfinite(press):
            res.r2pred = 1 - press / sst
    res.press = press
    res.rmse = float(np.sqrt(sse / df_resid)) if df_resid > 0 else np.nan

    # ANOVA
    msr = ssr / df_reg if df_reg > 0 else np.nan
    if df_resid > 0:
        mse = sse / df_resid
        Fv = msr / mse if mse > 0 else np.inf
        pv = stats.f.sf(Fv, df_reg, df_resid) if np.isfinite(Fv) else 0.0
        res.anova = [("Regression", ssr, df_reg, msr, Fv, pv),
                     ("Residuals", sse, df_resid, mse, np.nan, np.nan),
                     ("Total", sst, df_tot, np.nan, np.nan, np.nan)]
        groups = _group_replicates(X)
        df_pe = sum(len(g) - 1 for g in groups)
        if df_pe > 0:
            sspe = float(sum(np.sum((y[g] - y[g].mean()) ** 2) for g in groups))
            sslof = sse - sspe
            df_lof = df_resid - df_pe
            mspe = sspe / df_pe
            if df_lof > 0:
                mslof = sslof / df_lof
                Fl = mslof / mspe if mspe > 0 else np.inf
                pl = stats.f.sf(Fl, df_lof, df_pe) if np.isfinite(Fl) else 0.0
                res.lack_of_fit = [("Lack of fit", sslof, df_lof, mslof, Fl, pl),
                                   ("Pure error", sspe, df_pe, mspe, np.nan, np.nan)]
            else:
                res.lack_of_fit = [("Pure error", sspe, df_pe, mspe, np.nan, np.nan)]
    else:
        res.anova = [("Regression", ssr, df_reg, msr, np.nan, np.nan),
                     ("Residuals", sse, 0, np.nan, np.nan, np.nan),
                     ("Total", sst, df_tot, np.nan, np.nan, np.nan)]

    if src == "none":
        effects = [c for c, t in zip(coef, terms) if term_degree(t) > 0]
        res.lenth = lenth(effects)
    return res


def backward_elimination(Xvars, y, terms, names=None, alpha=0.05, hierarchical=True, **kw):
    """Remove the least significant term repeatedly while p > alpha."""
    terms = list(terms)
    while True:
        fit = fit_model(Xvars, y, terms, names, **kw)
        if fit.df_error <= 0:
            return fit, terms
        cand = []
        for j, t in enumerate(terms):
            if term_degree(t) == 0 or not np.isfinite(fit.pval[j]) or fit.pval[j] <= alpha:
                continue
            if hierarchical and any(_contains(o, t) for o in terms if o != t):
                continue
            cand.append((fit.pval[j], j))
        if not cand or len(terms) <= 2:
            return fit, terms
        _, j = max(cand)
        terms.pop(j)


def _contains(big, small):
    return all(b >= s for b, s in zip(big, small)) and tuple(big) != tuple(small)


# ---------------------------------------------------------------- design quality
def design_quality(Xvars, terms):
    """A-priori quality of the design for a given model (no responses needed)."""
    Xvars = np.asarray(Xvars, float)
    F = model_matrix(Xvars, terms)
    n, p = F.shape
    out = {"N": n, "p": p, "estimable": False}
    if n < p or np.linalg.matrix_rank(F) < p:
        out["message"] = (f"Model not estimable with this design (N={n}, p={p}, "
                          f"rank={np.linalg.matrix_rank(F) if n else 0}).")
        return out
    XtX = F.T @ F
    inv = np.linalg.inv(XtX)
    sign, ld = np.linalg.slogdet(XtX)
    lev = np.einsum("ij,jk,ik->i", F, inv, F)
    vif = []
    ones = np.ones(n)
    has_const = np.allclose(F @ np.linalg.lstsq(F, ones, rcond=None)[0], ones, atol=1e-8)
    for j in range(p):
        if term_degree(terms[j]) == 0:
            vif.append(np.nan)
            continue
        col = F[:, j]
        ssc = np.sum((col - col.mean()) ** 2) if has_const else np.sum(col ** 2)
        vif.append(inv[j, j] * ssc)
    out.update(estimable=True, det=float(np.exp(ld)), logdet=float(ld),
               det_norm=float(np.exp(ld / p) / n),
               trace=float(np.trace(inv)),
               max_leverage=float(lev.max()), leverage=lev,
               g_eff=float(p / (n * lev.max())) * 100,
               cond=float(np.linalg.cond(XtX)),
               cjj=np.diag(inv), vif=np.array(vif), df_resid=n - p,
               labels=[coef_label(t) for t in terms])
    return out


def alias_matrix(Xvars, terms, extra_terms, tol=1e-6):
    """A = (X1'X1)^-1 X1'X2 for terms not in the model. Returns list of strings."""
    F1 = model_matrix(Xvars, terms)
    F2 = model_matrix(Xvars, extra_terms)
    if F2.shape[1] == 0 or np.linalg.matrix_rank(F1) < F1.shape[1]:
        return []
    A = np.linalg.solve(F1.T @ F1, F1.T @ F2)
    lines = []
    for i, t in enumerate(terms):
        parts = []
        for j, e in enumerate(extra_terms):
            a = A[i, j]
            if abs(a) > tol:
                sgn = "+" if a > 0 else "-"
                val = "" if np.isclose(abs(a), 1) else f"{abs(a):.3g} "
                parts.append(f"{sgn} {val}{coef_label(e)}")
        if parts:
            lines.append(f"E({coef_label(t)}) = {coef_label(t)} " + " ".join(parts))
    return lines


def default_alias_terms(k, terms, mixture=False, max_order=3):
    """Interaction terms not in the model, up to max_order, for alias computation."""
    if mixture:
        return []
    have = set(map(tuple, terms))
    out = []
    for r in range(2, max_order + 1):
        for c in itertools.combinations(range(k), r):
            t = [0] * k
            for j in c:
                t[j] = 1
            t = tuple(t)
            if t not in have:
                out.append(t)
    return out


def normal_scores(n):
    """Expected normal order statistics (Blom)."""
    i = np.arange(1, n + 1)
    return stats.norm.ppf((i - 0.375) / (n + 0.25))


def half_normal_scores(n):
    i = np.arange(1, n + 1)
    return stats.norm.ppf(0.5 + 0.5 * (i - 0.375) / (n + 0.25))
