"""Bridge between the web page (JavaScript) and the JohnDOE core, for Pyodide.

Every call:  api(cmd, payload_json) -> result_json

The page keeps the study as a .jdoe dictionary (Project.to_dict() plus the key
"study_kind": mcf | doehlert | mixture) and sends it with every call, so the
Python side is stateless.
"""
import html
import json
import os
import sys
import tempfile
import time
import traceback
from dataclasses import asdict

import numpy as np

sys.dont_write_bytecode = True

from johndoe.core import designs as D  # noqa: E402
from johndoe.core.analysis import backward_elimination, fit_model  # noqa: E402
from johndoe.core.models import (candidate_terms, coef_label, identify_preset,  # noqa: E402
                                 preset_terms, presets_for, sort_terms, term_label)
from johndoe.core.optimize import desirability, optimize, process_bounds  # noqa: E402
from johndoe.core.project import Component, Factor, Project, Response  # noqa: E402
from johndoe.core.report import CSS, design_report, fit_report, fmt, table  # noqa: E402

import webgraphs  # noqa: E402

TMP = tempfile.gettempdir()
GOAL_LABELS = {"none": "None (ignore)", "maximize": "Maximize", "minimize": "Minimize",
               "target": "Target", "range": "In range"}


# ------------------------------------------------------------------ helpers
def _clean(v):
    """numpy -> JSON-friendly lists; non finite numbers -> None."""
    if isinstance(v, np.ndarray):
        v = v.tolist()
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, (np.floating, float)):
        f = float(v)
        return f if np.isfinite(f) else None
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def _tmp_path(suffix):
    return os.path.join(TMP, f"jd_{time.time_ns()}{suffix}")


def project_from(d):
    p = Project.from_dict(d)
    p.study_kind = d.get("study_kind") or ""
    return p


def kind_of(p):
    """mcf | doehlert | mixture (the study type chosen in tab 1)."""
    if p.is_mixture:
        return "mixture"
    sk = getattr(p, "study_kind", "")
    if sk in ("mcf", "doehlert"):
        return sk
    return "doehlert" if "doehlert" in (p.design_name or "").lower() else "mcf"


def project_out(p):
    d = p.to_dict()
    d["study_kind"] = kind_of(p)
    return d


def no_css(s):
    return s.replace(CSS, "")


class Fits:
    """Fits computed on demand during one call (the desktop's ensure_fit)."""

    def __init__(self, p):
        self.p = p
        self.cache = {}

    def __call__(self, name):
        if name in self.cache:
            return self.cache[name]
        p = self.p
        if name not in p.resp_names:
            raise ValueError(f"Unknown response {name}")
        if not p.n_runs:
            raise ValueError("No design / data yet.")
        j = p.resp_names.index(name)
        kw = {"sigma_known": p.sigma_known, "df_known": p.df_known} if p.sigma_known else {}
        fit = fit_model(p.X, p.Y[:, j], p.terms_for(name), p.var_names, response=name, **kw)
        self.cache[name] = fit
        return fit


# ------------------------------------------------------------------ design specs
ALPHAS = [("rotatable", "Rotatable"), ("orthogonal", "Orthogonal"), ("face", "Face centred (alpha = 1)"),
          ("spherical", "Spherical (alpha = sqrt k)"), ("custom", "Custom value")]


def _model_options(mix):
    return list(presets_for(mix).items())


def process_designs(k):
    pb_sizes = [n for n in D.plackett_burman_sizes() if n > k]
    max_p = max(0, min(k - 2, 7))
    return [
        ("full2", "Full factorial 2^k", [
            ("center", "Center points", "int", 0, {"max": 50}),
            ("reps", "Replicates of the design", "int", 1, {"min": 1, "max": 10})]),
        ("frac", "Fractional factorial 2^(k-p)", [
            ("p", "p (number of generators)", "int", min(1, max_p), {"min": 0, "max": max_p}),
            ("gens", "Generators", "text", ", ".join(D.default_generators(k, min(1, max_p))) if max_p else "",
             {"tip": "Comma separated, e.g. D=ABC, E=-AB. Letters: A=X1, B=X2, ... (I skipped)"}),
            ("center", "Center points", "int", 0, {"max": 50}),
            ("reps", "Replicates", "int", 1, {"min": 1, "max": 10})]),
        ("pb", "Plackett-Burman (screening)", [
            ("N", "Number of runs", "choice", pb_sizes[0] if pb_sizes else 4,
             {"options": [(n, str(n)) for n in pb_sizes]}),
            ("center", "Center points", "int", 0, {"max": 50})]),
        ("general", "General full factorial (multi-level)", [
            ("levels", "Levels per factor", "text", ",".join(["3"] * k),
             {"tip": "Comma separated number of levels, e.g. 3,3,2"}),
            ("center", "Additional center points", "int", 0, {"max": 50})]),
        ("ccd", "Central composite (Box-Wilson)", [
            ("alpha", "Axial distance", "choice", "rotatable", {"options": ALPHAS}),
            ("custom_alpha", "Custom alpha", "float", 1.0, {"min": 0.1, "max": 10}),
            ("center", "Center points", "int", 4 if k <= 3 else 6, {"max": 50}),
            ("p", "Fraction of factorial part (p)", "int", 0, {"min": 0, "max": max(0, k - 4)}),
            ("inscribed", "Inscribed (axial points at +/-1)", "bool", False)]),
        ("bb", "Box-Behnken", [("center", "Center points", "int", 3, {"max": 50})]),
        ("doehlert", "Doehlert (uniform shell)", [("center", "Center points", "int", 1, {"max": 50})]),
        ("dopt", "D-optimal (exchange algorithm)", [
            ("model", "Model", "choice", "quadratic", {"options": _model_options(False)}),
            ("N", "Number of runs", "int", 0, {"max": 500, "tip": "0 = number of coefficients + 5"}),
            ("levels", "Candidate levels per factor", "int", 3, {"min": 2, "max": 11}),
            ("starts", "Random starts", "int", 10, {"min": 1, "max": 200})]),
        ("lhs", "Latin hypercube (space filling)", [
            ("N", "Number of runs", "int", max(10, 5 * k), {"min": 2, "max": 500})]),
    ]


def mixture_designs(q):
    return [
        ("lattice", "Simplex lattice {q,m}", [
            ("m", "Degree m", "int", 2, {"min": 1, "max": 6}),
            ("axial", "Add axial (interior check) points", "bool", False),
            ("centroid", "Add overall centroid", "bool", True),
            ("creps", "Extra replicates of the centroid", "int", 0, {"max": 20})]),
        ("centroid", "Simplex centroid", [
            ("axial", "Add axial (interior check) points", "bool", False),
            ("creps", "Extra replicates of the centroid", "int", 0, {"max": 20})]),
        ("xvert", "Extreme vertices (constrained mixture)", [
            ("edges", "Include edge centres", "bool", True),
            ("centroid", "Include overall centroid", "bool", True),
            ("interior", "Include interior points", "bool", False)]),
        ("mdopt", "D-optimal mixture (constrained)", [
            ("model", "Model", "choice", "scheffe2", {"options": _model_options(True)}),
            ("N", "Number of runs", "int", 0, {"max": 500, "tip": "0 = number of coefficients + 4"}),
            ("starts", "Random starts", "int", 10, {"min": 1, "max": 200})]),
    ]


DESIGN_INFO = {
    "full2": "All 2^k combinations of the low/high levels. Estimates all main effects and interactions.",
    "frac": "Fraction of the 2^k design. Choose generators to control the aliasing "
            "(resolution is shown after generation).",
    "pb": "Screening design: main effects only, N multiple of 4.",
    "general": "Every combination of the chosen numbers of levels.",
    "ccd": "Factorial + axial (star) + center points, for second-degree models.",
    "bb": "Three-level design for second-degree models, no corner points (k >= 3).",
    "doehlert": "Uniformly distributed points on a sphere; easily extended or moved.",
    "dopt": "Selects the N points of a candidate grid maximizing det(X'X) for the chosen "
            "model (Fedorov exchange).",
    "lhs": "Space-filling design for exploration / non-polynomial modelling.",
    "lattice": "All blends with proportions 0, 1/m, ..., 1 (in pseudo-components).",
    "centroid": "Pure components, binary 50/50 blends, ternary 1/3 blends ... centroid.",
    "xvert": "Vertices of the constrained region (McLean-Anderson) plus optional "
             "edge centres / centroid. Uses lower AND upper bounds.",
    "mdopt": "D-optimal selection among the candidate points of the constrained region.",
}


def design_specs(p):
    kind = kind_of(p)
    if kind == "mixture":
        all_specs, allowed = mixture_designs(p.k), None
    elif kind == "doehlert":
        all_specs, allowed = process_designs(p.k), {"doehlert"}
    else:
        all_specs, allowed = process_designs(p.k), {"full2", "frac", "general"}
    specs = [s for s in all_specs if allowed is None or s[0] in allowed] or all_specs
    if kind == "mcf":  # no center points for the factorial matrices (MCF)
        specs = [(key, lab, [pp for pp in params if pp[0] != "center"]) for key, lab, params in specs]
    return specs


def build_design(p, key, v):
    k = p.k
    if key == "full2":
        return D.design_full_factorial(k, int(v.get("center", 0)), int(v["reps"]))
    if key == "frac":
        gens = [g.strip() for g in str(v["gens"]).split(",") if g.strip()]
        if not gens:
            return D.design_full_factorial(k, int(v.get("center", 0)), int(v["reps"]))
        return D.design_fractional(k, gens, int(v.get("center", 0)), int(v["reps"]))
    if key == "pb":
        return D.design_plackett_burman(k, int(v["N"]), int(v.get("center", 0)))
    if key == "general":
        lv = [int(x) for x in str(v["levels"]).replace(";", ",").split(",") if x.strip()]
        if len(lv) != k or min(lv) < 2:
            raise ValueError(f"Give {k} numbers of levels (each >= 2)")
        return D.design_general_factorial(lv, int(v.get("center", 0)))
    if key == "ccd":
        pfr = int(v["p"])
        gens = D.default_generators(k, pfr) if pfr else []
        return D.design_central_composite(k, v["alpha"], int(v.get("center", 0)), gens,
                                          float(v["custom_alpha"]), bool(v["inscribed"]))
    if key == "bb":
        return D.design_box_behnken(k, int(v.get("center", 0)))
    if key == "doehlert":
        return D.design_doehlert(k, int(v.get("center", 0)))
    if key == "lhs":
        return D.design_lhs(k, int(v["N"]))
    if key == "dopt":
        terms = preset_terms(v["model"], k)
        n = int(v["N"]) or len(terms) + 5
        levels = int(v["levels"])
        if levels ** k > 200000:
            raise ValueError("Candidate grid too large: reduce the number of levels")
        cand = D.grid_candidates([levels] * k)
        idx, ld = D.d_optimal(cand, terms, n, n_starts=int(v["starts"]))
        return D.Design(f"D-optimal, {n} runs", cand[idx], ["D-optimal"] * n, v["model"],
                        [f"D-optimal design for the model '{presets_for(False)[v['model']]}' "
                         f"({len(terms)} coefficients), {n} runs chosen among {len(cand)} "
                         f"candidates ({levels} levels per factor).",
                         f"log det(X'X) = {ld:.4f}"])
    lower, upper = p.mixture_lower, p.mixture_upper
    if key == "lattice":
        return D.design_simplex_lattice(k, int(v["m"]), bool(v["axial"]), bool(v["centroid"]),
                                        int(v["creps"]))
    if key == "centroid":
        return D.design_simplex_centroid(k, bool(v["axial"]), int(v["creps"]))
    if key == "xvert":
        P, types = D.mixture_candidates(lower, upper, bool(v["edges"]), bool(v["centroid"]),
                                        bool(v["interior"]))
        d = D.Design("Extreme vertices", P, types, "scheffe2",
                     [f"Extreme vertices design: {sum(t == 'vertex' for t in types)} vertices, "
                      f"{len(P)} points in total."])
        d.real_matrix = P
        return d
    if key == "mdopt":
        terms = preset_terms(v["model"], k)
        n = int(v["N"]) or len(terms) + 4
        P, types = D.mixture_candidates(lower, upper, True, True, True)
        Z = p.to_model(P)
        idx, ld = D.d_optimal(Z, terms, n, n_starts=int(v["starts"]))
        return D.Design(f"D-optimal mixture, {n} runs", Z[idx], [types[i] for i in idx], v["model"],
                        [f"D-optimal mixture design ({len(terms)} coefficients), {n} runs chosen "
                         f"among {len(P)} candidate points of the constrained region.",
                         f"log det(X'X) = {ld:.4f}"])
    raise ValueError("Unknown design")


# ----------------------------------------------------------------- commands
def cmd_new(d):
    p = Project()
    p.study_kind = "mcf"
    return {"project": project_out(p)}


def cmd_example(d):
    name = d["name"]
    if name == "ccd":
        p = Project(title="Example - reaction yield (CCD)")
        p.factors = [Factor("Temperature", "°C", 60, 100), Factor("Time", "min", 30, 90),
                     Factor("Catalyst", "%", 1, 3)]
        p.responses = [Response("Yield", "%", goal="maximize", low=60, target=90, high=90),
                       Response("Impurity", "%", goal="minimize", low=0.5, target=1, high=3)]
        p.set_design(D.design_central_composite(3, "rotatable", 6))
        rng = np.random.default_rng(7)
        x1, x2, x3 = p.X.T
        p.Y[:, 0] = (82 + 4.5 * x1 + 3 * x2 + 2 * x3 - 3.5 * x1 ** 2 - 2.5 * x2 ** 2 - 1.5 * x3 ** 2
                     + 1.8 * x1 * x2 + rng.normal(0, 0.8, len(x1)))
        p.Y[:, 1] = 1.2 + 0.6 * x1 + 0.2 * x2 + 0.3 * x1 ** 2 + 0.25 * x1 * x2 + rng.normal(0, 0.08, len(x1))
        p.Y = np.round(p.Y, 2)
    elif name == "screening":
        p = Project(title="Example - screening 2^(5-1)")
        p.factors = [Factor("pH", "", 5, 7), Factor("Temp", "°C", 20, 40),
                     Factor("Agitation", "rpm", 100, 300), Factor("Conc", "g/L", 1, 5),
                     Factor("Additive", "%", 0, 2)]
        p.responses = [Response("Activity", "U/mL")]
        p.set_design(D.design_fractional(5, ["E=ABCD"], 0))
        rng = np.random.default_rng(3)
        X = p.X
        p.Y[:, 0] = np.round(50 + 8 * X[:, 0] - 5 * X[:, 3] + 3 * X[:, 0] * X[:, 3]
                             + rng.normal(0, 1, len(X)), 1)
    elif name == "doehlert":
        p = Project(title="Example - Doehlert design (2 factors)")
        p.factors = [Factor("Temperature", "°C", 40, 80, input_mode="step"),
                     Factor("pH", "", 5, 7, input_mode="step")]
        p.responses = [Response("Yield", "%", goal="maximize", low=50, target=80, high=80)]
        p.set_design(D.design_doehlert(2, 3))
        rng = np.random.default_rng(11)
        x1, x2 = p.X.T
        p.Y[:, 0] = np.round(72 + 6 * x1 + 3 * x2 - 5 * x1 ** 2 - 4 * x2 ** 2 + 2 * x1 * x2
                             + rng.normal(0, 0.7, len(x1)), 1)
    elif name == "mixture":
        p = Project(title="Example - three-component blend", study_type="mixture")
        p.components = [Component("Polymer A", "", 0, 1), Component("Polymer B", "", 0, 1),
                        Component("Plasticizer", "", 0, 1)]
        p.responses = [Response("Elongation", "%", goal="maximize", low=10, target=20, high=20)]
        p.set_design(D.design_simplex_lattice(3, 2, axial=True, centroid=True, n_centroid_reps=2))
        rng = np.random.default_rng(5)
        z = p.X
        p.Y[:, 0] = np.round(11.7 * z[:, 0] + 9.4 * z[:, 1] + 16.4 * z[:, 2] + 19 * z[:, 0] * z[:, 1]
                             + 11.4 * z[:, 0] * z[:, 2] - 9.6 * z[:, 1] * z[:, 2]
                             + rng.normal(0, 0.4, len(z)), 2)
    else:
        raise ValueError(f"Unknown example {name}")
    p.study_kind = kind_of(p)
    return {"project": project_out(p)}


def cmd_parse_project(d):
    try:
        data = json.loads(d["text"])
    except ValueError as e:
        raise ValueError(f"This is not a JohnDOE study file (.jdoe): {e}") from None
    if not isinstance(data, dict) or "factors" not in data:
        raise ValueError("This is not a JohnDOE study file (.jdoe).")
    p = project_from(data)
    for r in p.resp_names:
        p.terms_for(r)
    return {"project": project_out(p)}


def cmd_apply_study(d):
    """Tab 1 'Apply': new variables / responses (validated by the page)."""
    p = project_from(d["project"])
    kind = d["kind"]
    is_mix = kind == "mixture"
    if is_mix:
        vars_ = [Component(str(v["name"]), str(v.get("unit", "")), float(v["lower"]), float(v["upper"]))
                 for v in d["variables"]]
    else:
        vars_ = [Factor(str(v["name"]), str(v.get("unit", "")), float(v["low"]), float(v["high"]),
                        input_mode="step" if kind == "doehlert" else "bounds") for v in d["variables"]]
    resp = []
    for r in d["responses"]:
        old = next((x for x in p.responses if x.name == r["name"]), None)
        new = Response(**asdict(old)) if old else Response(str(r["name"]))
        new.unit = str(r.get("unit", ""))
        resp.append(new)
    p.title = str(d.get("title") or "").strip() or "Study"
    factors = vars_ if not is_mix else p.factors
    comps = vars_ if is_mix else p.components
    cleared = p.set_variables("mixture" if is_mix else "process", factors, comps)
    p.set_responses(resp)
    p.study_kind = kind
    for r in p.resp_names:
        if p.n_runs:
            p.terms_for(r)
    return {"project": project_out(p), "cleared": cleared}


def cmd_design_forms(d):
    p = project_from(d["project"])
    out = []
    for key, label, params in design_specs(p):
        info = DESIGN_INFO.get(key, "")
        if p.is_mixture and key in ("lattice", "centroid"):
            info += " Upper bounds of components are not taken into account."
        ps = []
        for spec in params:
            k2, lab, kind, default = spec[:4]
            extra = dict(spec[4]) if len(spec) > 4 else {}
            item = {"key": k2, "label": lab, "kind": kind, "default": default}
            for e in ("min", "max", "tip"):
                if e in extra:
                    item[e] = extra[e]
            if "options" in extra:
                item["options"] = [[o[0], o[1]] for o in extra["options"]]
            ps.append(item)
        out.append({"key": key, "label": label, "info": info, "params": ps})
    return {"forms": out, "kind": kind_of(p), "k": p.k}


def cmd_default_gens(d):
    k, pp = int(d["k"]), int(d["p"])
    return {"gens": ", ".join(D.default_generators(k, pp)) if pp else ""}


def cmd_generate(d):
    p = project_from(d["project"])
    des = build_design(p, d["key"], d["values"])
    p.set_design(des, randomize=bool(d.get("randomize")))
    if p.is_mixture:
        R = p.real_matrix()
        bad = int(np.sum(np.any(R > p.mixture_upper + 1e-9, axis=1)))
        if bad:
            p.design_notes.append(f"WARNING: {bad} run(s) exceed component upper bounds. "
                                  "Use an extreme vertices or D-optimal design.")
    return {"project": project_out(p), "name": des.name, "n": p.n_runs}


def cmd_design_view(d):
    p = project_from(d["project"])
    model = d.get("model") or p.default_model
    presets = list(presets_for(p.is_mixture).items())
    if model not in dict(presets):
        model = presets[0][0]
    terms = preset_terms(model, p.k) if p.n_runs else None
    return {"coded": p.X, "real": p.real_matrix(), "types": p.point_types,
            "report": no_css(design_report(p, terms)), "presets": presets, "model": model}


def cmd_import_csv(d):
    p = project_from(d["project"])
    path = _tmp_path(".csv")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(d["text"])
    try:
        p.import_csv(path)
    finally:
        os.remove(path)
    return {"project": project_out(p)}


def cmd_export_csv(d):
    p = project_from(d["project"])
    path = _tmp_path(".csv")
    p.export_csv(path, coded=bool(d.get("coded")))
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    os.remove(path)
    return {"text": txt}


def cmd_model_terms(d):
    p = project_from(d["project"])
    r = d["response"]
    terms = p.terms_for(r)
    cand = sort_terms(candidate_terms(p.k, p.is_mixture) + list(terms))
    presets = [{"key": key, "label": lab, "terms": [list(t) for t in preset_terms(key, p.k)]}
               for key, lab in presets_for(p.is_mixture).items()]
    return {"terms": [list(t) for t in terms],
            "preset": identify_preset(terms, p.k, p.is_mixture) or "custom",
            "candidates": [{"term": list(t), "coef": coef_label(t), "label": term_label(t, p.var_names)}
                           for t in cand],
            "presets": presets}


def cmd_fit(d):
    p = project_from(d["project"])
    fits = Fits(p)
    return {"html": no_css(fit_report(p, fits(d["response"])))}


def cmd_fit_all(d):
    p = project_from(d["project"])
    fits = Fits(p)
    reports, errors = {}, []
    for r in p.resp_names:
        try:
            reports[r] = no_css(fit_report(p, fits(r)))
        except ValueError as e:
            errors.append(f"{r}: {e}")
    return {"reports": reports, "errors": errors}


def cmd_eliminate(d):
    p = project_from(d["project"])
    r = d["response"]
    j = p.resp_names.index(r)
    kw = {"sigma_known": p.sigma_known, "df_known": p.df_known} if p.sigma_known else {}
    before = len(p.terms_for(r))
    fit, terms = backward_elimination(p.X, p.Y[:, j], p.terms_for(r), p.var_names,
                                      alpha=float(d.get("alpha", 0.05)), **kw)
    fit.response = r
    p.models[r] = terms
    return {"terms": [list(t) for t in terms], "html": no_css(fit_report(p, fit)),
            "removed": before - len(terms)}


def cmd_report(d):
    p = project_from(d["project"])
    fits = Fits(p)
    title = html.escape(p.title)
    parts = [f"<html><head><meta charset='utf-8'><title>{title}</title></head><body>",
             f"<h1>{title}</h1>", design_report(p)]
    for r in d.get("responses") or p.resp_names:
        try:
            parts.append(fit_report(p, fits(r)))
        except ValueError:
            continue
    parts.append("</body></html>")
    return {"html": "".join(parts)}


def cmd_optimize(d):
    p = project_from(d["project"])
    active = [r for r in p.responses if r.goal != "none"]
    if not active:
        raise ValueError("Choose a goal for at least one response.")
    for r in active:
        if r.high <= r.low:
            raise ValueError(f"{r.name}: the upper limit must be greater than the lower limit.")
        if r.goal == "target" and not (r.low < r.target < r.high):
            raise ValueError(f"{r.name}: the target must lie between the limits.")
    fits = Fits(p)
    all_fits = {}
    for r in active:
        all_fits[r.name] = fits(r.name)
    for name in p.resp_names:
        if name not in all_fits:
            try:
                all_fits[name] = fits(name)
            except ValueError:
                pass
    res = optimize(p, all_fits, p.responses)
    out = ["<h2>Optimum found</h2>", f"<p><b>Overall desirability D = {res['D']:.4f}</b></p>"]
    if res["D"] <= 0:
        out.append("<p class='warn'>No point satisfies all the goals simultaneously "
                   "(D = 0). Relax the limits.</p>")
    rows = [(html.escape(p.var_label(j)), fmt(res["real"][j]), fmt(res["x"][j])) for j in range(p.k)]
    out.append(table(["Variable", "Real value", "Coded / pseudo value"], rows))
    rows = []
    for name, (y, ci, pi) in res["preds"].items():
        rr = next(r for r in p.responses if r.name == name)
        dd = res["d"].get(name)
        rows.append((html.escape(name), fmt(y),
                     f"[{fmt(y - ci)} ; {fmt(y + ci)}]" if np.isfinite(ci) else "&mdash;",
                     f"[{fmt(y - pi)} ; {fmt(y + pi)}]" if np.isfinite(pi) else "&mdash;",
                     GOAL_LABELS[rr.goal], fmt(dd) if dd is not None else ""))
    out.append(table(["Response", "Predicted", "95 % CI of the mean", "95 % prediction interval",
                      "Goal", "d"], rows))
    out.append("<p class='note'>Search domain: the experimental domain of the design "
               + ("(mixture constraints)." if p.is_mixture else "(min/max of each coded factor).")
               + " Check the optimum with confirmation experiments.</p>")
    return {"html": "".join(out), "real": res["real"], "D": res["D"]}


def cmd_predict(d):
    p = project_from(d["project"])
    real = np.array([np.nan if v is None else float(v) for v in d["real"]], float)
    if len(real) != p.k or not np.all(np.isfinite(real)):
        raise ValueError("Give a value for every variable.")
    if p.is_mixture and abs(real.sum() - 1) > 1e-6:
        raise ValueError(f"Mixture proportions must sum to 1 (sum = {real.sum():.6g}).")
    Z = p.to_model(real[None, :])
    fits = Fits(p)
    rows = []
    for r in p.responses:
        try:
            f = fits(r.name)
        except ValueError:
            continue
        y, ci, pi = (float(v[0]) for v in f.predict(Z))
        dd = desirability(np.array([y]), r.goal, r.low, r.high, r.target, r.s, r.t)[0] \
            if r.goal != "none" else None
        rows.append((html.escape(r.name), fmt(y),
                     f"[{fmt(y - ci)} ; {fmt(y + ci)}]" if np.isfinite(ci) else "&mdash;",
                     f"[{fmt(y - pi)} ; {fmt(y + pi)}]" if np.isfinite(pi) else "&mdash;",
                     fmt(dd) if dd is not None else ""))
    if not rows:
        raise ValueError("No response can be fitted yet.")
    out = ["<h2>Prediction</h2>",
           table(["Variable", "Real value", "Coded / pseudo"],
                 [(html.escape(p.var_label(j)), fmt(real[j]), fmt(Z[0, j])) for j in range(p.k)])]
    if not p.is_mixture:
        b = process_bounds(p)
        outside = [p.var_names[j] for j in range(p.k) if not (b[j][0] - 1e-9 <= Z[0, j] <= b[j][1] + 1e-9)]
        if outside:
            out.append("<p class='warn'>Extrapolation outside the experimental domain for: "
                       + ", ".join(map(html.escape, outside)) + "</p>")
    out.append(table(["Response", "Predicted", "95 % CI of the mean", "95 % prediction interval", "d"], rows))
    return {"html": "".join(out)}


def cmd_plot(d):
    p = project_from(d["project"])
    fig = webgraphs.plot(p, d["opts"], Fits(p), kind_of(p), d.get("lang", "en"))
    return {"fig": fig}


COMMANDS = {"new": cmd_new, "example": cmd_example, "parse_project": cmd_parse_project,
            "apply_study": cmd_apply_study, "design_forms": cmd_design_forms,
            "default_gens": cmd_default_gens, "generate": cmd_generate, "design_view": cmd_design_view,
            "import_csv": cmd_import_csv, "export_csv": cmd_export_csv, "model_terms": cmd_model_terms,
            "fit": cmd_fit, "fit_all": cmd_fit_all, "eliminate": cmd_eliminate, "report": cmd_report,
            "optimize": cmd_optimize, "predict": cmd_predict, "plot": cmd_plot}


def api(cmd, payload):
    try:
        p = json.loads(payload) if isinstance(payload, str) else payload
        out = COMMANDS[cmd](p)
        return json.dumps(_clean(out))
    except Exception as exc:
        tb = traceback.format_exc()
        inner = exc
        while inner.__cause__ is not None:
            inner = inner.__cause__
        msg = str(inner) if isinstance(inner, ValueError) else f"{inner.__class__.__name__}: {inner}"
        return json.dumps({"error": msg, "trace": tb})
