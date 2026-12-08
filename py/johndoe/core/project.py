"""Study / project data model with JSON persistence and CSV exchange."""
from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field

import numpy as np

from .models import preset_terms, presets_for

FILE_VERSION = 1


@dataclass
class Factor:
    name: str
    unit: str = ""
    low: float = -1.0
    high: float = 1.0
    level_minus: str = ""
    level_plus: str = ""
    input_mode: str = "bounds"  # "bounds" (-1 / +1) or "step" (center / step)

    @property
    def center(self):
        return (self.low + self.high) / 2.0

    @property
    def step(self):
        return (self.high - self.low) / 2.0

    def set_from_center_step(self, center: float, step: float):
        self.low = float(center) - float(step)
        self.high = float(center) + float(step)


@dataclass
class Component:
    name: str
    unit: str = ""
    lower: float = 0.0
    upper: float = 1.0


@dataclass
class Response:
    name: str
    unit: str = ""
    goal: str = "none"        # none | maximize | minimize | target | range
    low: float = 0.0
    target: float = 50.0
    high: float = 100.0
    s: float = 1.0            # shape exponent (lower side)
    t: float = 1.0            # shape exponent (upper side)
    importance: float = 1.0


@dataclass
class Project:
    title: str = "New study"
    study_type: str = "process"   # process | mixture
    factors: list = field(default_factory=lambda: [Factor("X1", "", -1, 1), Factor("X2", "", -1, 1),
                                                   Factor("X3", "", -1, 1)])
    components: list = field(default_factory=lambda: [Component("A"), Component("B"), Component("C")])
    responses: list = field(default_factory=lambda: [Response("Y1")])
    design_name: str = ""
    design_notes: list = field(default_factory=list)
    X: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))   # model variables
    Y: np.ndarray = field(default_factory=lambda: np.zeros((0, 1)))
    point_types: list = field(default_factory=list)
    run_order: list = field(default_factory=list)
    default_model: str = "linear"
    models: dict = field(default_factory=dict)  # response name -> list of term tuples
    sigma_known: float | None = None
    df_known: int | None = None
    path: str | None = None

    # ------------------------------------------------------------ basics
    @property
    def is_mixture(self):
        return self.study_type == "mixture"

    @property
    def variables(self):
        return self.components if self.is_mixture else self.factors

    @property
    def k(self):
        return len(self.variables)

    @property
    def var_names(self):
        return [v.name for v in self.variables]

    @property
    def resp_names(self):
        return [r.name for r in self.responses]

    @property
    def n_runs(self):
        return self.X.shape[0]

    def var_label(self, j):
        v = self.variables[j]
        return f"{v.name} ({v.unit})" if v.unit else v.name

    # ------------------------------------------------------------ coding
    @property
    def mixture_lower(self):
        return np.array([c.lower for c in self.components], float)

    @property
    def mixture_upper(self):
        return np.array([c.upper for c in self.components], float)

    def pseudo_range(self):
        return 1.0 - self.mixture_lower.sum()

    def to_real(self, Xm):
        Xm = np.atleast_2d(np.asarray(Xm, float))
        if self.is_mixture:
            return self.mixture_lower + self.pseudo_range() * Xm
        c = np.array([f.center for f in self.factors])
        s = np.array([f.step for f in self.factors])
        return c + Xm * s

    def to_model(self, Xr):
        Xr = np.atleast_2d(np.asarray(Xr, float))
        if self.is_mixture:
            r = self.pseudo_range()
            return (Xr - self.mixture_lower) / (r if r > 0 else 1.0)
        c = np.array([f.center for f in self.factors])
        s = np.array([f.step for f in self.factors])
        s = np.where(s == 0, 1.0, s)
        return (Xr - c) / s

    def real_matrix(self):
        return self.to_real(self.X) if self.n_runs else np.zeros((0, self.k))

    # ------------------------------------------------------------ design / data
    def set_design(self, design, randomize=False, seed=None):
        if design.real_matrix is not None:
            self.X = self.to_model(design.real_matrix)
        else:
            self.X = np.asarray(design.matrix, float).copy()
        n = self.X.shape[0]
        self.Y = np.full((n, len(self.responses)), np.nan)
        self.point_types = list(design.point_types)
        self.design_name = design.name
        self.design_notes = list(design.notes)
        self.default_model = design.default_model
        order = np.arange(1, n + 1)
        if randomize:
            order = np.random.default_rng(seed).permutation(n) + 1
        self.run_order = [int(o) for o in order]
        self.models = {r.name: preset_terms(design.default_model, self.k) for r in self.responses}

    def terms_for(self, response_name):
        if response_name not in self.models:
            preset = self.default_model if self.default_model in presets_for(self.is_mixture) else (
                "scheffe2" if self.is_mixture else "linear")
            self.models[response_name] = preset_terms(preset, self.k)
        return self.models[response_name]

    def add_run(self, xm=None):
        xm = np.zeros(self.k) if xm is None else np.asarray(xm, float)
        if self.is_mixture and xm.sum() == 0:
            xm = np.full(self.k, 1.0 / self.k)
        self.X = np.vstack([self.X.reshape(-1, self.k), xm])
        self.Y = np.vstack([self.Y.reshape(-1, len(self.responses)), np.full(len(self.responses), np.nan)])
        self.point_types.append("added")
        self.run_order.append(max(self.run_order, default=0) + 1)

    def delete_runs(self, rows):
        keep = [i for i in range(self.n_runs) if i not in set(rows)]
        self.X = self.X[keep]
        self.Y = self.Y[keep]
        self.point_types = [self.point_types[i] for i in keep]
        order = [self.run_order[i] for i in keep]
        rank = {o: r + 1 for r, o in enumerate(sorted(order))}
        self.run_order = [rank[o] for o in order]

    def randomize(self, seed=None):
        self.run_order = [int(o) for o in np.random.default_rng(seed).permutation(self.n_runs) + 1]

    def set_responses(self, new_responses):
        """Replace response definitions, keeping data columns matched by name."""
        old = {r.name: j for j, r in enumerate(self.responses)}
        Y = np.full((self.n_runs, len(new_responses)), np.nan)
        models = {}
        for j, r in enumerate(new_responses):
            if r.name in old and self.Y.shape[1] > old[r.name]:
                Y[:, j] = self.Y[:, old[r.name]]
            if r.name in self.models:
                models[r.name] = self.models[r.name]
        self.responses = list(new_responses)
        self.Y = Y
        self.models = models

    def set_variables(self, study_type, factors, components):
        """Change factors / components. Clears the design if the dimension changes."""
        old_k, old_type = self.k, self.study_type
        self.study_type = study_type
        self.factors = list(factors)
        self.components = list(components)
        if self.k != old_k or study_type != old_type:
            self.clear_design()
            return True
        return False

    def clear_design(self):
        self.X = np.zeros((0, self.k))
        self.Y = np.zeros((0, len(self.responses)))
        self.point_types, self.run_order = [], []
        self.design_name, self.design_notes = "", []
        self.models = {}

    # ------------------------------------------------------------ persistence
    def to_dict(self):
        def arr(a):
            return [[None if not np.isfinite(v) else float(v) for v in row] for row in np.asarray(a)]
        return {
            "app": "JohnDOE", "version": FILE_VERSION,
            "title": self.title, "study_type": self.study_type,
            "factors": [asdict(f) for f in self.factors],
            "components": [asdict(c) for c in self.components],
            "responses": [asdict(r) for r in self.responses],
            "design_name": self.design_name, "design_notes": self.design_notes,
            "X": arr(self.X), "Y": arr(self.Y),
            "point_types": self.point_types, "run_order": self.run_order,
            "default_model": self.default_model,
            "models": {k: [list(t) for t in v] for k, v in self.models.items()},
            "sigma_known": self.sigma_known, "df_known": self.df_known,
        }

    @classmethod
    def from_dict(cls, d):
        p = cls()
        p.title = d.get("title", "Study")
        p.study_type = d.get("study_type", "process")
        p.factors = [Factor(**f) for f in d.get("factors", [])]
        p.components = [Component(**c) for c in d.get("components", [])]
        p.responses = [Response(**r) for r in d.get("responses", [])]
        p.design_name = d.get("design_name", "")
        p.design_notes = d.get("design_notes", [])

        def arr(a, ncol):
            if not a:
                return np.zeros((0, ncol))
            return np.array([[np.nan if v is None else v for v in row] for row in a], float)
        p.X = arr(d.get("X"), p.k)
        p.Y = arr(d.get("Y"), len(p.responses))
        p.point_types = d.get("point_types", [""] * p.n_runs)
        p.run_order = d.get("run_order", list(range(1, p.n_runs + 1)))
        p.default_model = d.get("default_model", "linear")
        p.models = {k: [tuple(t) for t in v] for k, v in d.get("models", {}).items()}
        p.sigma_known = d.get("sigma_known")
        p.df_known = d.get("df_known")
        return p

    def save(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=1)
        self.path = path

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as fh:
            p = cls.from_dict(json.load(fh))
        p.path = path
        return p

    # ------------------------------------------------------------ CSV
    def export_csv(self, path, coded=False):
        R = self.X if coded else self.real_matrix()
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["Run", "Order", "Type"] + self.var_names + self.resp_names)
            for i in range(self.n_runs):
                w.writerow([i + 1, self.run_order[i], self.point_types[i]]
                           + [f"{v:.6g}" for v in R[i]]
                           + ["" if not np.isfinite(v) else f"{v:.6g}" for v in self.Y[i]])

    def import_csv(self, path):
        """Import a worksheet. Columns matched by name: factors (real units) and responses.

        Unknown numeric columns after the factors become new responses."""
        with open(path, newline="", encoding="utf-8-sig") as fh:
            sample = fh.read(4096)
            fh.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
            except csv.Error:
                dialect = csv.excel
            rows = [r for r in csv.reader(fh, dialect) if any(c.strip() for c in r)]
        if len(rows) < 2:
            raise ValueError("The file contains no data.")
        header = [h.strip() for h in rows[0]]
        data = rows[1:]

        def num(s):
            s = s.strip().replace(",", ".")
            if s == "":
                return np.nan
            return float(s)

        missing = [v for v in self.var_names if v not in header]
        if missing:
            raise ValueError("Missing factor columns in the file: " + ", ".join(missing)
                             + "\nColumn headers must match the factor names.")
        Xr = np.array([[num(r[header.index(v)]) for v in self.var_names] for r in data])
        skip = set(self.var_names) | {"Run", "Order", "Type"}
        resp_cols = [h for h in header if h not in skip and h]
        new_resp = list(self.responses)
        for h in resp_cols:
            if h not in self.resp_names:
                new_resp.append(Response(h))
        self.responses = new_resp
        Y = np.full((len(data), len(new_resp)), np.nan)
        for j, r in enumerate(new_resp):
            if r.name in header:
                c = header.index(r.name)
                Y[:, j] = [num(row[c]) if c < len(row) else np.nan for row in data]
        self.X = self.to_model(Xr)
        self.Y = Y
        tcol = header.index("Type") if "Type" in header else None
        ocol = header.index("Order") if "Order" in header else None
        self.point_types = [row[tcol] if tcol is not None else "imported" for row in data]
        try:
            self.run_order = [int(float(row[ocol])) for row in data] if ocol is not None else \
                list(range(1, len(data) + 1))
        except ValueError:
            self.run_order = list(range(1, len(data) + 1))
        self.design_name = self.design_name or "Imported design"
        for r in self.resp_names:
            self.terms_for(r)
