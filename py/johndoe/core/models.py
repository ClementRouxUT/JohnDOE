"""Polynomial model specification.

A model term is a tuple of integer exponents, one per variable:
    (0, 0, 0) -> constant (b0)
    (1, 0, 0) -> X1       (b1)
    (1, 1, 0) -> X1*X2    (b12)
    (2, 0, 0) -> X1^2     (b11)
"""
from __future__ import annotations

import itertools

import numpy as np

SUPERSCRIPTS = {2: "²", 3: "³", 4: "⁴"}


def term_indices(term) -> list[int]:
    """(2, 1, 0) -> [0, 0, 1]"""
    out: list[int] = []
    for j, e in enumerate(term):
        out += [j] * int(e)
    return out


def term_degree(term) -> int:
    return int(sum(term))


def coef_label(term) -> str:
    """NemrodW-style coefficient label: b0, b1, b12, b11, b123 ..."""
    idx = term_indices(term)
    if not idx:
        return "b0"
    sep = "" if len(term) < 10 else "."
    return "b" + sep.join(str(i + 1) for i in idx)


def term_label(term, names=None) -> str:
    k = len(term)
    names = names or [f"X{j + 1}" for j in range(k)]
    if term_degree(term) == 0:
        return "Constant"
    parts = []
    for j, e in enumerate(term):
        if e == 1:
            parts.append(names[j])
        elif e > 1:
            parts.append(names[j] + SUPERSCRIPTS.get(e, f"^{e}"))
    return " * ".join(parts)


def term_sort_key(term):
    """Constant, linear, pure squares, 2-factor interactions, higher orders."""
    deg = term_degree(term)
    pure = sum(1 for e in term if e) == 1
    return (deg, 0 if pure else 1, term_indices(term))


def sort_terms(terms):
    uniq = list(dict.fromkeys(tuple(int(e) for e in t) for t in terms))
    return sorted(uniq, key=term_sort_key)


def model_matrix(X, terms) -> np.ndarray:
    X = np.atleast_2d(np.asarray(X, dtype=float))
    n = X.shape[0]
    cols = []
    for t in terms:
        c = np.ones(n)
        for j, e in enumerate(t):
            if e:
                c = c * X[:, j] ** e
        cols.append(c)
    if not cols:
        return np.empty((n, 0))
    return np.column_stack(cols)


def _combo(k, idx) -> tuple:
    t = [0] * k
    for j in idx:
        t[j] += 1
    return tuple(t)


# ---------------------------------------------------------------- presets
PROCESS_PRESETS = {
    "linear": "Linear (first degree)",
    "interactions": "Linear + 2-factor interactions",
    "quadratic": "Quadratic (second degree)",
    "synergy": "Full interaction model (all orders)",
    "cubic": "Cubic (third degree)",
}

MIXTURE_PRESETS = {
    "scheffe1": "Scheffé linear",
    "scheffe2": "Scheffé quadratic",
    "scheffe3s": "Scheffé special cubic",
}


def preset_terms(preset: str, k: int) -> list[tuple]:
    const = [tuple([0] * k)]
    lin = [_combo(k, [j]) for j in range(k)]
    fi2 = [_combo(k, c) for c in itertools.combinations(range(k), 2)]
    sq = [_combo(k, [j, j]) for j in range(k)]
    fi3 = [_combo(k, c) for c in itertools.combinations(range(k), 3)]
    if preset == "linear":
        return sort_terms(const + lin)
    if preset == "interactions":
        return sort_terms(const + lin + fi2)
    if preset == "quadratic":
        return sort_terms(const + lin + sq + fi2)
    if preset == "synergy":
        allc = [_combo(k, c) for r in range(1, k + 1) for c in itertools.combinations(range(k), r)]
        return sort_terms(const + allc)
    if preset == "cubic":
        cub = [_combo(k, c) for c in itertools.combinations_with_replacement(range(k), 3)]
        return sort_terms(const + lin + sq + fi2 + cub)
    if preset == "scheffe1":
        return sort_terms(lin)
    if preset == "scheffe2":
        return sort_terms(lin + fi2)
    if preset == "scheffe3s":
        return sort_terms(lin + fi2 + fi3)
    raise ValueError(f"Unknown model preset: {preset}")


def candidate_terms(k: int, mixture: bool) -> list[tuple]:
    """All terms offered in the custom model editor."""
    if mixture:
        return preset_terms("scheffe3s", k)
    if k <= 6:
        return preset_terms("cubic", k)
    extra = [_combo(k, c) for c in itertools.combinations(range(k), 3)]
    return sort_terms(preset_terms("quadratic", k) + extra)


def presets_for(mixture: bool) -> dict:
    return MIXTURE_PRESETS if mixture else PROCESS_PRESETS


def identify_preset(terms, k: int, mixture: bool) -> str | None:
    s = set(sort_terms(terms))
    for key in presets_for(mixture):
        if set(preset_terms(key, k)) == s:
            return key
    return None
