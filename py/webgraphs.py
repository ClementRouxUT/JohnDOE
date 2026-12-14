"""Graphics of tab 5 as Plotly figures (port of the desktop graphics_tab, matplotlib).

plot(project, opts, fits, study_kind, lang) -> {"data": [...], "layout": {...}}
"""
import numpy as np
from scipy import stats

from johndoe.core.analysis import half_normal_scores, normal_scores
from johndoe.core.models import coef_label, model_matrix, term_degree
from johndoe.core.optimize import overall_desirability, process_bounds

SQ3 = np.sqrt(3) / 2
GRID = "#eceff4"

def _scale(colors):
    n = len(colors) - 1
    return [[i / n, c] for i, c in enumerate(colors)]


# plotly.js only knows Viridis / Cividis by name: the matplotlib maps are given explicitly
COLORSCALES = {
    "viridis": ("Viridis", False),
    "plasma": (_scale(["#0d0887", "#46039f", "#7201a8", "#9c179e", "#bd3786", "#d8576b", "#ed7953",
                       "#fb9f3a", "#fdca26", "#f0f921"]), False),
    "RdYlBu": (_scale(["#a50026", "#d73027", "#f46d43", "#fdae61", "#fee090", "#ffffbf", "#e0f3f8",
                       "#abd9e9", "#74add1", "#4575b4", "#313695"]), False),
    "cividis": ("Cividis", False),
    "magma_r": (_scale(["#000004", "#180f3d", "#440f76", "#721f81", "#9e2f7f", "#cd4071", "#f1605d",
                        "#fd9668", "#feca8d", "#fcfdbf"]), True),
}
NEEDS_FIT = {"contour", "surface", "coef", "pareto", "halfnormal", "main", "interaction", "obs_pred",
             "resid_pred", "resid_order", "resid_normal", "ternary", "trace"}

FR = {
    "Boxplot & experimental points": "Boxplot & points expérimentaux",
    "Max / upper whisker": "Max / Moustache haute", "Median (Q2)": "Médiane (Q2)",
    "Min / lower whisker": "Min / Moustache basse", "Mean": "Moyenne",
    "Experimental points": "Points expérimentaux", "experiments": "expériences",
    "Circle (radius 1)": "Cercle (rayon 1)", "Doehlert hexagon": "Hexagone Doehlert",
    "Target point Y": "Point cible Y", "Acceptable zone": "Zone acceptable",
    "criterion": "critère", "criteria": "critères", " and ": " et ",
    "(no point satisfies all criteria)": "(aucun point conforme)",
    "Limit": "Limite", "outside range": "hors plage",
    "Coefficients": "Coefficients", "(95 % confidence intervals)": "(intervalles de confiance à 95 %)",
    "(dashed: Lenth margin of error)": "(tirets : marge d'erreur de Lenth)",
    "Coefficient value": "Valeur du coefficient", "Pareto chart": "Diagramme de Pareto",
    "|t| (standardized effect)": "|t| (effet standardisé)", "5 % threshold": "seuil 5 %",
    "Half-normal (Daniel) plot": "Graphe semi-normal (Daniel)", "Half-normal score": "Score semi-normal",
    "Response traces (other factors at the fixed values), 95 % CI":
        "Traces de la réponse (autres facteurs aux valeurs fixées), IC 95 %",
    "Interaction": "Interaction", "Predicted": "Prédit", "Observed": "Observé",
    "Residuals": "Résidus", "Residual": "Résidu", "Studentized residual": "Résidu studentisé",
    "Residuals vs run order": "Résidus selon l'ordre des essais", "Run order": "Ordre des essais",
    "Normal probability plot": "Droite de Henry (probabilité normale)", "Normal score": "Score normal",
    "Variance function d(x) = var(y)/σ²": "Fonction de variance d(x) = var(y)/σ²",
    "Overall desirability D": "Désirabilité globale D",
    "Design points (projection on the pseudo-component simplex)":
        "Points du plan (projection sur le simplexe des pseudo-composantes)",
    "Response trace plot (Cox direction)": "Traces de la réponse (direction de Cox)",
    "Deviation from the reference blend (centroid), real proportion":
        "Écart au mélange de référence (centre), proportion réelle",
    "Choose two different factors for the axes.": "Choisissez deux facteurs différents pour les axes.",
    "Choose two different factors.": "Choisissez deux facteurs différents.",
    "Choose three different components.": "Choisissez trois composantes différentes.",
    "Give a valid Min value for the iso-response curves.":
        "Saisissez une valeur Min valide pour les courbes isoréponses.",
    "Give a step > 0 for the iso-response curves.":
        "Saisissez un Pas strictement positif (> 0) pour les courbes isoréponses.",
    "Too many levels with this step: increase the step or adjust Min.":
        "Trop de niveaux générés avec ce Pas : augmentez le Pas ou ajustez Min.",
    "Give a number for the red limit.": "Saisissez une valeur numérique pour la limite rouge.",
    "Tick at least one response in the Zone tab.": "Cochez au moins une réponse dans l'onglet « Zone ».",
    "Give and tick at least one target Y value in the lower table.":
        "Renseignez et cochez au moins une valeur Y cible dans le tableau du bas.",
}


class Plotter:
    def __init__(self, p, o, fits, study_kind, lang):
        self.p, self.o, self.fits, self.kind_mode, self.lang = p, o, fits, study_kind, lang
        self.data, self.layout = [], {}

    def T(self, s):
        return FR.get(s, s) if self.lang == "fr" else s

    # ------------------------------------------------------------------ options
    def opt(self, key, default=None):
        v = self.o.get(key)
        return default if v is None else v

    @property
    def resp(self):
        return self.o.get("response") or (self.p.resp_names[0] if self.p.resp_names else "")

    def axes_idx(self):
        ax = list(self.opt("axes", [0, 1, 2]))
        while len(ax) < 3:
            ax.append(0)
        return [int(a) for a in ax]

    def resp_title(self):
        r = self.resp
        u = next((x.unit for x in self.p.responses if x.name == r), "")
        return f"{r} ({u})" if u else r

    def fixed_real(self):
        p = self.p
        vals = []
        fx = list(self.opt("fixed", []))
        for j, var in enumerate(p.variables):
            txt = str(fx[j]).strip() if j < len(fx) and fx[j] is not None else ""
            if not txt:
                vals.append(var.lower if p.is_mixture else var.center)
            else:
                v = num(txt)
                if not np.isfinite(v):
                    raise ValueError(f"Give a valid number for {p.var_names[j]}")
                vals.append(v)
        return np.array(vals)

    def entered_others(self, exclude):
        p = self.p
        fx = list(self.opt("fixed", []))
        out = []
        for m in range(p.k):
            if m in exclude or m >= len(fx):
                continue
            v = num(fx[m])
            if np.isfinite(v):
                out.append(f"{p.var_names[m]} = {fnum(v, 4)}")
        return out

    def colorscale(self, what):
        if self.kind_mode == "mcf":
            name = "viridis"
        elif what == "variance":
            name = "magma_r"
        else:
            name = self.opt("cmap", "viridis")
        return COLORSCALES.get(name, ("Viridis", False))

    def surface_mode(self):
        return self.kind_mode != "mcf"

    # ------------------------------------------------------------------ layout
    def base_layout(self, title, xlab="", ylab="", legend=True):
        self.layout = {
            "title": {"text": title.replace("\n", "<br>"), "font": {"size": 14}},
            "margin": {"l": 70, "r": 30, "t": 70 if "\n" in title else 50, "b": 60},
            "xaxis": {"title": {"text": xlab}, "gridcolor": GRID, "zeroline": False},
            "yaxis": {"title": {"text": ylab}, "gridcolor": GRID, "zeroline": False},
            "plot_bgcolor": "#fff", "paper_bgcolor": "#fff", "hovermode": "closest",
            "showlegend": legend, "annotations": [], "shapes": [],
        }
        return self.layout

    def hline(self, y, color="black", dash="solid", width=1):
        self.layout["shapes"].append({"type": "line", "xref": "paper", "x0": 0, "x1": 1, "y0": y, "y1": y,
                                      "line": {"color": color, "dash": dash, "width": width}})

    def note(self, text, x, y, xanchor, yanchor, color="#111", bg="white", border="#444", size=11):
        self.layout["annotations"].append({
            "text": text.replace("\n", "<br>"), "xref": "paper", "yref": "paper", "x": x, "y": y,
            "xanchor": xanchor, "yanchor": yanchor, "showarrow": False, "align": "left",
            "font": {"size": size, "color": color}, "bgcolor": bg, "bordercolor": border, "borderwidth": 1,
            "borderpad": 4, "opacity": 0.95})

    # ------------------------------------------------------------------ fields
    def fit(self):
        return self.fits(self.resp)

    def field(self, what, Zm, fit=None):
        p = self.p
        if what == "response":
            return fit.predict(Zm)[0]
        if what == "variance":
            terms = p.terms_for(self.resp)
            F = model_matrix(p.X, terms)
            if np.linalg.matrix_rank(F) < F.shape[1]:
                raise ValueError("The model is not estimable with this design.")
            inv = np.linalg.inv(F.T @ F)
            G = model_matrix(Zm, terms)
            return np.einsum("ij,jk,ik->i", G, inv, G)
        if what == "desir":
            fits = {r.name: self.fits(r.name) for r in p.responses if r.goal != "none"}
            if not fits:
                raise ValueError("Define goals for the responses in the Optimization tab first.")
            preds = {n: f.predict(Zm)[0] for n, f in fits.items()}
            D, _ = overall_desirability(preds, p.responses)
            return D
        raise ValueError(what)

    def levels(self, F):
        fmin, fmax = float(np.nanmin(F)), float(np.nanmax(F))
        if self.opt("levels_mode", "auto") == "step":
            vmin, vstep = num(self.opt("vmin", "")), num(self.opt("vstep", ""))
            if not np.isfinite(vmin):
                raise ValueError(self.T("Give a valid Min value for the iso-response curves."))
            if not (np.isfinite(vstep) and vstep > 0):
                raise ValueError(self.T("Give a step > 0 for the iso-response curves."))
            if vmin > fmax:
                raise ValueError(f"Min ({vmin:g}) > max ({fmax:g}).")
            start = vmin if vmin >= fmin else vmin + np.ceil((fmin - vmin) / vstep) * vstep
            if start > fmax + 1e-12 * vstep:
                start = fmin
            arr = np.arange(start, fmax + vstep * 0.5, vstep, dtype=float)
            if len(arr) < 2:
                arr = np.array([start, start + vstep], dtype=float)
            if len(arr) > 500:
                raise ValueError(self.T("Too many levels with this step: increase the step or adjust Min."))
            return arr
        n = int(self.opt("levels", 12))
        if np.isclose(fmin, fmax):
            return np.linspace(fmin - 0.5, fmax + 0.5, n)
        return np.linspace(fmin, fmax, n)

    def contour_trace(self, x, y, F, levels, what, title, hover, customdata=None):
        cs, rev = self.colorscale(what)
        size = float(levels[1] - levels[0]) if len(levels) > 1 else 1.0
        tr = {"type": "contour", "x": x, "y": y, "z": F, "colorscale": cs, "reversescale": rev,
              "contours": {"start": float(levels[0]), "end": float(levels[-1]), "size": size,
                           "coloring": "fill", "showlabels": bool(self.opt("labels", True)),
                           "labelfont": {"size": 10, "color": "black"}, "labelformat": ".3g"},
              "line": {"color": "black", "width": 0.6}, "connectgaps": False,
              "colorbar": {"title": {"text": title, "side": "right"}, "thickness": 16},
              "hovertemplate": hover, "name": ""}
        if customdata is not None:
            tr["customdata"] = customdata
        return tr

    def mask_heat(self, x, y, mask, color, opacity):
        """Shade the region where mask is True. Drawn as a contour trace: plotly always
        draws heatmaps below contour traces, so a heatmap would be hidden by the map."""
        h = color.lstrip("#")
        rgba = f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{opacity})"
        clear = "rgba(0,0,0,0)"
        return {"type": "contour", "x": x, "y": y, "z": mask.astype(float), "zmin": 0, "zmax": 1,
                "autocontour": False, "contours": {"start": 0.5, "end": 0.5, "size": 1, "coloring": "fill",
                                                   "showlines": False},
                "colorscale": [[0, clear], [0.5, clear], [0.5, rgba], [1, rgba]],
                "line": {"width": 0}, "showscale": False, "hoverinfo": "skip", "showlegend": False}

    def mask_field(self, x, y, f, level, shade_above, color, opacity):
        """Shade the region f > level (shade_above) or f < level, with a smooth boundary.
        Returns None when nothing is shaded."""
        if not shade_above:
            # plotly fills the region above a single level reliably, but not the one below:
            # shading f < level is drawn as shading -f > -level
            f, level, shade_above = -np.asarray(f, float), -level, True
        fmin, fmax = float(np.nanmin(f)), float(np.nanmax(f))
        if not fmin < level < fmax:
            everywhere = (fmin >= level) if shade_above else (fmax <= level)
            return self.mask_heat(x, y, np.ones(np.shape(f), bool), color, opacity) if everywhere else None
        h = color.lstrip("#")
        rgba = f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{opacity})"
        clear = "rgba(0,0,0,0)"
        lo, hi = (clear, rgba) if shade_above else (rgba, clear)
        p = (level - fmin) / (fmax - fmin)
        return {"type": "contour", "x": x, "y": y, "z": f, "zmin": fmin, "zmax": fmax, "autocontour": False,
                "contours": {"start": level, "end": level, "size": fmax - fmin, "coloring": "fill",
                             "showlines": False},
                "colorscale": [[0, lo], [p, lo], [p, hi], [1, hi]],
                "line": {"width": 0}, "showscale": False, "hoverinfo": "skip", "showlegend": False}

    def line_contour(self, x, y, F, level, color, width, name=None, label=True):
        return {"type": "contour", "x": x, "y": y, "z": F, "showscale": False, "hoverinfo": "skip",
                "colorscale": [[0, color], [1, color]],
                "contours": {"start": level, "end": level, "size": 1, "coloring": "lines",
                             "showlabels": label, "labelfont": {"color": color, "size": 11},
                             "labelformat": ".4g"},
                "line": {"color": color, "width": width}, "name": name or "",
                "showlegend": bool(name)}

    # ------------------------------------------------------------------ dispatch
    def run(self):
        k = self.o.get("kind", "boxplot")
        fn = getattr(self, f"plot_{k}", None)
        if fn is None:
            raise ValueError(f"Unknown graph {k}")
        fit = self.fit() if k in NEEDS_FIT else None
        fn(fit)
        return {"data": self.data, "layout": self.layout}

    # ------------------------------------------------------------------ boxplot
    def plot_boxplot(self, fit):
        p = self.p
        r_idx = p.resp_names.index(self.resp) if self.resp in p.resp_names else 0
        col = p.Y[:, r_idx] if p.n_runs and r_idx < p.Y.shape[1] else np.array([])
        mask = np.isfinite(col)
        y, runs = col[mask], np.where(mask)[0] + 1
        if len(y) == 0:
            raise ValueError(f"No experimental value for '{self.resp}'.")
        q1, med, q3 = np.percentile(y, [25.0, 50.0, 75.0])
        iqr = q3 - q1
        wlo = float(np.min(y[y >= q1 - 1.5 * iqr]))
        whi = float(np.max(y[y <= q3 + 1.5 * iqr]))
        mean = float(np.mean(y))
        title = self.resp_title()
        self.base_layout(f"{self.T('Boxplot & experimental points')} — {title}", "", title)
        self.data.append({"type": "box", "x": [1.0], "q1": [q1], "median": [med], "q3": [q3],
                          "lowerfence": [wlo], "upperfence": [whi], "width": 0.45,
                          "fillcolor": "#a9cce3", "line": {"color": "#1f4e79", "width": 1.2},
                          "name": title, "showlegend": False, "hoverinfo": "y"})
        self.data.append({"type": "scatter", "x": [1.0, 1.0], "y": [med, med], "mode": "lines",
                          "line": {"color": "#c0392b", "width": 2}, "showlegend": False, "hoverinfo": "skip"})
        self.data.append({"type": "scatter", "x": [1.0], "y": [mean], "mode": "markers",
                          "marker": {"symbol": "diamond", "color": "#27ae60", "size": 9,
                                     "line": {"color": "#145a32", "width": 1}},
                          "name": self.T("Mean"), "showlegend": False})
        off = np.linspace(-0.14, 0.14, len(y)) if len(y) > 1 else np.array([0.0])
        if self.opt("points", True):
            self.data.append({"type": "scatter", "x": 1.0 + off, "y": y, "mode": "markers+text",
                          "text": [str(int(r)) for r in runs], "textposition": "top right",
                          "textfont": {"size": 10, "color": "#222"},
                          "marker": {"color": "#d62728", "size": 8, "line": {"color": "white", "width": 0.7}},
                          "name": self.T("Experimental points"),
                          "hovertemplate": "run %{text}: %{y:.4g}<extra></extra>"})
        xr = 1.0 + 0.45 / 2 + 0.03
        for lab, v, c in ((self.T("Max / upper whisker"), whi, "#1f4e79"), ("Q3 (75%)", q3, "#1f4e79"),
                          (self.T("Median (Q2)"), med, "#c0392b"), ("Q1 (25%)", q1, "#1f4e79"),
                          (self.T("Min / lower whisker"), wlo, "#1f4e79")):
            self.layout["annotations"].append({
                "x": xr, "y": v, "xref": "x", "yref": "y", "text": f"<b>{lab} : {fnum(v, 4)}</b>",
                "showarrow": False, "xanchor": "left", "font": {"size": 11, "color": c},
                "bgcolor": "white", "bordercolor": c, "borderwidth": 1})
        self.layout["annotations"].append({
            "x": 1.0 - 0.45 / 2 - 0.03, "y": mean, "xref": "x", "yref": "y",
            "text": f"<b>{self.T('Mean')} : {fnum(mean, 4)}</b>", "showarrow": False, "xanchor": "right",
            "font": {"size": 11, "color": "#145a32"}, "bgcolor": "#eafaf1", "bordercolor": "#27ae60",
            "borderwidth": 1})
        self.layout["xaxis"].update({"range": [0.25, 2.05], "tickvals": [1.0], "ticktext": [title],
                                     "showgrid": False})
        self.layout["legend"] = {"x": 0.01, "y": 0.99, "xanchor": "left", "yanchor": "top"}

    # ------------------------------------------------------------------ process surfaces
    def grid_process(self, n=80):
        p = self.p
        i, j = self.axes_idx()[:2]
        if i == j:
            raise ValueError(self.T("Choose two different factors for the axes."))
        fixed_r = self.fixed_real()
        base = p.to_model(fixed_r[None, :])[0]
        b = process_bounds(p)
        u = np.linspace(b[i][0], b[i][1], n)
        v = np.linspace(b[j][0], b[j][1], n)
        U, V = np.meshgrid(u, v)
        Z = np.tile(base, (U.size, 1))
        Z[:, i] = U.ravel()
        Z[:, j] = V.ravel()
        R = p.to_real(Z)
        return i, j, R[:, i].reshape(U.shape), R[:, j].reshape(U.shape), Z, U.shape, fixed_r

    def contour_process(self, what, fit, title):
        p = self.p
        i, j, RX, RY, Z, shape, fixed_r = self.grid_process()
        F = self.field(what, Z, fit).reshape(shape)
        lev = self.levels(F)
        x, y = RX[0, :], RY[:, 0]
        others = self.entered_others({i, j})
        self.base_layout(title + ("\n" + ", ".join(others) if others else ""), p.var_label(i), p.var_label(j))
        zone_resps = self.active_zone_responses()
        xl, yl = p.var_names[i], p.var_names[j]
        custom = None
        if zone_resps:
            preds = [self.fits(r).predict(Z)[0].reshape(shape) for r in zone_resps]
            custom = np.stack(preds, axis=-1)
            hover = (f"{xl} = %{{x:.4g}}<br>{yl} = %{{y:.4g}}<br>"
                     + "<br>".join(f"{r} = %{{customdata[{m}]:.4g}}" for m, r in enumerate(zone_resps))
                     + "<extra></extra>")
        else:
            hover = f"{xl} = %{{x:.4g}}<br>{yl} = %{{y:.4g}}<br>z = %{{z:.4g}}<extra></extra>"
        self.data.append(self.contour_trace(x, y, F, lev, what, title, hover, custom))
        self.limit_overlay(x, y, F)
        acceptable = self.zone_overlay(x, y, Z, shape)
        self.target_overlay(RX, RY, Z, shape, acceptable)
        base = p.to_model(fixed_r[None, :])[0]
        self.circle_hexagon(i, j, base)
        if self.opt("points", True) and p.n_runs:
            R = p.real_matrix()
            self.data.append({"type": "scatter", "x": R[:, i], "y": R[:, j], "mode": "markers",
                              "marker": {"color": "red", "size": 8, "line": {"color": "white", "width": 1}},
                              "name": self.T("experiments"),
                              "text": [str(r + 1) for r in range(p.n_runs)],
                              "hovertemplate": "run %{text}<br>%{x:.4g}, %{y:.4g}<extra></extra>"})
        self.layout["xaxis"]["range"] = [float(x.min()), float(x.max())]
        self.layout["yaxis"]["range"] = [float(y.min()), float(y.max())]
        # square plotting area whatever the units of the two factors
        xs, ys = float(x.max() - x.min()), float(y.max() - y.min())
        if xs > 0 and ys > 0:
            self.layout["yaxis"].update({"scaleanchor": "x", "scaleratio": xs / ys, "constrain": "domain"})
            self.layout["xaxis"]["constrain"] = "domain"
        self.layout["legend"] = {"x": 0.99, "y": 0.01, "xanchor": "right", "yanchor": "bottom",
                                 "bgcolor": "rgba(255,255,255,0.85)"}
        self.layout["square"] = True

    def circle_hexagon(self, i, j, base):
        p = self.p
        if self.opt("circle", True):
            th = np.linspace(0, 2 * np.pi, 200)
            Zc = np.tile(base, (len(th), 1))
            Zc[:, i], Zc[:, j] = np.cos(th), np.sin(th)
            R = p.to_real(Zc)
            self.data.append({"type": "scatter", "x": R[:, i], "y": R[:, j], "mode": "lines",
                              "line": {"color": "white", "dash": "dash", "width": 1.8},
                              "name": self.T("Circle (radius 1)"), "hoverinfo": "skip"})
        if self.opt("hexagon", False):
            s32 = np.sqrt(3.0) / 2.0
            hx = np.array([[1, 0], [0.5, s32], [-0.5, s32], [-1, 0], [-0.5, -s32], [0.5, -s32], [1, 0]], float)
            Zh = np.tile(base, (len(hx), 1))
            Zh[:, i], Zh[:, j] = hx[:, 0], hx[:, 1]
            R = p.to_real(Zh)
            self.data.append({"type": "scatter", "x": R[:, i], "y": R[:, j], "mode": "lines",
                              "line": {"color": "#ffd166", "width": 2.2},
                              "name": self.T("Doehlert hexagon"), "hoverinfo": "skip"})

    def limit_overlay(self, x, y, F):
        lim = self.opt("limit", {}) or {}
        if not self.surface_mode() or not lim.get("enabled"):
            return
        val = num(lim.get("value", ""))
        if not np.isfinite(val):
            raise ValueError(self.T("Give a number for the red limit."))
        fmin, fmax = float(np.nanmin(F)), float(np.nanmax(F))
        cond = lim.get("dir", "gt")
        sign = ">" if cond == "gt" else "<"
        if lim.get("shade", True):
            tr = self.mask_field(x, y, F, val, cond != "gt", "#333333", 0.35)
            if tr:
                self.data.append(tr)
        if fmin <= val <= fmax:
            self.data.append(self.line_contour(x, y, F, val, "red", 2.4,
                                               f"{self.T('Limit')} {sign} {fnum(val, 4)}"))
        else:
            self.note(f"<b>{self.T('Limit')} {sign} {fnum(val, 4)} {self.T('outside range')} "
                      f"[{fnum(fmin, 3)} ; {fnum(fmax, 3)}]</b>", 0.01, 0.99, "left", "top",
                      color="red", border="red")

    def active_zone_responses(self):
        zone = self.opt("zone", {}) or {}
        if not self.surface_mode() or not zone.get("enabled"):
            return []
        names = []
        for row in zone.get("rows", []):
            r = (row.get("response") or "").strip()
            if row.get("active") and r and r not in names:
                names.append(r)
        return names

    def zone_overlay(self, x, y, Z, shape):
        zone = self.opt("zone", {}) or {}
        if not self.surface_mode() or not zone.get("enabled"):
            return None
        crit = []
        for n, row in enumerate(zone.get("rows", [])):
            r = (row.get("response") or "").strip()
            if not row.get("active") or not r:
                continue
            val = num(row.get("limit", ""))
            if not np.isfinite(val):
                raise ValueError(f"'{r}' (#{n + 1}): limit?")
            cond = row.get("cond", "gt")
            pred = self.fits(r).predict(Z)[0].reshape(shape)
            span = max(float(np.nanmax(pred) - np.nanmin(pred)), 1e-12)
            # normalised margin: > 0 where the criterion is met (continuous -> smooth boundary)
            crit.append((r, cond, val, ((pred - val) if cond == "gt" else (val - pred)) / span))
        if not crit:
            raise ValueError(self.T("Tick at least one response in the Zone tab."))
        margin = np.full(shape, np.inf)
        desc = []
        for r, cond, val, m in crit:
            margin = np.minimum(margin, m)
            desc.append(f"{r} {'>' if cond == 'gt' else '<'} {fnum(val, 3)}")
        ok = margin > 0
        for tr in (self.mask_field(x, y, margin, 0.0, False, "#555555", 0.35),
                   self.mask_field(x, y, margin, 0.0, True, "#2ecc71", 0.28)):
            if tr:
                self.data.append(tr)
        if np.any(ok) and np.any(~ok):
            self.data.append(self.line_contour(x, y, margin, 0.0, "#1e8449", 2.2, label=False))
        n = len(crit)
        txt = (f"<b>{self.T('Acceptable zone')} ({n} {self.T('criteria' if n > 1 else 'criterion')}) :</b>\n"
               + self.T(" and ").join(desc)
               + ("\n" + self.T("(no point satisfies all criteria)") if not np.any(ok) else ""))
        self.note(txt, 0.01, 0.99, "left", "top", color="#145a32", bg="#eafaf1", border="#27ae60", size=10)
        return ok

    def target_overlay(self, RX, RY, Z, shape, acceptable):
        tg = self.opt("target", {}) or {}
        if not self.surface_mode() or not tg.get("placed"):
            return
        targets = []
        for row in tg.get("rows", []):
            r = (row.get("response") or "").strip()
            raw = str(row.get("value") or "").strip()
            if not row.get("active") or not r or not raw:
                continue
            tv = num(raw)
            if not np.isfinite(tv):
                raise ValueError(f"'{r}': ?")
            pred = self.fits(r).predict(Z)[0].reshape(shape)
            span = max(float(np.nanmax(pred) - np.nanmin(pred)), 1e-9)
            targets.append((tv, pred, span))
        if not targets:
            raise ValueError(self.T("Give and tick at least one target Y value in the lower table."))
        loss = np.zeros(shape)
        for tv, pred, span in targets:
            loss += ((pred - tv) / span) ** 2
        search = acceptable if (acceptable is not None and np.any(acceptable)) else np.ones(shape, bool)
        iy, ix = np.unravel_index(int(np.argmin(np.where(search & np.isfinite(loss), loss, np.inf))), shape)
        self.data.append({"type": "scatter", "x": [float(RX[iy, ix])], "y": [float(RY[iy, ix])],
                          "mode": "markers", "name": self.T("Target point Y"),
                          "marker": {"symbol": "star", "size": 18, "color": "#ffd166",
                                     "line": {"color": "#111", "width": 1.2}}})

    def plot_contour(self, fit):
        self.contour_process("response", fit, self.resp_title())

    def plot_surface(self, fit):
        p = self.p
        i, j, RX, RY, Z, shape, _ = self.grid_process(40)
        F = self.field("response", Z, fit).reshape(shape)
        cs, rev = self.colorscale("response")
        self.base_layout(self.resp_title(), legend=False)
        self.data.append({"type": "surface", "x": RX[0, :], "y": RY[:, 0], "z": F, "colorscale": cs,
                          "reversescale": rev, "opacity": 0.92,
                          "contours": {"z": {"show": True, "usecolormap": True, "project": {"z": True}}},
                          "colorbar": {"title": {"text": self.resp_title()}, "thickness": 16}})
        if self.opt("points", True) and fit is not None:
            R = p.real_matrix()[fit.rows]
            self.data.append({"type": "scatter3d", "x": R[:, i], "y": R[:, j], "z": fit.y, "mode": "markers",
                              "marker": {"color": "red", "size": 4}, "name": self.T("experiments")})
        self.layout["scene"] = {"xaxis": {"title": {"text": p.var_label(i)}},
                                "yaxis": {"title": {"text": p.var_label(j)}},
                                "zaxis": {"title": {"text": self.resp_title()}}, "aspectmode": "cube"}
        self.layout["margin"] = {"l": 10, "r": 10, "t": 50, "b": 10}

    def plot_variance(self, fit):
        t = self.T("Variance function d(x) = var(y)/σ²")
        if self.p.is_mixture:
            self.ternary("variance", None, t)
        else:
            self.contour_process("variance", None, t)

    def plot_desir(self, fit):
        t = self.T("Overall desirability D")
        if self.p.is_mixture:
            self.ternary("desir", None, t)
        else:
            self.contour_process("desir", None, t)

    # ------------------------------------------------------------------ effects
    def effects(self, fit):
        idx = [m for m, t in enumerate(fit.terms) if term_degree(t) > 0]
        if not idx:
            raise ValueError("The model has no effect besides the constant.")
        return idx, [coef_label(fit.terms[m]) for m in idx]

    def plot_coef(self, fit):
        if self.p.is_mixture:
            idx, labs = list(range(len(fit.terms))), [coef_label(t) for t in fit.terms]
        else:
            idx, labs = self.effects(fit)
        c = fit.coef[idx]
        err = stats.t.ppf(0.975, fit.df_error) * fit.se[idx] if fit.df_error > 0 else None
        sub = (" " + self.T("(95 % confidence intervals)") if err is not None else
               " " + self.T("(dashed: Lenth margin of error)") if fit.lenth else "")
        self.base_layout(f"{self.T('Coefficients')} - {self.resp_title()}{sub}", "",
                         self.T("Coefficient value"), legend=False)
        bar = {"type": "bar", "x": labs, "y": c,
               "marker": {"color": ["#1f77b4" if v >= 0 else "#d62728" for v in c],
                          "line": {"color": "black", "width": 0.5}},
               "hovertemplate": "%{x}: %{y:.4g}<extra></extra>"}
        if err is not None:
            bar["error_y"] = {"type": "data", "array": err, "visible": True, "color": "#333", "thickness": 1.2}
        self.data.append(bar)
        if fit.lenth:
            for s in (1, -1):
                self.hline(s * fit.lenth["ME"], "gray", "dash", 1)
        self.hline(0, "black", "solid", 1)
        self.layout["xaxis"]["type"] = "category"

    def plot_pareto(self, fit):
        idx, labs = self.effects(fit)
        if fit.df_error > 0:
            vals = np.abs(fit.tval[idx])
            crit = stats.t.ppf(0.975, fit.df_error)
            xlabel = self.T("|t| (standardized effect)")
        else:
            vals = np.abs(fit.coef[idx])
            crit = fit.lenth["ME"] if fit.lenth else None
            xlabel = "|coefficient|"
        order = np.argsort(vals)
        ylabs = [labs[o] for o in order]
        self.base_layout(f"{self.T('Pareto chart')} - {self.resp_title()}", xlabel, "")
        self.data.append({"type": "bar", "orientation": "h", "x": vals[order], "y": ylabs,
                          "marker": {"color": "#4c72b0", "line": {"color": "black", "width": 0.5}},
                          "showlegend": False, "hovertemplate": "%{y}: %{x:.4g}<extra></extra>"})
        if crit is not None:
            self.data.append({"type": "scatter", "x": [crit, crit], "y": [ylabs[0], ylabs[-1]], "mode": "lines",
                              "line": {"color": "red", "dash": "dash"},
                              "name": f"{self.T('5 % threshold')} = {crit:.3g}"})
            self.layout["shapes"].append({"type": "line", "xref": "x", "yref": "paper", "x0": crit, "x1": crit,
                                          "y0": 0, "y1": 1, "line": {"color": "red", "dash": "dash"}})
            self.layout["legend"] = {"x": 0.99, "y": 0.01, "xanchor": "right", "yanchor": "bottom"}
        self.layout["yaxis"]["type"] = "category"

    def plot_halfnormal(self, fit):
        idx, labs = self.effects(fit)
        e = np.abs(fit.coef[idx])
        order = np.argsort(e)
        q = half_normal_scores(len(e))
        self.base_layout(f"{self.T('Half-normal (Daniel) plot')} - {self.resp_title()}", "|coefficient|",
                         self.T("Half-normal score"), legend=False)
        self.data.append({"type": "scatter", "x": e[order], "y": q, "mode": "markers+text",
                          "text": [labs[o] for o in order], "textposition": "top right",
                          "marker": {"color": "#1f4e79", "size": 8}})
        m = max(1, len(e) // 2)
        with np.errstate(divide="ignore", invalid="ignore"):
            slope = np.nanmedian(q[:m] / np.where(e[order][:m] > 0, e[order][:m], np.nan))
        if np.isfinite(slope) and slope > 0:
            self.data.append({"type": "scatter", "x": [0, float(e.max())], "y": [0, float(slope * e.max())],
                              "mode": "lines", "line": {"color": "gray", "dash": "dash", "width": 1},
                              "hoverinfo": "skip"})

    def plot_main(self, fit):
        p = self.p
        base = p.to_model(self.fixed_real()[None, :])[0]
        b = process_bounds(p)
        n = p.k
        cols = min(n, 4)
        rows = int(np.ceil(n / cols))
        self.base_layout(self.T("Response traces (other factors at the fixed values), 95 % CI"), legend=False)
        del self.layout["xaxis"], self.layout["yaxis"]
        gx, gy = 0.06, 0.16
        w = (1 - gx * (cols - 1)) / cols
        h = (1 - gy * (rows - 1)) / rows
        for j in range(n):
            r, c = divmod(j, cols)
            s = "" if j == 0 else str(j + 1)
            x0 = c * (w + gx)
            y1 = 1 - r * (h + gy)
            self.layout["xaxis" + s] = {"domain": [x0, x0 + w], "anchor": "y" + s, "gridcolor": GRID,
                                        "title": {"text": p.var_label(j), "font": {"size": 11}}}
            ya = {"domain": [y1 - h, y1], "anchor": "x" + s, "gridcolor": GRID}
            if j:
                ya["matches"] = "y"
            if c == 0:
                ya["title"] = {"text": self.resp_title()}
            self.layout["yaxis" + s] = ya
            u = np.linspace(b[j][0], b[j][1], 50)
            Z = np.tile(base, (50, 1))
            Z[:, j] = u
            yh, ci, _ = fit.predict(Z)
            x = p.to_real(Z)[:, j]
            if np.all(np.isfinite(ci)):
                self.data.append({"type": "scatter", "x": np.r_[x, x[::-1]], "y": np.r_[yh - ci, (yh + ci)[::-1]],
                                  "fill": "toself", "fillcolor": "rgba(31,78,121,0.2)", "line": {"width": 0},
                                  "xaxis": "x" + s, "yaxis": "y" + s, "hoverinfo": "skip"})
            self.data.append({"type": "scatter", "x": x, "y": yh, "mode": "lines",
                              "line": {"color": "#1f4e79", "width": 2}, "xaxis": "x" + s, "yaxis": "y" + s,
                              "hovertemplate": "%{x:.4g}: %{y:.4g}<extra></extra>"})

    def plot_interaction(self, fit):
        p = self.p
        i, j = self.axes_idx()[:2]
        if i == j:
            raise ValueError(self.T("Choose two different factors."))
        base = p.to_model(self.fixed_real()[None, :])[0]
        b = process_bounds(p)
        self.base_layout(f"{self.T('Interaction')} {p.var_names[i]} x {p.var_names[j]}",
                         p.var_label(i), self.resp_title())
        u = np.linspace(b[i][0], b[i][1], 50)
        for n_lev, (lev, col) in enumerate(((b[j][0], "#1f77b4"), (b[j][1], "#d62728"))):
            Z = np.tile(base, (50, 1))
            Z[:, i] = u
            Z[:, j] = lev
            yh = fit.predict(Z)[0]
            R = p.to_real(Z)
            xr = R[:, i]
            name = f"{p.var_names[j]} = {fnum(R[0, j], 4)}"
            self.data.append({"type": "scatter", "x": xr, "y": yh, "mode": "lines", "name": name,
                              "line": {"color": col, "width": 2}, "legendgroup": name,
                              "hovertemplate": "%{x:.4g}: %{y:.4g}<extra></extra>"})
            self.data.append({"type": "scatter", "x": [xr[0], xr[-1]], "y": [yh[0], yh[-1]], "mode": "markers",
                              "marker": {"color": col, "size": 8}, "legendgroup": name, "showlegend": False,
                              "hoverinfo": "skip"})
            for e in (0, -1):
                if np.isfinite(yh[e]):
                    self.layout["annotations"].append({
                        "x": xr[e], "y": yh[e], "xref": "x", "yref": "y",
                        "text": f"<b>{fnum(xr[e], 4)} ({fnum(yh[e], 4)})</b>", "showarrow": False,
                        "yshift": 14 if n_lev == 0 else -14, "font": {"size": 11, "color": col},
                        "bgcolor": "white", "bordercolor": col, "borderwidth": 1})

    # ------------------------------------------------------------------ residuals
    def plot_obs_pred(self, fit):
        self.base_layout(f"{self.resp_title()} - R² = {fit.r2:.4f}", self.T("Predicted"), self.T("Observed"),
                         legend=False)
        self.data.append({"type": "scatter", "x": fit.yhat, "y": fit.y, "mode": "markers+text",
                          "text": [str(r + 1) for r in fit.rows], "textposition": "top right",
                          "textfont": {"size": 10}, "marker": {"color": "#1f4e79", "size": 8}})
        lo = float(min(fit.y.min(), fit.yhat.min()))
        hi = float(max(fit.y.max(), fit.yhat.max()))
        self.data.append({"type": "scatter", "x": [lo, hi], "y": [lo, hi], "mode": "lines",
                          "line": {"color": "black", "dash": "dash", "width": 1}, "hoverinfo": "skip"})

    def resid(self, fit):
        if np.all(np.isfinite(fit.stud_resid)):
            return fit.stud_resid, self.T("Studentized residual"), True
        return fit.resid, self.T("Residual"), False

    def plot_resid_pred(self, fit):
        r, lab, stud = self.resid(fit)
        self.base_layout(f"{self.T('Residuals')} - {self.resp_title()}", self.T("Predicted"), lab, legend=False)
        self.data.append({"type": "scatter", "x": fit.yhat, "y": r, "mode": "markers+text",
                          "text": [str(i + 1) for i in fit.rows], "textposition": "top right",
                          "textfont": {"size": 10}, "marker": {"color": "#1f4e79", "size": 8}})
        self.hline(0)
        if stud:
            for s in (-2, 2):
                self.hline(s, "red", "dot", 1)

    def plot_resid_order(self, fit):
        r, lab, _ = self.resid(fit)
        order = np.array([self.p.run_order[i] for i in fit.rows])
        s = np.argsort(order)
        self.base_layout(f"{self.T('Residuals vs run order')} - {self.resp_title()}", self.T("Run order"), lab,
                         legend=False)
        self.data.append({"type": "scatter", "x": order[s], "y": r[s], "mode": "lines+markers",
                          "line": {"color": "#1f4e79"}, "marker": {"size": 7}})
        self.hline(0)

    def plot_resid_normal(self, fit):
        r, lab, _ = self.resid(fit)
        o = np.argsort(r)
        q = normal_scores(len(r))
        self.base_layout(f"{self.T('Normal probability plot')} - {self.resp_title()}", lab,
                         self.T("Normal score"), legend=False)
        self.data.append({"type": "scatter", "x": r[o], "y": q, "mode": "markers",
                          "marker": {"color": "#1f4e79", "size": 8},
                          "text": [str(fit.rows[i] + 1) for i in o],
                          "hovertemplate": "run %{text}: %{x:.4g}<extra></extra>"})
        if np.std(r) > 0:
            xs = np.array([r.min(), r.max()])
            self.data.append({"type": "scatter", "x": xs, "y": (xs - r.mean()) / np.std(r, ddof=1),
                              "mode": "lines", "line": {"color": "black", "dash": "dash", "width": 1},
                              "hoverinfo": "skip"})

    # ------------------------------------------------------------------ mixtures
    def ternary_setup(self):
        p = self.p
        a, b, c = self.axes_idx()
        if len({a, b, c}) < 3:
            raise ValueError(self.T("Choose three different components."))
        z_fixed = p.to_model(self.fixed_real()[None, :])[0]
        others = [m for m in range(p.k) if m not in (a, b, c)]
        s = 1.0 - sum(z_fixed[m] for m in others)
        if s <= 0:
            raise ValueError("The fixed components leave nothing for the three plotted components.")
        return a, b, c, z_fixed, s

    def ternary_axes(self, a, b, c, s, z_fixed, title):
        p = self.p
        self.base_layout(title, legend=False)
        self.layout["xaxis"] = {"visible": False, "range": [-0.14, 1.14]}
        self.layout["yaxis"] = {"visible": False, "range": [-0.14, SQ3 + 0.12], "scaleanchor": "x"}
        for t in np.arange(0.1, 1.0, 0.1):
            for p1, p2 in (((t, 0, 1 - t), (t, 1 - t, 0)), ((0, t, 1 - t), (1 - t, t, 0)),
                           ((0, 1 - t, t), (1 - t, 0, t))):
                self.layout["shapes"].append({
                    "type": "line", "xref": "x", "yref": "y", "layer": "below",
                    "x0": p1[1] + p1[2] / 2, "y0": p1[2] * SQ3, "x1": p2[1] + p2[2] / 2, "y1": p2[2] * SQ3,
                    "line": {"color": "#cccccc", "width": 0.6}})
        for (x, y), m, xa, ya in (((0, 0), a, "right", "top"), ((1, 0), b, "left", "top"),
                                  ((0.5, SQ3), c, "center", "bottom")):
            z = z_fixed.copy()
            for o in (a, b, c):
                z[o] = 0
            z[m] = s
            real = p.to_real(z[None, :])[0][m]
            self.layout["annotations"].append({
                "x": x, "y": y, "xref": "x", "yref": "y", "showarrow": False, "xanchor": xa, "yanchor": ya,
                "text": f"<b>{p.var_names[m]}</b><br>({fnum(real, 4)})", "font": {"size": 12}})

    def ternary_outline(self):
        self.data.append({"type": "scatter", "x": [0, 1, 0.5, 0], "y": [0, 0, SQ3, 0], "mode": "lines",
                          "line": {"color": "black", "width": 1.2}, "hoverinfo": "skip", "showlegend": False})

    def ternary(self, what, fit, title):
        p = self.p
        a, b, c, z_fixed, s = self.ternary_setup()
        nx = 161
        xs = np.linspace(0, 1, nx)
        ys = np.linspace(0, SQ3, int(round((nx - 1) * SQ3)) + 1)
        X, Y = np.meshgrid(xs, ys)
        cc = Y / SQ3
        bb = X - cc / 2
        aa = 1 - bb - cc
        inside = (aa >= -1e-9) & (bb >= -1e-9) & (cc >= -1e-9)
        Z = np.tile(z_fixed, (int(inside.sum()), 1))
        Z[:, a], Z[:, b], Z[:, c] = s * aa[inside], s * bb[inside], s * cc[inside]
        R = p.to_real(Z)
        feas = np.all(R <= p.mixture_upper + 1e-9, axis=1) & np.all(R >= p.mixture_lower - 1e-9, axis=1)
        if not np.any(feas):
            raise ValueError("No feasible point for these fixed values.")
        vals = np.full(X.shape, np.nan)
        vin = np.full(int(inside.sum()), np.nan)
        vin[feas] = self.field(what, Z[feas], fit)
        vals[inside] = vin
        custom = np.full(X.shape + (3,), np.nan)
        custom[inside] = R[:, [a, b, c]]
        sub = self.entered_others({a, b, c})
        self.ternary_axes(a, b, c, s, z_fixed, title + ("\n" + ", ".join(sub) if sub else ""))
        infeas = np.zeros(X.shape, bool)
        infeas[inside] = ~feas
        if np.any(infeas):
            self.data.append(self.mask_heat(xs, ys, infeas, "#9a9a9a", 0.55))
        lev = self.levels(vin[feas])
        names = [p.var_names[m] for m in (a, b, c)]
        hover = ("<br>".join(f"{nm} = %{{customdata[{m}]:.4g}}" for m, nm in enumerate(names))
                 + "<br>z = %{z:.4g}<extra></extra>")
        tr = self.contour_trace(xs, ys, vals, lev, what, title, hover, custom)
        tr["colorbar"]["len"] = 0.8
        self.data.append(tr)
        self.ternary_outline()
        if self.opt("points", True):
            self.ternary_points(a, b, c)

    def ternary_points(self, a, b, c):
        p = self.p
        if not p.n_runs:
            return
        Z = p.X[:, [a, b, c]]
        tot = Z.sum(axis=1)
        ok = tot > 1e-9
        W = Z[ok] / tot[ok, None]
        self.data.append({"type": "scatter", "x": W[:, 1] + W[:, 2] / 2, "y": W[:, 2] * SQ3,
                          "mode": "markers+text", "text": [str(i + 1) for i in np.where(ok)[0]],
                          "textposition": "top right", "textfont": {"size": 10},
                          "marker": {"color": "red", "size": 8, "line": {"color": "white", "width": 1}},
                          "hovertemplate": "run %{text}<extra></extra>", "showlegend": False})

    def plot_ternary(self, fit):
        self.ternary("response", fit, self.resp_title())

    def plot_design(self, fit):
        a, b, c, z_fixed, s = self.ternary_setup()
        self.ternary_axes(a, b, c, s, z_fixed, self.T("Design points (projection on the pseudo-component simplex)"))
        self.ternary_outline()
        self.ternary_points(a, b, c)

    def plot_trace(self, fit):
        p = self.p
        q = p.k
        ref = np.full(q, 1.0 / q)
        self.base_layout(self.T("Response trace plot (Cox direction)"),
                         self.T("Deviation from the reference blend (centroid), real proportion"),
                         self.resp_title())
        colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f"]
        for i in range(q):
            deltas = np.linspace(-ref[i], 1 - ref[i], 101)
            Z = np.tile(ref, (len(deltas), 1))
            for jj in range(q):
                Z[:, jj] = ref[i] + deltas if jj == i else ref[jj] - deltas * ref[jj] / (1 - ref[i])
            R = p.to_real(Z)
            feas = np.all(R <= p.mixture_upper + 1e-9, axis=1) & np.all(Z >= -1e-9, axis=1)
            yh = fit.predict(Z)[0]
            yh[~feas] = np.nan
            self.data.append({"type": "scatter", "x": R[:, i] - p.to_real(ref[None, :])[0, i], "y": yh,
                              "mode": "lines", "name": p.var_names[i],
                              "line": {"color": colors[i % len(colors)], "width": 2}})
        self.layout["shapes"].append({"type": "line", "xref": "x", "yref": "paper", "x0": 0, "x1": 0,
                                      "y0": 0, "y1": 1, "line": {"color": "black", "width": 0.8}})


def num(s):
    try:
        t = str(s).strip().replace(",", ".")
        return float(t) if t else np.nan
    except ValueError:
        return np.nan


def fnum(v, digits=6):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return ""
    return f"{v:.{digits}g}"


def plot(project, opts, fits, study_kind, lang="en"):
    return Plotter(project, opts, fits, study_kind, lang).run()
