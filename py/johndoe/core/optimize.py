"""Derringer desirability functions and multi-response optimization."""
from __future__ import annotations

import numpy as np
from scipy.optimize import differential_evolution

GOALS = ["none", "maximize", "minimize", "target", "range"]


def desirability(y, goal, low, high, target=None, s=1.0, t=1.0):
    y = np.asarray(y, float)
    d = np.zeros_like(y)
    if goal == "maximize":
        if high <= low:
            return (y >= high).astype(float)
        d = np.clip((y - low) / (high - low), 0, 1) ** s
    elif goal == "minimize":
        if high <= low:
            return (y <= low).astype(float)
        d = np.clip((high - y) / (high - low), 0, 1) ** t
    elif goal == "target":
        tg = (low + high) / 2 if target is None else target
        lo = np.clip((y - low) / max(tg - low, 1e-300), 0, 1) ** s
        hi = np.clip((high - y) / max(high - tg, 1e-300), 0, 1) ** t
        d = np.where(y <= tg, lo, hi)
    elif goal == "range":
        d = ((y >= low) & (y <= high)).astype(float)
    else:
        d = np.ones_like(y)
    return d


def overall_desirability(preds, responses):
    """preds: dict name -> array of predictions. responses: list of Response with goals."""
    active = [r for r in responses if r.goal != "none" and r.name in preds]
    if not active:
        return None, {}
    logD = 0.0
    wsum = 0.0
    ds = {}
    for r in active:
        d = desirability(preds[r.name], r.goal, r.low, r.high, r.target, r.s, r.t)
        ds[r.name] = d
        w = max(r.importance, 1e-9)
        logD = logD + w * np.log(np.clip(d, 1e-300, None))
        wsum += w
    D = np.exp(logD / wsum)
    allz = np.zeros_like(D, dtype=bool)
    for d in ds.values():
        allz |= (d <= 0)
    D = np.where(allz, 0.0, D)
    return D, ds


def process_bounds(project):
    if project.n_runs:
        lo = project.X.min(axis=0)
        hi = project.X.max(axis=0)
        lo = np.where(hi - lo < 1e-12, -1.0, lo)
        hi = np.where(hi - lo < 1e-12, 1.0, hi)
        return list(zip(lo, hi))
    return [(-1.0, 1.0)] * project.k


def mixture_feasible(project, Z, tol=1e-9):
    R = project.to_real(Z)
    ok = np.all(R >= project.mixture_lower - tol, axis=1) & np.all(R <= project.mixture_upper + tol, axis=1)
    return ok


def optimize(project, fits, responses=None, fixed=None, seed=0, maxiter=300):
    """Maximize the overall desirability.

    fits: dict response-name -> FitResult.  fixed: dict var-index -> model value
    (process only). Returns dict with x (model units), real, D, d, preds.
    """
    responses = responses or project.responses
    active = [r for r in responses if r.goal != "none" and r.name in fits]
    if not active:
        raise ValueError("Set a goal (maximize, minimize, target, range) for at least one "
                         "fitted response.")
    fixed = fixed or {}
    k = project.k

    if project.is_mixture:
        upper_z = (project.mixture_upper - project.mixture_lower) / max(project.pseudo_range(), 1e-12)

        def to_x(w):
            w = np.clip(np.asarray(w, float), 1e-9, None)
            return w / w.sum()
        bounds = [(0.0, 1.0)] * k
    else:
        free = [j for j in range(k) if j not in fixed]
        pb = process_bounds(project)
        bounds = [pb[j] for j in free]

        def to_x(w):
            x = np.zeros(k)
            for j, v in fixed.items():
                x[j] = v
            x[free] = w
            return x

    def evaluate(x):
        preds = {r.name: fits[r.name].predict(x[None, :])[0] for r in active}
        D, ds = overall_desirability(preds, active)
        return float(D[0]), {n: float(v[0]) for n, v in ds.items()}, {n: float(v[0]) for n, v in preds.items()}

    def objective(w):
        x = to_x(w)
        D, ds, _ = evaluate(x)
        pen = 0.0
        if project.is_mixture:
            pen = 10 * float(np.sum(np.clip(x - upper_z, 0, None)))
        # small smoothing term helps the search on flat (D = 0) regions
        smooth = 1e-3 * np.mean(list(ds.values()))
        return -(D + smooth) + pen

    if not bounds:
        x = to_x(np.array([]))
    else:
        res = differential_evolution(objective, bounds, seed=seed, maxiter=maxiter, tol=1e-8,
                                     polish=True, popsize=20)
        x = to_x(res.x)
    D, ds, preds = evaluate(x)
    real = project.to_real(x)[0]
    full = {}
    for name, f in fits.items():
        yh, ci, pi = f.predict(x[None, :])
        full[name] = (float(yh[0]), float(ci[0]), float(pi[0]))
    return {"x": x, "real": real, "D": D, "d": ds, "preds": full}
