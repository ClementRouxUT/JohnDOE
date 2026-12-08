"""HTML reports for designs and fitted models."""
from __future__ import annotations

import html

import numpy as np

from .analysis import alias_matrix, default_alias_terms, design_quality
from .models import coef_label, term_label

CSS = """
<style>
body { font-family: Segoe UI, Arial, sans-serif; font-size: 10pt; color: #1d2733; }
h2 { color: #1f4e79; border-bottom: 2px solid #1f4e79; margin-top: 14px; }
h3 { color: #1f4e79; margin-bottom: 4px; margin-top: 14px; }
table { border-collapse: collapse; margin: 4px 0 10px 0; }
th { background: #dde7f2; padding: 3px 8px; border: 1px solid #a9b9cc; text-align: center; }
td { padding: 2px 8px; border: 1px solid #c9d3df; text-align: right; }
td.l { text-align: left; }
.sig3 { color: #a50000; font-weight: bold; }
.sig2 { color: #c04000; font-weight: bold; }
.sig1 { color: #b07000; }
.note { color: #555; font-style: italic; }
.warn { color: #a50000; }
</style>
"""


def fmt(v, digits=4):
    if v is None:
        return ""
    try:
        if not np.isfinite(v):
            return "&mdash;"
    except TypeError:
        return html.escape(str(v))
    if v == 0:
        return "0"
    a = abs(v)
    if a >= 1e5 or a < 1e-3:
        return f"{v:.{digits}e}"
    return f"{v:.{digits}g}" if a >= 1 else f"{v:.{digits}f}"


def fmt_p(p):
    if p is None or not np.isfinite(p):
        return "&mdash;"
    if p < 0.0001:
        return "&lt; 0.01 %"
    return f"{100 * p:.3g} %"


def stars(p):
    if p is None or not np.isfinite(p):
        return ""
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return ""


def table(headers, rows, left_cols=(0,)):
    out = ["<table><tr>" + "".join(f"<th>{h}</th>" for h in headers) + "</tr>"]
    for r in rows:
        cells = []
        for j, c in enumerate(r):
            cls = ' class="l"' if j in left_cols else ""
            cells.append(f"<td{cls}>{c}</td>")
        out.append("<tr>" + "".join(cells) + "</tr>")
    out.append("</table>")
    return "".join(out)


def design_report(project, terms=None, title=None):
    k = project.k
    names = project.var_names
    out = [CSS, f"<h2>{html.escape(title or project.design_name or 'Design')}</h2>"]
    if project.design_notes:
        out.append("<pre>" + html.escape("\n".join(project.design_notes)) + "</pre>")
    if not project.n_runs:
        out.append("<p class='note'>No design generated yet.</p>")
        return "".join(out)
    out.append(f"<p>Number of experiments N = {project.n_runs}, number of "
               f"{'components' if project.is_mixture else 'factors'} k = {k}.</p>")
    if terms is None:
        return "".join(out)
    q = design_quality(project.X, terms)
    out.append(f"<h3>A-priori quality of the design for the model ({len(terms)} coefficients)</h3>")
    if not q["estimable"]:
        out.append(f"<p class='warn'>{html.escape(q['message'])}</p>")
        return "".join(out)
    rows = [("Determinant of X'X", fmt(q["det"])),
            ("Normalized determinant |X'X|<sup>1/p</sup>/N", fmt(q["det_norm"])),
            ("Trace of (X'X)<sup>-1</sup>", fmt(q["trace"])),
            ("Maximum leverage (variance function)", fmt(q["max_leverage"])),
            ("G-efficiency", f"{q['g_eff']:.1f} %"),
            ("Condition number of X'X", fmt(q["cond"])),
            ("Degrees of freedom for residuals", str(q["df_resid"]))]
    out.append(table(["Criterion", "Value"], rows))
    out.append("<h3>Variance (c<sub>jj</sub>) and inflation factors of the coefficients</h3>")
    rows = [(coef_label(t), html.escape(term_label(t, names)), fmt(c), fmt(v))
            for t, c, v in zip(terms, q["cjj"], q["vif"])]
    out.append(table(["Coef.", "Term", "c<sub>jj</sub> (var/&sigma;&sup2;)", "Inflation factor"], rows, (0, 1)))
    extra = default_alias_terms(k, terms, project.is_mixture)
    al = alias_matrix(project.X, terms, extra) if extra else []
    if al:
        out.append("<h3>Alias structure (interactions not in the model, up to order 3)</h3><pre>"
                   + html.escape("\n".join(al)) + "</pre>")
    return "".join(out)


def fit_report(project, fit, alpha=0.05):
    names = project.var_names
    r = fit.response
    unit = next((x.unit for x in project.responses if x.name == r), "")
    out = [CSS, f"<h2>Response {html.escape(r)}{(' (' + html.escape(unit) + ')') if unit else ''}</h2>"]
    out.append(f"<p>Model with {fit.p} coefficients fitted on {fit.n} experiments "
               f"({fit.df_resid} residual degree(s) of freedom).</p>")

    # coefficients
    out.append("<h3>Estimates and statistics of the coefficients</h3>")
    if fit.sigma_source == "known":
        out.append(f"<p class='note'>Tests use the known experimental standard deviation "
                   f"s = {fmt(fit.s)} ({fit.df_error} df).</p>")
    rows = []
    for j, t in enumerate(fit.terms):
        p = fit.pval[j]
        st = stars(p)
        cls = {"***": "sig3", "**": "sig2", "*": "sig1"}.get(st, "")
        rows.append((coef_label(t), html.escape(term_label(t, names)),
                     f"<span class='{cls}'>{fmt(fit.coef[j])}</span>",
                     fmt(fit.se[j]), fmt(fit.tval[j]), fmt_p(p),
                     f"<span class='{cls}'>{st}</span>", fmt(fit.vif[j], 3)))
    out.append(table(["Coef.", "Term", "Estimate", "Std. dev.", "t exp.", "Signif.", "", "Infl. factor"],
                     rows, (0, 1)))
    out.append("<p class='note'>Significance: *** &lt; 0.1 %, ** &lt; 1 %, * &lt; 5 %.</p>")
    if fit.lenth:
        L = fit.lenth
        out.append("<h3>Saturated model: Lenth's method</h3>")
        out.append(table(["PSE", "Margin of error (ME)", "Simultaneous ME (SME)", "df"],
                         [(fmt(L["PSE"]), fmt(L["ME"]), fmt(L["SME"]), fmt(L["df"], 3))], ()))
        active = [coef_label(t) for t, c in zip(fit.terms, fit.coef)
                  if sum(t) > 0 and abs(c) > L["ME"]]
        out.append("<p>Coefficients exceeding ME: " + (", ".join(active) or "none") + "</p>")

    # ANOVA
    out.append("<h3>Analysis of variance</h3>")
    rows = [(src, fmt(ss), str(df), fmt(ms), fmt(F), fmt_p(p) + " " + stars(p))
            for src, ss, df, ms, F, p in fit.anova + fit.lack_of_fit]
    out.append(table(["Source", "Sum of squares", "df", "Mean square", "F ratio", "Signif."], rows))

    rows = [("Standard deviation of residuals (s)", fmt(fit.rmse)),
            ("R²", fmt(fit.r2)), ("R² adjusted", fmt(fit.r2adj)),
            ("R² predicted (PRESS)", fmt(fit.r2pred)), ("PRESS", fmt(fit.press)),
            ("Mean of the response", fmt(float(np.mean(fit.y))))]
    if np.isfinite(fit.rmse) and np.mean(fit.y) != 0:
        rows.append(("Coefficient of variation", f"{100 * fit.rmse / abs(np.mean(fit.y)):.3g} %"))
    out.append(table(["Statistic", "Value"], rows))

    if not fit.has_const:
        out.append("<p class='note'>The model does not contain the constant: R² is uncorrected.</p>")

    # residuals
    out.append("<h3>Residuals</h3>")
    rows = []
    for i, run in enumerate(fit.rows):
        flag = ""
        if np.isfinite(fit.stud_resid[i]) and abs(fit.stud_resid[i]) > 2.5:
            flag = " <span class='warn'>&#9888;</span>"
        rows.append((str(run + 1), fmt(fit.y[i]), fmt(fit.yhat[i]), fmt(fit.resid[i]),
                     fmt(fit.stud_resid[i], 3) + flag, fmt(fit.leverage[i], 3), fmt(fit.cook[i], 3)))
    out.append(table(["Run", "Y exp.", "Y calc.", "Residual", "Studentized", "Leverage", "Cook D"], rows))

    # aliases
    extra = default_alias_terms(project.k, fit.terms, project.is_mixture)
    if extra:
        al = alias_matrix(project.X[fit.rows], fit.terms, extra)
        if al:
            out.append("<h3>Biases of the coefficients (terms not in the model)</h3><pre>"
                       + html.escape("\n".join(al)) + "</pre>")

    # equation
    out.append("<h3>Model equation (coded variables)</h3><p>")
    parts = [f"{fit.coef[0]:+.4g}" if sum(fit.terms[0]) == 0 else ""]
    var = "Z" if project.is_mixture else "X"
    for c, t in zip(fit.coef, fit.terms):
        if sum(t) == 0:
            continue
        lab = term_label(t, [f"{var}{j + 1}" for j in range(project.k)])
        parts.append(f" {'+' if c >= 0 else '-'} {abs(c):.4g} {lab}")
    out.append(html.escape(f"{r} = " + "".join(parts).strip()) + "</p>")
    if project.is_mixture:
        out.append("<p class='note'>Z = L-pseudo-components: Z<sub>i</sub> = (x<sub>i</sub> - L<sub>i</sub>) / (1 - &Sigma;L).</p>")
    else:
        out.append("<p class='note'>X<sub>i</sub> = (U<sub>i</sub> - center<sub>i</sub>) / step<sub>i</sub>; "
                   + "; ".join(f"{html.escape(f.name)}: center {fmt(f.center)}, step {fmt(f.step)}"
                               for f in project.factors) + "</p>")
    return "".join(out)
