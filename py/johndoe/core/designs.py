"""Experimental design generators.

Process designs are returned in coded units (-1 / +1 = low / high level).
Mixture designs are returned in L-pseudo-components (each row sums to 1),
except the extreme-vertices / constrained designs which are computed in real
proportions and converted by the caller (see Project).
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

import numpy as np

from .models import model_matrix

LETTERS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"  # 'I' is reserved for the identity


@dataclass
class Design:
    name: str
    matrix: np.ndarray
    point_types: list[str]
    default_model: str
    notes: list[str] = field(default_factory=list)
    real_matrix: np.ndarray | None = None  # mixtures defined in real proportions


def _with_centers(name, M, types, n_center, default_model, notes=None, reps=1):
    k = M.shape[1]
    if reps > 1:
        M = np.vstack([M] * reps)
        types = types * reps
    if n_center > 0:
        M = np.vstack([M, np.zeros((n_center, k))])
        types = types + ["center"] * n_center
    return Design(name, M, types, default_model, notes or [])


# ================================================================ factorials
def full_factorial_2(k: int) -> np.ndarray:
    """2^k design in standard (Yates) order: X1 alternates fastest."""
    n = 2 ** k
    return np.array([[1.0 if (i >> j) & 1 else -1.0 for j in range(k)] for i in range(n)])


def design_full_factorial(k, n_center=0, reps=1):
    M = full_factorial_2(k)
    model = "interactions" if k <= 4 else "interactions"
    return _with_centers(f"Full factorial 2^{k}", M, ["factorial"] * len(M), n_center, model,
                         [f"{len(M)} factorial runs, all effects and interactions estimable."], reps)


def design_general_factorial(levels, n_center=0):
    grids = [np.linspace(-1, 1, int(L)) for L in levels]
    rows = list(itertools.product(*reversed(grids)))
    M = np.array(rows)[:, ::-1]
    lv = " x ".join(str(int(L)) for L in levels)
    model = "quadratic" if min(levels) >= 3 else "interactions"
    return _with_centers(f"General full factorial {lv}", M, ["factorial"] * len(M), n_center, model)


# ---------------------------------------------------------------- fractional
DEFAULT_GENERATORS = {
    (3, 1): ["C=AB"],
    (4, 1): ["D=ABC"],
    (5, 1): ["E=ABCD"],
    (5, 2): ["D=AB", "E=AC"],
    (6, 1): ["F=ABCDE"],
    (6, 2): ["E=ABC", "F=BCD"],
    (6, 3): ["D=AB", "E=AC", "F=BC"],
    (7, 1): ["G=ABCDEF"],
    (7, 2): ["F=ABCD", "G=ABDE"],
    (7, 3): ["E=ABC", "F=BCD", "G=ACD"],
    (7, 4): ["D=AB", "E=AC", "F=BC", "G=ABC"],
    (8, 1): ["H=ABCDEFG"],
    (8, 2): ["G=ABCD", "H=ABEF"],
    (8, 3): ["F=ABC", "G=ABD", "H=BCDE"],
    (8, 4): ["E=BCD", "F=ACD", "G=ABC", "H=ABD"],
    (9, 2): ["H=ACDFG", "J=BCEFG"],
    (9, 3): ["G=ABCD", "H=ACEF", "J=CDEF"],
    (9, 4): ["F=BCDE", "G=ACDE", "H=ABDE", "J=ABCE"],
    (9, 5): ["E=ABC", "F=BCD", "G=ACD", "H=ABD", "J=ABCD"],
    (10, 3): ["H=ABCG", "J=ACDE", "K=ACDF"],
    (10, 4): ["G=BCDF", "H=ACDF", "J=ABDE", "K=ABCE"],
    (10, 5): ["F=ABCD", "G=ABCE", "H=ABDE", "J=ACDE", "K=BCDE"],
    (10, 6): ["E=ABC", "F=BCD", "G=ACD", "H=ABD", "J=ABCD", "K=AB"],
    (11, 5): ["G=CDE", "H=ABCD", "J=ABF", "K=BDEF", "L=ADEF"],
    (11, 6): ["F=ABC", "G=BCD", "H=CDE", "J=ACD", "K=ADE", "L=BDE"],
    (11, 7): ["E=ABC", "F=BCD", "G=ACD", "H=ABD", "J=ABCD", "K=AB", "L=AC"],
}


def default_generators(k: int, p: int) -> list[str]:
    if p <= 0:
        return []
    if (k, p) in DEFAULT_GENERATORS:
        return list(DEFAULT_GENERATORS[(k, p)])
    # generic fallback: highest-order interactions of the base factors
    kb = k - p
    words = [c for r in range(kb, 1, -1) for c in itertools.combinations(range(kb), r)]
    if len(words) < p:
        raise ValueError(f"Cannot build a 2^({k}-{p}) design: too many generators.")
    return [LETTERS[kb + i] + "=" + "".join(LETTERS[j] for j in words[i]) for i in range(p)]


def parse_generators(gens, k):
    """Return list of (target, sign, base_indices) sorted by target."""
    p = len(gens)
    kb = k - p
    parsed = []
    for g in gens:
        g = g.replace(" ", "").upper()
        if "=" not in g:
            raise ValueError(f"Generator '{g}' must look like D=ABC")
        lhs, rhs = g.split("=", 1)
        sign = 1
        if rhs.startswith("-"):
            sign, rhs = -1, rhs[1:]
        elif rhs.startswith("+"):
            rhs = rhs[1:]
        if len(lhs) != 1 or lhs not in LETTERS[:k]:
            raise ValueError(f"Generator '{g}': unknown factor '{lhs}'")
        tgt = LETTERS.index(lhs)
        if tgt < kb:
            raise ValueError(f"Generator '{g}': {lhs} is a base factor (base factors are "
                             f"{LETTERS[:kb]})")
        base = []
        for c in rhs:
            if c not in LETTERS[:kb]:
                raise ValueError(f"Generator '{g}': '{c}' is not a base factor ({LETTERS[:kb]})")
            base.append(LETTERS.index(c))
        if len(base) < 1 or len(set(base)) != len(base):
            raise ValueError(f"Generator '{g}' is invalid")
        parsed.append((tgt, sign, sorted(base)))
    targets = sorted(t for t, _, _ in parsed)
    if targets != list(range(kb, k)):
        raise ValueError("Generators must define each of the last p factors exactly once: "
                         + ", ".join(LETTERS[kb:k]))
    return sorted(parsed)


def defining_relation(k, gens):
    """All words of the defining relation: list of (frozenset of indices, sign)."""
    parsed = parse_generators(gens, k)
    base_words = [(frozenset(b) ^ {t}, s) for t, s, b in parsed]
    words = []
    for r in range(1, len(base_words) + 1):
        for combo in itertools.combinations(base_words, r):
            w, s = frozenset(), 1
            for ww, ss in combo:
                w = w ^ ww
                s *= ss
            words.append((w, s))
    return words


def resolution(k, gens) -> int:
    words = defining_relation(k, gens)
    return min(len(w) for w, _ in words) if words else 0


ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "IX"}


def _word_str(w):
    return "".join(LETTERS[i] for i in sorted(w))


def _b_str(w, k):
    sep = "" if k < 10 else "."
    return "b" + sep.join(str(i + 1) for i in sorted(w))


def alias_structure(k, gens, max_order=3) -> list[str]:
    """Contrasts l = b_i + aliases (interactions up to max_order), for main effects and 2FI."""
    words = defining_relation(k, gens)
    if not words:
        return []
    lines, seen = [], set()
    effects = [frozenset([i]) for i in range(k)] + [frozenset(c) for c in itertools.combinations(range(k), 2)]
    for eff in effects:
        if eff in seen:
            continue
        group = [(eff, 1)]
        for w, s in words:
            a = eff ^ w
            if 0 < len(a):
                group.append((a, s))
        for g, _ in group:
            seen.add(g)
        shown = [(g, s) for g, s in group if len(g) <= max_order]
        shown.sort(key=lambda gs: (len(gs[0]), sorted(gs[0])))
        txt = " ".join(("+ " if s > 0 else "- ") + _b_str(g, k) for g, s in shown)
        lines.append(txt.lstrip("+ ").strip())
    return lines


def fractional_factorial(k, gens) -> np.ndarray:
    parsed = parse_generators(gens, k)
    kb = k - len(parsed)
    base = full_factorial_2(kb)
    M = np.zeros((len(base), k))
    M[:, :kb] = base
    for t, s, b in parsed:
        M[:, t] = s * np.prod(base[:, b], axis=1)
    return M


def design_fractional(k, gens, n_center=0, reps=1):
    gens = [g for g in gens if g.strip()]
    M = fractional_factorial(k, gens)
    p = len(gens)
    res = resolution(k, gens)
    notes = [f"2^({k}-{p}) fractional factorial, {len(M)} runs, resolution "
             f"{ROMAN.get(res, res)}.",
             "Generators: " + ", ".join(gens),
             "Defining relation: I = " + " = ".join(("" if s > 0 else "-") + _word_str(w)
                                                   for w, s in defining_relation(k, gens)),
             "Factor letters: " + ", ".join(f"{LETTERS[j]}=X{j + 1}" for j in range(k)),
             "Alias structure (contrasts, interactions up to order 3):"]
    notes += ["   " + a for a in alias_structure(k, gens)]
    model = "linear" if res <= 3 else "interactions"
    return _with_centers(f"Fractional factorial 2^({k}-{p})", M, ["factorial"] * len(M),
                         n_center, model, notes, reps)


# ---------------------------------------------------------------- Plackett-Burman
PB_FIRST_ROWS = {16: "++++-+-++--+---"}


def _is_prime(n):
    return n > 1 and all(n % d for d in range(2, int(math.isqrt(n)) + 1))


def _sylvester(n):
    H = np.array([[1.0]])
    while H.shape[0] < n:
        H = np.block([[H, H], [H, -H]])
    return H


def plackett_burman_sizes(max_n=100):
    out = []
    for n in range(4, max_n + 1, 4):
        q = n - 1
        if (_is_prime(q) and q % 4 == 3) or n in PB_FIRST_ROWS or (n & (n - 1)) == 0:
            out.append(n)
    return out


def plackett_burman(n_runs) -> np.ndarray:
    """Return an N x (N-1) two-level orthogonal matrix."""
    q = n_runs - 1
    if _is_prime(q) and q % 4 == 3:
        qr = {(i * i) % q for i in range(1, q)}
        row = [1.0 if (j == 0 or j in qr) else -1.0 for j in range(q)]
    elif n_runs in PB_FIRST_ROWS:
        row = [1.0 if c == "+" else -1.0 for c in PB_FIRST_ROWS[n_runs]]
    elif (n_runs & (n_runs - 1)) == 0:
        H = _sylvester(n_runs)
        H = H * H[:, :1]
        return H[:, 1:]
    else:
        raise ValueError(f"No Plackett-Burman design with {n_runs} runs available")
    rows = [np.roll(row, i) for i in range(q)]
    rows.append(-np.ones(q))
    return np.array(rows)


def design_plackett_burman(k, n_runs=None, n_center=0):
    sizes = plackett_burman_sizes()
    if n_runs is None:
        n_runs = next(n for n in sizes if n > k)
    if n_runs <= k:
        raise ValueError(f"A Plackett-Burman design with {n_runs} runs can study at most "
                         f"{n_runs - 1} factors")
    M = plackett_burman(n_runs)[:, :k]
    notes = [f"Plackett-Burman (Hadamard) matrix, {n_runs} runs, {k} factors "
             f"({n_runs - 1 - k} unused columns can estimate error / dummy effects)."]
    return _with_centers(f"Plackett-Burman N={n_runs}", M, ["factorial"] * len(M), n_center,
                         "linear", notes)


# ---------------------------------------------------------------- response surface
def ccd_alpha(kind, k, n_factorial, n_center, custom=1.0):
    if kind == "rotatable":
        return n_factorial ** 0.25
    if kind == "face":
        return 1.0
    if kind == "spherical":
        return math.sqrt(k)
    if kind == "orthogonal":
        N = n_factorial + 2 * k + n_center
        return math.sqrt((math.sqrt(n_factorial * N) - n_factorial) / 2)
    if kind == "custom":
        return float(custom)
    raise ValueError(kind)


def design_central_composite(k, alpha_kind="rotatable", n_center=4, frac_gens=None,
                             custom_alpha=1.0, inscribed=False):
    if k < 2:
        raise ValueError("A central composite design needs at least 2 factors")
    frac_gens = [g for g in (frac_gens or []) if g.strip()]
    F = fractional_factorial(k, frac_gens) if frac_gens else full_factorial_2(k)
    a = ccd_alpha(alpha_kind, k, len(F), n_center, custom_alpha)
    axial = []
    for j in range(k):
        for s in (-1, 1):
            r = np.zeros(k)
            r[j] = s * a
            axial.append(r)
    M = np.vstack([F, np.array(axial), np.zeros((n_center, k))])
    types = ["factorial"] * len(F) + ["axial"] * (2 * k) + ["center"] * n_center
    notes = [f"Central composite design: {len(F)} factorial + {2 * k} axial + {n_center} "
             f"center points = {len(M)} runs.",
             f"Axial distance alpha = {a:.4f} ({alpha_kind})."]
    if frac_gens:
        notes.append("Factorial part: 2^(%d-%d), generators %s, resolution %s"
                     % (k, len(frac_gens), ", ".join(frac_gens),
                        ROMAN.get(resolution(k, frac_gens), "?")))
    if inscribed and a > 0:
        M = M / a
        notes.append("Inscribed design (CCI): axial points at +/-1, factorial points at "
                     f"+/-{1 / a:.4f}.")
    return Design("Central composite", M, types, "quadratic", notes)


BB_BLOCKS = {
    6: [(0, 1, 3), (1, 2, 4), (2, 3, 5), (0, 3, 4), (1, 4, 5), (0, 2, 5)],
    7: [(3, 4, 5), (0, 5, 6), (1, 4, 6), (0, 1, 3), (2, 3, 6), (0, 2, 4), (1, 2, 5)],
}


def design_box_behnken(k, n_center=3):
    if k < 3:
        raise ValueError("Box-Behnken designs need at least 3 factors")
    blocks = BB_BLOCKS.get(k) or list(itertools.combinations(range(k), 2))
    rows = []
    for blk in blocks:
        for signs in itertools.product((-1.0, 1.0), repeat=len(blk)):
            r = np.zeros(k)
            for j, s in zip(blk, reversed(signs)):
                r[j] = s
            rows.append(r)
    M = np.vstack([np.array(rows), np.zeros((n_center, k))])
    types = ["edge"] * len(rows) + ["center"] * n_center
    return Design("Box-Behnken", M, types, "quadratic",
                  [f"Box-Behnken design: {len(rows)} + {n_center} center points = {len(M)} runs."])


def _simplex_vertices(k):
    V = np.zeros((k + 1, k))
    for i in range(1, k + 1):
        c = V[:i].mean(axis=0)
        r2 = float(np.sum((V[0] - c) ** 2))
        V[i] = c
        V[i, i - 1] = math.sqrt(max(0.0, 1 - r2))
    return V


def doehlert(k: int) -> np.ndarray:
    if k < 2:
        raise ValueError("Doehlert designs need at least 2 factors")

    if k == 2:
        s32 = np.sqrt(3.0) / 2.0
        return np.array([
            [1.0, 0.0],
            [-1.0, 0.0],
            [0.5, s32],
            [-0.5, -s32],
            [0.5, -s32],
            [-0.5, s32],
        ], dtype=float)

    rows = []
    for j in range(1, k + 1):
        amp = np.sqrt((j + 1.0) / (4.0 * j))
        base = np.zeros(k)
        base[j - 1] = amp
        if j == 1:
            rows.extend([base, -base])
        else:
            prev = np.array(rows, dtype=float)
            for p_row in prev:
                new_row = p_row.copy()
                new_row[j - 1] = amp
                for prev_j in range(j - 1):
                    if np.isclose(new_row[prev_j], 0.0):
                        new_row[prev_j] = 0.5
                rows.extend([new_row, -new_row])

    M = np.array(rows, dtype=float)
    M[np.abs(M) < 1e-12] = 0.0
    return M


def design_doehlert(k, n_center=1):
    if k < 2:
        raise ValueError("Doehlert designs need at least 2 factors")
    M = doehlert(k)
    levels = [len(np.unique(np.round(M[:, j], 6))) + (0 if np.any(np.isclose(M[:, j], 0)) else 1)
              for j in range(k)]
    notes = [f"Doehlert uniform shell design: {len(M)} + {n_center} center = {len(M) + n_center} runs.",
             "Number of levels per factor: " + ", ".join(f"X{j + 1}: {L}" for j, L in enumerate(levels)),
             "Range of coded values: " + ", ".join(f"X{j + 1}: +/-{np.max(np.abs(M[:, j])):.4f}"
                                                   for j in range(k))]
    return _with_centers("Doehlert", M, ["shell"] * len(M), n_center, "quadratic", notes)


def latin_hypercube(k, n, seed=None, tries=200):
    rng = np.random.default_rng(seed)
    best, best_d = None, -1
    for _ in range(tries):
        M = np.column_stack([(rng.permutation(n) + rng.random(n)) / n for _ in range(k)])
        M = 2 * M - 1
        d = np.min([np.linalg.norm(M[i] - M[j]) for i in range(n) for j in range(i + 1, n)]) if n > 1 else 0
        if d > best_d:
            best, best_d = M, d
    return best


def design_lhs(k, n, seed=None):
    M = latin_hypercube(k, n, seed)
    return Design(f"Latin hypercube (maximin), {n} runs", np.round(M, 4), ["space-filling"] * n,
                  "quadratic", ["Space-filling design (maximin Latin hypercube)."])


# ================================================================ mixtures
def simplex_lattice(q, m) -> np.ndarray:
    pts = [c for c in itertools.product(range(m + 1), repeat=q) if sum(c) == m]
    pts.sort(key=lambda c: (sum(1 for x in c if x), [-x for x in c]))
    return np.array(pts, float) / m


def simplex_centroid(q) -> np.ndarray:
    rows = []
    for r in range(1, q + 1):
        for combo in itertools.combinations(range(q), r):
            x = np.zeros(q)
            x[list(combo)] = 1.0 / r
            rows.append(x)
    return np.array(rows)


def _mixture_types(M):
    out = []
    q = M.shape[1]
    for r in M:
        nz = int(np.sum(r > 1e-9))
        if nz == 1:
            out.append("vertex")
        elif nz == q and np.allclose(r, 1.0 / q):
            out.append("centroid")
        elif nz == q:
            out.append("interior")
        else:
            out.append(f"{nz}-blend")
    return out


def _augment_mixture(M, axial, centroid, n_centroid_reps):
    q = M.shape[1]
    rows = [M]
    if axial:
        A = np.full((q, q), 1.0 / (2 * q))
        np.fill_diagonal(A, (q + 1) / (2 * q))
        rows.append(A)
    have_centroid = np.any(np.all(np.isclose(M, 1.0 / q), axis=1))
    if centroid and not have_centroid:
        rows.append(np.full((1, q), 1.0 / q))
    out = np.vstack(rows)
    if n_centroid_reps > 0:
        out = np.vstack([out, np.full((n_centroid_reps, q), 1.0 / q)])
    return out


def design_simplex_lattice(q, m, axial=False, centroid=False, n_centroid_reps=0):
    M = _augment_mixture(simplex_lattice(q, m), axial, centroid, n_centroid_reps)
    model = {1: "scheffe1", 2: "scheffe2"}.get(m, "scheffe3s")
    return Design(f"Simplex lattice {{{q},{m}}}", M, _mixture_types(M), model,
                  [f"Simplex-lattice {{{q},{m}}} design in pseudo-components, {len(M)} runs."])


def design_simplex_centroid(q, axial=False, n_centroid_reps=0):
    M = _augment_mixture(simplex_centroid(q), axial, False, n_centroid_reps)
    model = "scheffe3s" if q >= 3 else "scheffe2"
    return Design("Simplex centroid", M, _mixture_types(M), model,
                  [f"Simplex-centroid design for {q} components, {len(M)} runs."])


def extreme_vertices(lower, upper, tol=1e-9) -> np.ndarray:
    """McLean-Anderson algorithm: vertices of {sum x = 1, L <= x <= U}."""
    lower, upper = np.asarray(lower, float), np.asarray(upper, float)
    q = len(lower)
    if lower.sum() > 1 + tol or upper.sum() < 1 - tol:
        raise ValueError("Infeasible constraints: need sum(lower) <= 1 <= sum(upper)")
    verts = []
    for free in range(q):
        others = [j for j in range(q) if j != free]
        for combo in itertools.product(*[(lower[j], upper[j]) for j in others]):
            x = np.zeros(q)
            x[others] = combo
            x[free] = 1 - sum(combo)
            if lower[free] - tol <= x[free] <= upper[free] + tol:
                verts.append(np.clip(x, lower, upper))
    V = np.unique(np.round(np.array(verts), 10), axis=0)
    return V


def mixture_candidates(lower, upper, edges=True, centroid=True, interior=True):
    """Candidate points for constrained mixtures (real proportions) and their types."""
    lower, upper = np.asarray(lower, float), np.asarray(upper, float)
    V = extreme_vertices(lower, upper)
    q = len(lower)
    pts, types = [v for v in V], ["vertex"] * len(V)

    def active(v):
        s = set()
        for j in range(q):
            if abs(v[j] - lower[j]) < 1e-8:
                s.add((j, "L"))
            if abs(v[j] - upper[j]) < 1e-8:
                s.add((j, "U"))
        return s

    if edges and len(V) > 1:
        act = [active(v) for v in V]
        for a, b in itertools.combinations(range(len(V)), 2):
            if len(act[a] & act[b]) >= q - 2:
                pts.append((V[a] + V[b]) / 2)
                types.append("edge")
    c = V.mean(axis=0)
    if centroid:
        pts.append(c)
        types.append("centroid")
    if interior:
        for v in V:
            pts.append((v + c) / 2)
            types.append("interior")
    P = np.array(pts)
    _, idx = np.unique(np.round(P, 8), axis=0, return_index=True)
    idx = sorted(idx)
    return P[idx], [types[i] for i in idx]


# ================================================================ D-optimal
def d_optimal(candidates, terms, n_runs, n_starts=10, max_iter=500, seed=None):
    """Fedorov exchange algorithm. Returns (indices into candidates, log|X'X|)."""
    F = model_matrix(candidates, terms)
    C, p = F.shape
    if n_runs < p:
        raise ValueError(f"The model has {p} coefficients: at least {p} runs are needed")
    if np.linalg.matrix_rank(F) < p:
        raise ValueError("The candidate set cannot support this model (singular). "
                         "Add more levels / candidate points or simplify the model.")
    rng = np.random.default_rng(seed)
    ridge = 1e-8 * np.eye(p)
    best_idx, best_ld = None, -np.inf
    for _ in range(n_starts):
        idx = list(rng.choice(C, size=min(p, C), replace=False))
        M = F[idx].T @ F[idx] + ridge
        while len(idx) < n_runs:
            Minv = np.linalg.inv(M)
            d = np.einsum("ij,jk,ik->i", F, Minv, F) * (1 + 1e-6 * rng.random(C))
            j = int(np.argmax(d))
            idx.append(j)
            M += np.outer(F[j], F[j])
        for _ in range(max_iter):
            Minv = np.linalg.inv(M)
            G = F @ Minv
            dc = np.sum(G * F, axis=1)
            di = dc[idx]
            dij = G[idx] @ F.T
            delta = dc[None, :] - di[:, None] - di[:, None] * dc[None, :] + dij ** 2
            i, j = np.unravel_index(np.argmax(delta), delta.shape)
            if delta[i, j] <= 1e-7:
                break
            old = idx[i]
            idx[i] = int(j)
            M += np.outer(F[j], F[j]) - np.outer(F[old], F[old])
        sign, ld = np.linalg.slogdet(F[idx].T @ F[idx])
        if sign > 0 and ld > best_ld:
            best_ld, best_idx = ld, sorted(idx)
    if best_idx is None:
        raise ValueError("D-optimal search failed to find a non-singular design")
    return best_idx, best_ld


def grid_candidates(levels) -> np.ndarray:
    grids = [np.linspace(-1, 1, int(L)) for L in levels]
    return np.array(list(itertools.product(*reversed(grids))))[:, ::-1]
