/* JohnDOE web — user interface. All calculations run in worker.js (Python/Pyodide).
   The study (.jdoe dictionary) lives here and is sent with every call. */
"use strict";
const VERSION = "1.0.1";
const STORE_KEY = "johndoe-web-state-v1";
const LANG_KEY = "johndoe-lang";
const MODES = ["mcf", "doehlert", "mixture"];
const GOALS = ["none", "maximize", "minimize", "target", "range"];
const PLOTS = {
  mcf: ["boxplot", "coef", "pareto", "halfnormal", "main", "interaction", "obs_pred", "resid_pred",
    "resid_order", "resid_normal"],
  doehlert: ["boxplot", "contour", "surface", "coef", "pareto", "halfnormal", "main", "interaction",
    "obs_pred", "resid_pred", "resid_order", "resid_normal", "variance", "desir"],
  mixture: ["boxplot", "ternary", "trace", "coef", "obs_pred", "resid_pred", "resid_order", "resid_normal",
    "variance", "desir", "design"],
};

// =================================================================== i18n
const I18N = {
  fr: {
    subtitle: "Plans d'expériences", files: "Fichiers", m_new: "Nouvelle étude",
    m_open: "Ouvrir une étude (.jdoe)…", m_save: "Enregistrer l'étude (.jdoe)",
    m_import: "Importer la feuille de saisie (CSV)…", m_export: "Exporter la feuille de saisie (CSV)",
    m_report: "Exporter le rapport (HTML)", m_png: "Exporter le graphique (PNG)", examples: "Exemples",
    ex_screening: "Criblage 2^(5-1) (MCF)", ex_ccd: "Rendement de réaction, composite centré",
    ex_doehlert: "Doehlert à 2 facteurs", ex_mixture: "Mélange à 3 constituants",
    reset: "Tout réinitialiser", stop: "Stop",
    tab_study: "1. Étude", tab_design: "2. Plan", tab_sheet: "3. Feuille de saisie", tab_analysis: "4. Analyse",
    tab_graphs: "5. Graphiques", tab_optim: "6. Optimisation", tab_help: "Aide",
    title: "Titre de l'étude :", study_type: "Type d'étude", k_mcf: "MCF (matrice factorielle)",
    k_mixture: "Mélange (optionnel)", responses: "Réponses", n_resp: "Nombre de réponses :", apply: "Appliquer",
    design: "Plan :", randomize: "ordre des essais aléatoire", generate: "Générer le plan",
    coded_matrix: "Matrice d'expériences (codée)", real_plan: "Plan d'expérimentation (unités réelles)",
    prior_model: "Modèle a priori :", show_coded: "valeurs codées", by_order: "trier par ordre des essais",
    add_run: "＋ Essai", del_runs: "Supprimer les essais cochés", rerandom: "Nouvel ordre aléatoire",
    import_csv: "Importer CSV…", export_csv: "Exporter CSV",
    response: "Réponse :", model: "Modèle :", terms_hint: "Termes du modèle (cocher / décocher) :",
    exp_error: "Erreur expérimentale", use_known: "utiliser un écart-type connu", std_dev: "Écart-type :",
    dof: "Degrés de liberté :", fit: "Ajuster le modèle", fit_all: "Ajuster toutes les réponses",
    eliminate: "Élimination descendante", export_report: "Exporter le rapport (HTML)",
    graph: "Graphique :", third: "3e :", lv_auto: "niveaux auto", step: "Pas", show_points: "points",
    circle: "cercle", hexagon: "hexagone", fixed_values: "Valeurs fixées (autres variables)",
    fixed_hint: "Vide = centre du domaine (borne inf. pour un mélange).",
    st_colors: "Couleurs", st_limit: "Limite", st_zone: "Zone", gradient: "Dégradé :",
    labels: "valeurs sur les courbes", limit_hint: "Limite rouge pour la réponse affichée (courbes isoréponses).",
    limit_on: "afficher la limite", shade: "griser la zone non conforme",
    zone_on: "zone acceptable (toutes les conditions)", target_pt: "Point cible", place: "Placer", clear: "Effacer",
    desir_title: "Fonctions de désirabilité (Derringer)",
    goals_hint: "Maximiser : d = 0 sous la limite basse, d = 1 au-dessus de la limite haute.\nMinimiser : d = 1 sous la limite basse, d = 0 au-dessus de la limite haute.\nCible : d = 1 à la cible, 0 hors des limites. Exposants de forme > 1 : d plus exigeant, < 1 plus tolérant.",
    find_opt: "Trouver l'optimum", pred_title: "Prédiction en un point (unités réelles)", predict: "Prédire",
    first_load: "Le premier chargement télécharge Python (≈ 20 Mo) ; ensuite il est en cache.",
    loading_python: "Chargement de Python…", loading_scipy: "Chargement de numpy et scipy…",
    loading_jd: "Chargement de JohnDOE…", restarting: "Redémarrage de Python…", ready: "Prêt",
    failed: "Impossible de charger Python : ", busy: "Calcul en cours…", stopped: "Calcul interrompu.",
    var_title_mcf: "Facteurs - Matrice factorielle (MCF)", var_title_doehlert: "Facteurs - Doehlert",
    var_title_mixture: "Composantes du mélange", n_factors: "Nombre de facteurs :",
    n_comps: "Nombre de composantes :", hint_mcf: "Saisie des valeurs correspondant aux niveaux -1 et +1.",
    hint_doehlert: "Saisie en valeur centrale et pas de variation.", hint_mixture: "Proportions en fractions (0-1).",
    col_name: "Nom", col_unit: "Unité", col_m1: "Valeur -1", col_p1: "Valeur +1", col_center: "Valeur centrale",
    col_step: "Pas de variation", col_lower: "Borne inf.", col_upper: "Borne sup.",
    e_name_req: "Ligne {i} : un nom est requis.", e_num_req: "{n} : des valeurs numériques sont requises.",
    e_mix_bounds: "{n} : il faut 0 ≤ borne inf. < borne sup. ≤ 1.",
    e_step: "{n} : le pas de variation doit être strictement positif.",
    e_m1p1: "{n} : les valeurs -1 et +1 doivent être différentes.", e_unique: "Les noms doivent être uniques.",
    e_mix_sum: "Mélange impossible : somme des bornes inf. = {l} (< 1) et somme des bornes sup. = {u} (≥ 1).",
    e_resp_req: "Réponse {i} : un nom est requis.", e_resp_unique: "Les noms de réponses doivent être uniques.",
    e_resp_factor: "Une réponse ne peut pas avoir le même nom qu'un facteur.",
    confirm_clear: "Modifier le nombre de variables ou le type d'étude effacera le plan et les résultats actuels. Continuer ?",
    study_applied: "Définition de l'étude appliquée.",
    confirm_regen: "Des résultats ont déjà été saisis. Générer un nouveau plan les effacera. Continuer ?",
    generated: "Plan généré : {name}, {n} essais.", no_design: "Aucun plan",
    ws_label: "{d} — {n} essais, {done} complets. Saisissez les résultats dans les colonnes jaunes (Ctrl+V colle un bloc copié depuis Excel). Les valeurs des facteurs peuvent être modifiées pour noter les conditions réelles.",
    ws_mix: " Les proportions des mélanges sont des fractions.",
    not_number: "« {v} » n'est pas un nombre", confirm_del: "Supprimer {n} essai(s) ?",
    select_rows: "Cochez d'abord les essais à supprimer.", run: "N°", order: "Ordre", type: "Type",
    not_fitted: "<h2>Réponse {r}</h2><p>Pas encore ajustée. Choisissez le modèle puis cliquez sur <b>Ajuster le modèle</b>.</p>",
    no_resp: "Aucune réponse définie.", custom: "Personnalisé",
    need_design: "Générez un plan et saisissez des résultats d'abord.", all_fitted: "Toutes les réponses sont ajustées.",
    removed: "{n} terme(s) supprimé(s).",
    no_data_plot: "Générez un plan et saisissez des résultats pour tracer les graphiques.",
    col_resp: "Réponse", col_cond: "Condition", col_limit: "Limite", col_value: "Y cible",
    g_none: "Aucun (ignorer)", g_maximize: "Maximiser", g_minimize: "Minimiser", g_target: "Cible",
    g_range: "Dans l'intervalle", col_goal: "Objectif", col_low: "Limite basse", col_target: "Cible",
    col_high: "Limite haute", col_s: "Forme s (bas)", col_t: "Forme t (haut)", col_imp: "Importance",
    opened: "Étude ouverte : {n}", imported: "Feuille importée : {n} essais.",
    confirm_discard: "L'étude en cours a été modifiée. La remplacer quand même ?",
    confirm_reset: "Effacer tout le travail en cours (étude enregistrée dans ce navigateur) ?",
    nothing_report: "Aucun modèle ajusté à exporter : ajustez d'abord un modèle (onglet Analyse).",
    modified: "modifiée", study: "Étude", runs: "essais", ax_a: "Bas gauche :", ax_b: "Bas droite :",
    ax_c: "Haut :", no_plot: "Aucun graphique à exporter.", new_hint: "Nouvelle étude : définissez les facteurs puis générez le plan (ou Fichiers ▸ Exemples).",
    saved: "Étude enregistrée : {n}", design_none: "<p>Pas encore de plan : choisissez un plan et cliquez sur <b>Générer le plan</b>.</p>",
  },
  en: {
    subtitle: "Design of experiments", files: "Files", m_new: "New study",
    m_open: "Open a study (.jdoe)…", m_save: "Save the study (.jdoe)",
    m_import: "Import worksheet (CSV)…", m_export: "Export worksheet (CSV)",
    m_report: "Export report (HTML)", m_png: "Export graph (PNG)", examples: "Examples",
    ex_screening: "Screening 2^(5-1) (MCF)", ex_ccd: "Reaction yield, central composite",
    ex_doehlert: "Doehlert, 2 factors", ex_mixture: "Three-component blend",
    reset: "Reset everything", stop: "Stop",
    tab_study: "1. Study", tab_design: "2. Design", tab_sheet: "3. Worksheet", tab_analysis: "4. Analysis",
    tab_graphs: "5. Graphics", tab_optim: "6. Optimization", tab_help: "Help",
    title: "Study title:", study_type: "Study type", k_mcf: "MCF (factorial matrix)",
    k_mixture: "Mixture (optional)", responses: "Responses", n_resp: "Number of responses:", apply: "Apply",
    design: "Design:", randomize: "randomize run order", generate: "Generate design",
    coded_matrix: "Design matrix (coded)", real_plan: "Experimental plan (real units)",
    prior_model: "A-priori model:", show_coded: "show coded values", by_order: "sort by run order",
    add_run: "＋ Run", del_runs: "Delete ticked runs", rerandom: "Re-randomize order",
    import_csv: "Import CSV…", export_csv: "Export CSV",
    response: "Response:", model: "Model:", terms_hint: "Terms of the model (tick / untick):",
    exp_error: "Experimental error", use_known: "use a known standard deviation", std_dev: "Std. deviation:",
    dof: "Degrees of freedom:", fit: "Fit model", fit_all: "Fit all responses",
    eliminate: "Backward elimination", export_report: "Export report (HTML)",
    graph: "Graph:", third: "3rd:", lv_auto: "auto levels", step: "Step", show_points: "points",
    circle: "circle", hexagon: "hexagon", fixed_values: "Fixed values (other variables)",
    fixed_hint: "Empty = centre of the domain (lower bound for a mixture).",
    st_colors: "Colours", st_limit: "Limit", st_zone: "Zone", gradient: "Gradient:",
    labels: "values on the curves", limit_hint: "Red limit for the displayed response (contour plots).",
    limit_on: "show the limit", shade: "shade the non-conforming region",
    zone_on: "acceptable zone (all conditions)", target_pt: "Target point", place: "Place", clear: "Clear",
    desir_title: "Desirability functions (Derringer)",
    goals_hint: "Maximize: d = 0 below the lower limit, d = 1 above the upper limit.\nMinimize: d = 1 below the lower limit, d = 0 above the upper limit.\nTarget: d = 1 at the target, 0 outside the limits. Shape exponents > 1 make d stricter, < 1 more lenient.",
    find_opt: "Find the optimum", pred_title: "Prediction at a given point (real units)", predict: "Predict",
    first_load: "The first visit downloads Python (≈ 20 MB); it is cached afterwards.",
    loading_python: "Loading Python…", loading_scipy: "Loading numpy and scipy…",
    loading_jd: "Loading JohnDOE…", restarting: "Restarting Python…", ready: "Ready",
    failed: "Could not load Python: ", busy: "Calculating…", stopped: "Calculation stopped.",
    var_title_mcf: "Factors - Factorial matrix (MCF)", var_title_doehlert: "Factors - Doehlert",
    var_title_mixture: "Mixture components", n_factors: "Number of factors:",
    n_comps: "Number of components:", hint_mcf: "Enter the values of the -1 and +1 levels.",
    hint_doehlert: "Enter the centre value and the variation step.", hint_mixture: "Proportions as fractions (0-1).",
    col_name: "Name", col_unit: "Unit", col_m1: "Value -1", col_p1: "Value +1", col_center: "Centre value",
    col_step: "Variation step", col_lower: "Lower bound", col_upper: "Upper bound",
    e_name_req: "Row {i}: a name is required.", e_num_req: "{n}: numeric values are required.",
    e_mix_bounds: "{n}: 0 ≤ lower bound < upper bound ≤ 1 is required.",
    e_step: "{n}: the variation step must be strictly positive.",
    e_m1p1: "{n}: the -1 and +1 values must differ.", e_unique: "Names must be unique.",
    e_mix_sum: "Impossible mixture: sum of lower bounds = {l} (< 1) and sum of upper bounds = {u} (≥ 1).",
    e_resp_req: "Response {i}: a name is required.", e_resp_unique: "Response names must be unique.",
    e_resp_factor: "A response cannot have the same name as a factor.",
    confirm_clear: "Changing the number of variables or the study type will erase the current design and results. Continue?",
    study_applied: "Study definition applied.",
    confirm_regen: "Results have already been entered. Generating a new design will erase them. Continue?",
    generated: "Design generated: {name}, {n} runs.", no_design: "No design",
    ws_label: "{d} - {n} runs, {done} complete. Enter results in the yellow columns (Ctrl+V pastes a block from Excel). Factor values can be edited to record the actual conditions.",
    ws_mix: " Mixture proportions are fractions.",
    not_number: "'{v}' is not a number", confirm_del: "Delete {n} run(s)?",
    select_rows: "Tick the runs to delete first.", run: "#", order: "Order", type: "Type",
    not_fitted: "<h2>Response {r}</h2><p>Not fitted yet. Choose the model and click <b>Fit model</b>.</p>",
    no_resp: "No response defined.", custom: "Custom",
    need_design: "Generate a design and enter results first.", all_fitted: "All responses fitted.",
    removed: "{n} term(s) removed.",
    no_data_plot: "Generate a design and enter results to draw the graphs.",
    col_resp: "Response", col_cond: "Condition", col_limit: "Limit", col_value: "Target Y",
    g_none: "None (ignore)", g_maximize: "Maximize", g_minimize: "Minimize", g_target: "Target",
    g_range: "In range", col_goal: "Goal", col_low: "Lower limit", col_target: "Target",
    col_high: "Upper limit", col_s: "Shape s (low)", col_t: "Shape t (high)", col_imp: "Importance",
    opened: "Study opened: {n}", imported: "Worksheet imported: {n} runs.",
    confirm_discard: "The current study was modified. Replace it anyway?",
    confirm_reset: "Erase all current work (study kept in this browser)?",
    nothing_report: "No fitted model to export: fit a model first (Analysis tab).",
    modified: "modified", study: "Study", runs: "runs", ax_a: "Bottom left:", ax_b: "Bottom right:",
    ax_c: "Top:", no_plot: "No graph to export.", new_hint: "New study: define the factors, then generate the design (or Files ▸ Examples).",
    saved: "Study saved: {n}", design_none: "<p>No design yet: choose a design and click <b>Generate design</b>.</p>",
  },
};
const GRAPH_LABELS = {
  boxplot: ["Boxplot & points expérimentaux", "Boxplot & experimental points"],
  contour: ["Courbes isoréponses", "Contour plot"], surface: ["Surface de réponse 3D", "Response surface 3D"],
  coef: ["Coefficients", "Coefficients"], pareto: ["Diagramme de Pareto", "Pareto chart"],
  halfnormal: ["Graphe semi-normal (Daniel)", "Half-normal plot (Daniel)"],
  main: ["Effets principaux (traces)", "Main effects (traces)"], interaction: ["Interaction", "Interaction"],
  obs_pred: ["Observé / prédit", "Observed vs predicted"], resid_pred: ["Résidus / prédit", "Residuals vs predicted"],
  resid_order: ["Résidus / ordre des essais", "Residuals vs run order"],
  resid_normal: ["Droite de Henry des résidus", "Normal probability plot of residuals"],
  variance: ["Fonction de variance", "Variance function"], desir: ["Désirabilité globale D", "Overall desirability D"],
  ternary: ["Courbes isoréponses (ternaire)", "Ternary contour plot"], trace: ["Traces de Cox", "Cox trace plot"],
  design: ["Points du plan (simplexe)", "Design points (simplex)"],
};
// French versions of the design-form texts written by Python
const DES_FR = {
  "Full factorial 2^k": "Factoriel complet 2^k", "Fractional factorial 2^(k-p)": "Factoriel fractionnaire 2^(k-p)",
  "Plackett-Burman (screening)": "Plackett-Burman (criblage)",
  "General full factorial (multi-level)": "Factoriel complet général (multiniveaux)",
  "Central composite (Box-Wilson)": "Composite centré (Box-Wilson)", "Doehlert (uniform shell)": "Doehlert (réseau uniforme)",
  "D-optimal (exchange algorithm)": "D-optimal (algorithme d'échange)",
  "Latin hypercube (space filling)": "Hypercube latin (remplissage de l'espace)",
  "Simplex lattice {q,m}": "Réseau simplexe {q,m}", "Simplex centroid": "Simplexe centré",
  "Extreme vertices (constrained mixture)": "Sommets extrêmes (mélange contraint)",
  "D-optimal mixture (constrained)": "Mélange D-optimal (contraint)",
  "Center points": "Points au centre", "Replicates of the design": "Répétitions du plan", "Replicates": "Répétitions",
  "p (number of generators)": "p (nombre de générateurs)", "Generators": "Générateurs", "Number of runs": "Nombre d'essais",
  "Levels per factor": "Niveaux par facteur", "Additional center points": "Points au centre supplémentaires",
  "Axial distance": "Distance axiale", "Custom alpha": "Alpha personnalisé",
  "Fraction of factorial part (p)": "Fraction de la partie factorielle (p)",
  "Inscribed (axial points at +/-1)": "Inscrit (points axiaux à ±1)", "Model": "Modèle",
  "Candidate levels per factor": "Niveaux candidats par facteur", "Random starts": "Départs aléatoires",
  "Degree m": "Degré m", "Add axial (interior check) points": "Ajouter les points axiaux (contrôle intérieur)",
  "Add overall centroid": "Ajouter le centre de gravité", "Extra replicates of the centroid": "Répétitions supplémentaires du centre",
  "Include edge centres": "Inclure les milieux d'arêtes", "Include overall centroid": "Inclure le centre de gravité",
  "Include interior points": "Inclure des points intérieurs", "Rotatable": "Isovariant par rotation",
  "Face centred (alpha = 1)": "Faces centrées (alpha = 1)", "Spherical (alpha = sqrt k)": "Sphérique (alpha = √k)",
  "Custom value": "Valeur personnalisée", "0 = number of coefficients + 5": "0 = nombre de coefficients + 5",
  "0 = number of coefficients + 4": "0 = nombre de coefficients + 4",
  "Comma separated, e.g. D=ABC, E=-AB. Letters: A=X1, B=X2, ... (I skipped)": "Séparés par des virgules, ex. D=ABC, E=-AB. Lettres : A=X1, B=X2, … (I omis)",
  "Comma separated number of levels, e.g. 3,3,2": "Nombres de niveaux séparés par des virgules, ex. 3,3,2",
  "All 2^k combinations of the low/high levels. Estimates all main effects and interactions.": "Toutes les 2^k combinaisons des niveaux bas/haut. Estime tous les effets principaux et interactions.",
  "Fraction of the 2^k design. Choose generators to control the aliasing (resolution is shown after generation).": "Fraction du plan 2^k. Les générateurs contrôlent les aliases (la résolution est affichée après génération).",
  "Screening design: main effects only, N multiple of 4.": "Plan de criblage : effets principaux seulement, N multiple de 4.",
  "Every combination of the chosen numbers of levels.": "Toutes les combinaisons des nombres de niveaux choisis.",
  "Factorial + axial (star) + center points, for second-degree models.": "Factoriel + points axiaux (étoile) + points au centre, pour les modèles du second degré.",
  "Three-level design for second-degree models, no corner points (k >= 3).": "Plan à trois niveaux pour modèles du second degré, sans sommets (k ≥ 3).",
  "Uniformly distributed points on a sphere; easily extended or moved.": "Points répartis uniformément sur une sphère ; facile à étendre ou à déplacer.",
  "Selects the N points of a candidate grid maximizing det(X'X) for the chosen model (Fedorov exchange).": "Choisit les N points d'une grille de candidats maximisant det(X'X) pour le modèle choisi (échange de Fedorov).",
  "Space-filling design for exploration / non-polynomial modelling.": "Plan de remplissage de l'espace pour l'exploration / la modélisation non polynomiale.",
  "All blends with proportions 0, 1/m, ..., 1 (in pseudo-components).": "Tous les mélanges de proportions 0, 1/m, …, 1 (en pseudo-composantes).",
  "Pure components, binary 50/50 blends, ternary 1/3 blends ... centroid.": "Constituants purs, mélanges binaires 50/50, ternaires 1/3 … centre de gravité.",
  "Vertices of the constrained region (McLean-Anderson) plus optional edge centres / centroid. Uses lower AND upper bounds.": "Sommets du domaine contraint (McLean-Anderson) plus milieux d'arêtes / centre en option. Utilise les bornes inf. ET sup.",
  "D-optimal selection among the candidate points of the constrained region.": "Sélection D-optimale parmi les points candidats du domaine contraint.",
  " Upper bounds of components are not taken into account.": " Les bornes supérieures des constituants ne sont pas prises en compte.",
  "Linear (first degree)": "Linéaire (premier degré)", "Linear + 2-factor interactions": "Linéaire + interactions d'ordre 2",
  "Quadratic (second degree)": "Quadratique (second degré)", "Full interaction model (all orders)": "Modèle synergique complet (tous ordres)",
  "Cubic (third degree)": "Cubique (troisième degré)", "Scheffé linear": "Scheffé linéaire",
  "Scheffé quadratic": "Scheffé quadratique", "Scheffé special cubic": "Scheffé cubique spécial",
};

let LANG = (() => {
  try { const l = localStorage.getItem(LANG_KEY); if (l) return l; } catch (e) { /* */ }
  return (navigator.language || "fr").toLowerCase().startsWith("fr") ? "fr" : "en";
})();
function t(key, vars) {
  let s = (I18N[LANG] && I18N[LANG][key]) || I18N.en[key] || key;
  if (vars) for (const k in vars) s = s.split("{" + k + "}").join(vars[k]);
  return s;
}
function trD(s) {
  if (LANG !== "fr" || !s) return s;
  if (DES_FR[s]) return DES_FR[s];
  let out = s;
  for (const k in DES_FR) if (k.startsWith(" ") && out.endsWith(k)) out = trD(out.slice(0, -k.length)) + DES_FR[k];
  return out;
}
function applyI18n() {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  $("btnLang").textContent = LANG === "fr" ? "EN" : "FR";
  document.title = "JohnDOE — " + t("subtitle");
}

// ================================================================== state
const $ = (id) => document.getElementById(id);
function defaults() {
  return {
    P: null, fileName: "", dirty: false, tab: "study",
    study: { mode: "mcf", title: "", vars: { mcf: [], doehlert: [], mixture: [] },
      resp: { mcf: [], doehlert: [], mixture: [] }, dirty: false },
    design: { sig: "", key: "", values: {}, randomize: false, model: "" },
    ws: { coded: false, byOrder: false },
    an: { resp: "", known: false, sigma: "", df: "10", alpha: "0.05" },
    reports: {},
    gr: { kind: "boxplot", resp: "", axes: [0, 1, 2], fixed: [], lvMode: "auto", levels: 12, vmin: "", vstep: "",
      points: true, circle: true, hexagon: false, cmap: "viridis", labels: true, sub: "colors",
      limits: {}, zone: { enabled: false, rows: [] }, target: { placed: false, rows: [] } },
    op: { point: [], out: "" },
  };
}
let S = defaults();

function saveState() {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(S)); } catch (e) { /* storage unavailable or full */ }
}
let saveTimer = null;
function saveSoon() { clearTimeout(saveTimer); saveTimer = setTimeout(saveState, 400); }
function loadState() {
  try {
    const d = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
    if (d && d.P && d.P.factors) {
      const base = defaults();
      for (const k in base) {
        if (d[k] === undefined) continue;
        if (base[k] && typeof base[k] === "object" && !Array.isArray(base[k]) && k !== "P" && k !== "reports")
          S[k] = Object.assign(base[k], d[k]);
        else S[k] = d[k];
      }
      return true;
    }
  } catch (e) { /* */ }
  return false;
}

// ================================================================= worker
let worker = null, readyPromise = null, nextId = 1, workerReady = false;
const pending = new Map();
let busyCount = 0, busyTimer = null;
function startWorker(restart) {
  workerReady = false;
  worker = new Worker("worker.js?v=" + VERSION, { type: "module" });
  showLoader(t(restart ? "restarting" : "loading_python"));
  readyPromise = new Promise((resolve, reject) => {
    worker.onmessage = (e) => {
      const m = e.data;
      if (m.status) {
        if (m.status === "ready") { workerReady = true; hideLoader(); resolve(); }
        else if (m.status === "failed") { showLoader(t("failed") + m.error, true); reject(new Error(m.error)); }
        else showLoader(t(m.status));
        return;
      }
      const p = pending.get(m.id);
      if (!p) return;
      pending.delete(m.id);
      const r = JSON.parse(m.result);
      if (r.error) p.reject(r); else p.resolve(r);
    };
    worker.onerror = (e) => { showLoader(t("failed") + (e.message || "worker error"), true); };
  });
  worker.postMessage({ init: true, version: VERSION, base: new URL("./", location.href).href });
}
function busyStart() {
  busyCount++;
  if (busyCount === 1) {
    clearTimeout(busyTimer);
    busyTimer = setTimeout(() => {
      showLoader(t("busy"));
      $("btnStop2").hidden = false;
      $("btnStop").hidden = false;
    }, 500);
  }
}
function busyEnd() {
  busyCount = Math.max(0, busyCount - 1);
  if (!busyCount) {
    clearTimeout(busyTimer);
    $("btnStop2").hidden = true;
    $("btnStop").hidden = true;
    if (workerReady) hideLoader();
  }
}
async function call(cmd, payload) {
  await readyPromise;
  busyStart();
  try {
    return await new Promise((resolve, reject) => {
      const id = nextId++;
      pending.set(id, { resolve, reject });
      worker.postMessage({ id, cmd, payload });
    });
  } finally { busyEnd(); }
}
function stopWorker() {
  if (!busyCount) return;
  worker.terminate();
  const waiting = Array.from(pending.values());
  pending.clear();
  busyCount = 0;
  clearTimeout(busyTimer);
  $("btnStop").hidden = true;
  $("btnStop2").hidden = true;
  startWorker(true);
  waiting.forEach((p) => p.reject({ error: t("stopped") }));
}
function showLoader(text, error) {
  $("loader").hidden = false;
  $("loaderText").textContent = text;
  $("loader").querySelector(".spinner").style.display = error ? "none" : "";
}
function hideLoader() { $("loader").hidden = true; }

// ================================================================ helpers
function toast(msg, isError, ms) {
  const el = $("toast");
  el.textContent = msg;
  el.className = "toast" + (isError ? " error" : "");
  el.hidden = false;
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.hidden = true; }, ms || (isError ? 7000 : 3500));
}
function status(msg) { $("status").textContent = msg; }
function errText(r) { return (r && (r.error || r.message)) || String(r); }
function showError(r, title) {
  const msg = (title ? title + " — " : "") + errText(r);
  toast(msg, true, 9000);
  status(msg.replace(/\n/g, "  |  "));
  if (r && r.trace) console.error(r.trace);
}
function esc(s) {
  return String(s === null || s === undefined ? "" : s).replace(/[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fmt(v, digits) {
  if (v === null || v === undefined || !isFinite(v)) return "";
  if (v === 0) return "0";
  return String(parseFloat(Number(v).toPrecision(digits || 6)));
}
function num(s) {
  const txt = String(s === null || s === undefined ? "" : s).trim().replace(",", ".");
  const v = Number(txt);
  return txt !== "" && isFinite(v) ? v : null;
}
function download(name, text, mime) {
  const blob = text instanceof Blob ? text : new Blob([text], { type: mime || "text/plain;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}
function decode(buf) {
  try { return new TextDecoder("utf-8", { fatal: true }).decode(buf); }
  catch (e) { return new TextDecoder("windows-1252").decode(buf); }
}
function pickFile(accept, cb) {
  const inp = $("fileInput");
  inp.value = "";
  inp.accept = accept || "";
  inp.onchange = async () => {
    const f = inp.files && inp.files[0];
    if (!f) return;
    cb(decode(await f.arrayBuffer()), f.name);
  };
  inp.click();
}
function ask(msg) {
  return new Promise((resolve) => {
    const box = $("dialog");
    $("dialogText").textContent = msg;
    $("dlgOk").textContent = "OK";
    $("dlgCancel").textContent = LANG === "fr" ? "Annuler" : "Cancel";
    box.hidden = false;
    const done = (v) => { box.hidden = true; resolve(v); };
    $("dlgOk").onclick = () => done(true);
    $("dlgCancel").onclick = () => done(false);
  });
}
function markDirty() { S.dirty = true; renderFiles(); saveSoon(); }
function safeName(s) { return (String(s || "study").replace(/[\\/:*?"<>|]+/g, "_").trim() || "study"); }

// ============================================================ project
function isMix() { return S.P.study_type === "mixture"; }
function vars() { return isMix() ? S.P.components : S.P.factors; }
function nVar() { return vars().length; }
function nRuns() { return S.P.X.length; }
function kindOf(P) {
  P = P || S.P;
  if (P.study_type === "mixture") return "mixture";
  if (P.study_kind === "mcf" || P.study_kind === "doehlert") return P.study_kind;
  return (P.design_name || "").toLowerCase().indexOf("doehlert") >= 0 ? "doehlert" : "mcf";
}
function varLabel(j) { const v = vars()[j]; return v.unit ? `${v.name} (${v.unit})` : v.name; }
function respLabel(r) { return r.unit ? `${r.name} (${r.unit})` : r.name; }
function pseudoRange() { return 1 - S.P.components.reduce((a, c) => a + c.lower, 0); }
function toReal(j, z) {
  const v = vars()[j];
  if (isMix()) return v.lower + pseudoRange() * z;
  return (v.low + v.high) / 2 + z * (v.high - v.low) / 2;
}
function toModel(j, x) {
  const v = vars()[j];
  if (isMix()) { const r = pseudoRange(); return (x - v.lower) / (r > 0 ? r : 1); }
  const s = (v.high - v.low) / 2;
  return (x - (v.low + v.high) / 2) / (s === 0 ? 1 : s);
}
function setProject(p) {
  const oldK = S.P ? nVar() : -1;
  S.P = p;
  const k = nVar();
  if (k !== oldK) {
    S.gr.fixed = [];
    S.op.point = [];
    S.gr.axes = [0, Math.min(1, k - 1), Math.min(2, k - 1)];
  }
  const names = p.responses.map((r) => r.name);
  if (names.indexOf(S.an.resp) < 0) S.an.resp = names[0] || "";
  if (names.indexOf(S.gr.resp) < 0) S.gr.resp = names[0] || "";
  if (!S.gr.zone.rows.length || S.gr.zone.rows.some((r) => names.indexOf(r.response) < 0))
    S.gr.zone.rows = names.map((n) => ({ active: false, response: n, cond: "gt", limit: "" }));
  if (!S.gr.target.rows.length || S.gr.target.rows.some((r) => names.indexOf(r.response) < 0))
    S.gr.target.rows = names.map((n) => ({ active: false, response: n, value: "" }));
}
function invalidate() {
  S.reports = {};
  S.op.out = "";
  markDirty();
  if (S.tab === "graphs") redrawSoon();
}
function renderFiles() {
  if (!S.P) { $("files").innerHTML = ""; return; }
  const P = S.P;
  const parts = [`${t("study")} : <b>${esc(P.title)}</b>` + (S.fileName ? ` — ${esc(S.fileName)}` : "")
    + (S.dirty ? ` <span class="dirty">(${t("modified")})</span>` : "")];
  parts.push(`${esc(P.design_name || t("no_design"))}${nRuns() ? ` — ${nRuns()} ${t("runs")}` : ""}`);
  parts.push({ mcf: "MCF", doehlert: "Doehlert", mixture: LANG === "fr" ? "Mélange" : "Mixture" }[kindOf()]);
  $("files").innerHTML = parts.map((s) => `<span>${s}</span>`).join("");
}

// ============================================================ 1. study
function studyFromProject() {
  const P = S.P, st = S.study, kind = kindOf(P);
  const fBounds = (fs) => fs.map((f) => ({ name: f.name, unit: f.unit || "", a: fmt(f.low), b: fmt(f.high) }));
  const fStep = (fs) => fs.map((f) => {
    const s = (f.high - f.low) / 2;
    return { name: f.name, unit: f.unit || "", a: fmt((f.low + f.high) / 2), b: fmt(s > 0 ? s : 1) };
  });
  const cRows = (cs) => cs.map((c) => ({ name: c.name, unit: c.unit || "", a: fmt(c.lower), b: fmt(c.upper) }));
  const resp = () => P.responses.map((r) => ({ name: r.name, unit: r.unit || "" }));
  st.vars = { mcf: [], doehlert: [], mixture: [] };
  st.resp = { mcf: resp(), doehlert: resp(), mixture: resp() };
  st.mode = kind;
  st.title = P.title;
  if (kind === "mixture") {
    st.vars.mixture = cRows(P.components);
    st.vars.mcf = fBounds(P.factors);
    st.vars.doehlert = fStep(P.factors);
  } else if (kind === "doehlert") {
    st.vars.doehlert = fStep(P.factors);
    st.vars.mcf = P.factors.map((f) => ({ name: f.name, unit: f.unit || "", a: "-1", b: "1" }));
    st.vars.mixture = cRows(P.components);
  } else {
    st.vars.mcf = fBounds(P.factors);
    st.vars.doehlert = P.factors.map((f) => ({ name: f.name, unit: f.unit || "", a: "0", b: "1" }));
    st.vars.mixture = cRows(P.components);
  }
  st.dirty = false;
}
function ensureVarCount(mode, n) {
  const rows = S.study.vars[mode];
  while (rows.length < n) {
    const j = rows.length + 1;
    if (mode === "mixture") rows.push({ name: j <= 26 ? String.fromCharCode(64 + j) : `C${j}`, unit: "", a: "0", b: "1" });
    else if (mode === "doehlert") rows.push({ name: `X${j}`, unit: "", a: "0", b: "1" });
    else rows.push({ name: `X${j}`, unit: "", a: "-1", b: "1" });
  }
  rows.length = n;
}
function renderStudy() {
  const st = S.study, mode = st.mode;
  const minN = mode === "mcf" ? 1 : 2;
  if (st.vars[mode].length < minN) ensureVarCount(mode, minN);
  if (!st.resp[mode].length) st.resp[mode] = [{ name: "Y1", unit: "" }];
  $("stTitle").value = st.title;
  document.querySelectorAll("input[name=stKind]").forEach((r) => { r.checked = r.value === mode; });
  $("stVarTitle").textContent = t("var_title_" + mode);
  $("stNLabel").textContent = t(mode === "mixture" ? "n_comps" : "n_factors");
  $("stHint").textContent = t("hint_" + mode);
  $("stNVar").min = minN;
  $("stNVar").value = st.vars[mode].length;
  const cols = mode === "mixture" ? ["col_lower", "col_upper"] : mode === "doehlert" ? ["col_center", "col_step"] : ["col_m1", "col_p1"];
  let h = `<tr><th></th><th>${t("col_name")}</th><th>${t("col_unit")}</th><th>${t(cols[0])}</th><th>${t(cols[1])}</th></tr>`;
  st.vars[mode].forEach((v, i) => {
    h += `<tr><td class="idx">${i + 1}</td>` +
      `<td><input data-v="${i}" data-f="name" value="${esc(v.name)}"></td>` +
      `<td><input data-v="${i}" data-f="unit" value="${esc(v.unit)}"></td>` +
      `<td><input class="num" inputmode="decimal" data-v="${i}" data-f="a" value="${esc(v.a)}"></td>` +
      `<td><input class="num" inputmode="decimal" data-v="${i}" data-f="b" value="${esc(v.b)}"></td></tr>`;
  });
  $("tblVars").innerHTML = h;
  $("stNResp").value = st.resp[mode].length;
  h = `<tr><th></th><th>${t("col_name")}</th><th>${t("col_unit")}</th></tr>`;
  st.resp[mode].forEach((r, i) => {
    h += `<tr><td class="idx">${i + 1}</td><td><input data-r="${i}" data-f="name" value="${esc(r.name)}"></td>` +
      `<td><input data-r="${i}" data-f="unit" value="${esc(r.unit)}"></td></tr>`;
  });
  $("tblResp").innerHTML = h;
}
function readStudy() {
  const st = S.study, mode = st.mode;
  const out = [];
  st.vars[mode].forEach((v, i) => {
    const name = String(v.name).trim(), a = num(v.a), b = num(v.b);
    if (!name) throw new Error(t("e_name_req", { i: i + 1 }));
    if (a === null || b === null) throw new Error(t("e_num_req", { n: name }));
    if (mode === "mixture") {
      if (!(a >= 0 && a < b && b <= 1)) throw new Error(t("e_mix_bounds", { n: name }));
      out.push({ name, unit: v.unit, lower: a, upper: b });
    } else if (mode === "doehlert") {
      if (b <= 0) throw new Error(t("e_step", { n: name }));
      out.push({ name, unit: v.unit, low: a - b, high: a + b });
    } else {
      if (a === b) throw new Error(t("e_m1p1", { n: name }));
      out.push({ name, unit: v.unit, low: a, high: b });
    }
  });
  const names = out.map((v) => v.name);
  if (new Set(names).size !== names.length) throw new Error(t("e_unique"));
  if (mode === "mixture") {
    const L = out.reduce((s, c) => s + c.lower, 0), U = out.reduce((s, c) => s + c.upper, 0);
    if (L >= 1 || U < 1) throw new Error(t("e_mix_sum", { l: fmt(L, 4), u: fmt(U, 4) }));
  }
  const resp = st.resp[mode].map((r, i) => {
    const name = String(r.name).trim();
    if (!name) throw new Error(t("e_resp_req", { i: i + 1 }));
    return { name, unit: r.unit };
  });
  const rn = resp.map((r) => r.name);
  if (new Set(rn).size !== rn.length) throw new Error(t("e_resp_unique"));
  if (rn.some((n) => names.indexOf(n) >= 0)) throw new Error(t("e_resp_factor"));
  return { variables: out, responses: resp };
}
async function applyStudy(showOk) {
  const st = S.study, mode = st.mode, P = S.P;
  let def;
  try { def = readStudy(); } catch (e) { toast(e.message, true); return false; }
  const newType = mode === "mixture" ? "mixture" : "process";
  if (nRuns() && (def.variables.length !== nVar() || newType !== P.study_type)) {
    if (!(await ask(t("confirm_clear")))) return false;
  }
  try {
    const r = await call("apply_study", { project: P, kind: mode, title: st.title,
      variables: def.variables, responses: def.responses });
    setProject(r.project);
  } catch (r) { showError(r); return false; }
  st.dirty = false;
  invalidate();
  if (showOk) toast(t("study_applied"));
  status(t("study_applied"));
  return true;
}

// ============================================================ 2. design
let FORMS = null, FORMS_SIG = "";
function designSig() { return `${kindOf()}:${nVar()}`; }
function currentForm() { return FORMS ? FORMS.find((f) => f.key === S.design.key) : null; }
function paramValue(form, p) {
  const vals = S.design.values[form.key] || {};
  return vals[p.key] !== undefined ? vals[p.key] : p.default;
}
async function renderDesign() {
  const sig = designSig();
  if (!FORMS || FORMS_SIG !== sig) {
    try { FORMS = (await call("design_forms", { project: S.P })).forms; FORMS_SIG = sig; }
    catch (r) { showError(r); return; }
  }
  if (S.design.sig !== sig) { S.design.values = {}; S.design.sig = sig; }
  if (!currentForm()) S.design.key = FORMS[0].key;
  $("dsKind").innerHTML = FORMS.map((f) => `<option value="${f.key}">${esc(trD(f.label))}</option>`).join("");
  $("dsKind").value = S.design.key;
  $("dsRandom").checked = !!S.design.randomize;
  renderDesignParams();
  await renderDesignView();
}
function renderDesignParams() {
  const f = currentForm();
  if (!f) return;
  $("dsInfo").textContent = trD(f.info);
  let h = "";
  f.params.forEach((p) => {
    const v = paramValue(f, p), tip = p.tip ? ` title="${esc(trD(p.tip))}"` : "";
    const lab = `<label${tip}>${esc(trD(p.label))}</label>`;
    if (p.kind === "bool") {
      h += `${lab}<label class="chk"><input type="checkbox" data-p="${p.key}"${v ? " checked" : ""}></label>`;
    } else if (p.kind === "choice") {
      h += lab + `<select class="sel2" data-p="${p.key}"${tip}>` + p.options.map((o) =>
        `<option value="${esc(o[0])}"${String(o[0]) === String(v) ? " selected" : ""}>${esc(trD(String(o[1])))}</option>`).join("") + "</select>";
    } else if (p.kind === "text") {
      h += `${lab}<input class="txt" data-p="${p.key}" value="${esc(v)}"${tip}>`;
    } else {
      const mn = p.min !== undefined ? p.min : 0;
      h += `${lab}<input class="num" type="number" data-p="${p.key}" value="${esc(v)}" min="${mn}"` +
        (p.max !== undefined ? ` max="${p.max}"` : "") + (p.kind === "float" ? ' step="any"' : "") + `${tip}>`;
    }
  });
  $("dsParams").innerHTML = h;
}
function readParams(f) {
  const out = {};
  for (const p of f.params) {
    let v = paramValue(f, p);
    if (p.kind === "int" || p.kind === "float") {
      let x = num(v);
      if (x === null) x = Number(p.default);
      if (p.kind === "int") x = Math.round(x);
      const mn = p.min !== undefined ? p.min : 0;
      if (x < mn) x = mn;
      if (p.max !== undefined && x > p.max) x = p.max;
      v = x;
    } else if (p.kind === "bool") v = !!v;
    else if (p.kind === "choice") {
      const o = p.options.find((op) => String(op[0]) === String(v));
      v = o ? o[0] : p.default;
    } else v = String(v);
    out[p.key] = v;
  }
  return out;
}
async function onDesignParam(el) {
  const f = currentForm();
  const key = el.dataset.p;
  const vals = S.design.values[f.key] || (S.design.values[f.key] = {});
  vals[key] = el.type === "checkbox" ? el.checked : el.value;
  if (f.key === "frac" && key === "p") {
    try {
      const r = await call("default_gens", { k: nVar(), p: readParams(f).p });
      vals.gens = r.gens;
      renderDesignParams();
    } catch (r) { showError(r); }
  }
  saveSoon();
}
async function generate() {
  const f = currentForm(), P = S.P;
  if (!f) return;
  if (S.study.dirty && !(await applyStudy(false))) return;
  const hasY = P.Y.some((row) => row.some((v) => v !== null));
  if (nRuns() && hasY && !(await ask(t("confirm_regen")))) return;
  try {
    const r = await call("generate", { project: S.P, key: f.key, values: readParams(f), randomize: !!S.design.randomize });
    setProject(r.project);
    S.design.model = "";
    invalidate();
    toast(t("generated", { name: r.name, n: r.n }));
    status(t("generated", { name: r.name, n: r.n }));
  } catch (r) { showError(r); return; }
  await renderDesignView();
}
async function renderDesignView() {
  const P = S.P;
  if (!nRuns()) {
    $("tblCoded").innerHTML = "";
    $("tblReal").innerHTML = "";
    $("dsModel").innerHTML = "";
    $("dsReport").innerHTML = t("design_none");
    return;
  }
  let r;
  try { r = await call("design_view", { project: P, model: S.design.model || null }); }
  catch (e) { showError(e); return; }
  S.design.model = r.model;
  const zx = isMix() ? "Z" : "X";
  let h = `<tr><th>${t("run")}</th><th>${t("type")}</th>` + vars().map((v, j) => `<th>${zx}${j + 1}</th>`).join("") + "</tr>";
  r.coded.forEach((row, i) => {
    h += `<tr><td class="l">${i + 1}</td><td class="l">${esc(r.types[i] || "")}</td>` + row.map((v) => `<td>${fmt(v, 4)}</td>`).join("") + "</tr>";
  });
  $("tblCoded").innerHTML = h;
  h = `<tr><th>${t("run")}</th>` + vars().map((v, j) => `<th>${esc(varLabel(j))}</th>`).join("") + "</tr>";
  r.real.forEach((row, i) => {
    h += `<tr><td class="l">${i + 1}</td>` + row.map((v) => `<td>${fmt(v, 6)}</td>`).join("") + "</tr>";
  });
  $("tblReal").innerHTML = h;
  $("dsModel").innerHTML = r.presets.map((p) => `<option value="${p[0]}">${esc(trD(p[1]))}</option>`).join("");
  $("dsModel").value = r.model;
  $("dsReport").innerHTML = r.report;
}

// ============================================================ 3. worksheet
let SHEET_ROWS = [];
const wsSel = new Set();
function renderSheet() {
  const P = S.P, k = nVar(), coded = S.ws.coded, n = nRuns();
  $("wsCoded").checked = coded;
  $("wsOrder").checked = S.ws.byOrder;
  const rows = Array.from({ length: n }, (_, i) => i);
  if (S.ws.byOrder) rows.sort((a, b) => P.run_order[a] - P.run_order[b]);
  SHEET_ROWS = rows;
  const zx = isMix() ? "Z" : "X";
  let h = `<tr><th></th><th>${t("run")}</th><th>${t("order")}</th><th>${t("type")}</th>` +
    vars().map((v, j) => `<th>${esc(coded ? zx + (j + 1) : varLabel(j))}</th>`).join("") +
    P.responses.map((r) => `<th>${esc(respLabel(r))}</th>`).join("") + "</tr>";
  rows.forEach((i, ri) => {
    h += `<tr data-i="${i}"${wsSel.has(i) ? ' class="sel"' : ""}><td class="chk"><input type="checkbox" data-sel="${i}"${wsSel.has(i) ? " checked" : ""}></td>` +
      `<td class="l">${i + 1}</td><td class="ro">${P.run_order[i]}</td><td class="l">${esc(P.point_types[i] || "")}</td>`;
    for (let j = 0; j < k; j++) h += `<td><input data-r="${ri}" data-c="${j}" inputmode="decimal" value="${cellText(i, j)}"></td>`;
    P.responses.forEach((r, j) => { h += `<td class="y"><input data-r="${ri}" data-c="${k + j}" inputmode="decimal" value="${cellText(i, k + j)}"></td>`; });
    h += "</tr>";
  });
  $("tblSheet").innerHTML = h;
  renderSheetLabel();
}
function cellText(i, c) {
  const P = S.P, k = nVar();
  if (c >= k) return fmt(P.Y[i][c - k], 8);
  const z = P.X[i][c];
  return fmt(S.ws.coded ? z : toReal(c, z), 6);
}
function renderSheetLabel() {
  const P = S.P, n = nRuns();
  const done = P.Y.filter((row) => row.every((v) => v !== null && isFinite(v))).length;
  $("wsLabel").textContent = t("ws_label", { d: P.design_name || t("no_design"), n, done }) + (isMix() ? t("ws_mix") : "");
}
// returns true (changed), null (ignored), false (invalid)
function editCell(i, c, txt) {
  const P = S.P, k = nVar();
  const s = String(txt).trim();
  const v = s === "" ? null : num(s);
  if (s !== "" && v === null) return false;
  if (c >= k) { P.Y[i][c - k] = v; return true; }
  if (v === null) return null;
  P.X[i][c] = S.ws.coded ? v : toModel(c, v);
  if (P.point_types[i] !== "added" && P.point_types[i] !== "modified") P.point_types[i] = "modified";
  return true;
}
function onSheetChange(el) {
  const ri = Number(el.dataset.r), c = Number(el.dataset.c), i = SHEET_ROWS[ri];
  const res = editCell(i, c, el.value);
  if (res === false) toast(t("not_number", { v: el.value }), true);
  el.value = cellText(i, c);
  if (res) {
    const tr = el.closest("tr");
    if (c < nVar()) tr.children[3].textContent = S.P.point_types[i] || "";
    renderSheetLabel();
    invalidate();
  }
}
function onSheetPaste(e) {
  const el = e.target;
  if (!el.dataset || el.dataset.c === undefined) return;
  const text = (e.clipboardData || window.clipboardData).getData("text");
  if (!/[\t\n]/.test(text.replace(/[\r\n]+$/, ""))) return;
  e.preventDefault();
  const lines = text.replace(/[\r\n]+$/, "").split(/\r?\n/);
  const r0 = Number(el.dataset.r), c0 = Number(el.dataset.c), ncol = nVar() + S.P.responses.length;
  let changed = 0, bad = 0;
  lines.forEach((line, li) => {
    const r = r0 + li;
    if (r >= SHEET_ROWS.length) return;
    line.split("\t").forEach((cell, ci) => {
      const c = c0 + ci;
      if (c >= ncol) return;
      const res = editCell(SHEET_ROWS[r], c, cell);
      if (res) changed++; else if (res === false) bad++;
    });
  });
  renderSheet();
  if (changed) invalidate();
  if (bad) toast(t("not_number", { v: "…" }) + ` (${bad})`, true);
}
function addRun() {
  const P = S.P, k = nVar();
  P.X.push(isMix() ? Array(k).fill(1 / k) : Array(k).fill(0));
  P.Y.push(Array(P.responses.length).fill(null));
  P.point_types.push("added");
  P.run_order.push(P.run_order.reduce((a, b) => Math.max(a, b), 0) + 1);
  invalidate();
  renderSheet();
  const w = document.querySelector(".sheetwrap");
  w.scrollTop = w.scrollHeight;
}
async function deleteRuns() {
  const rows = Array.from(wsSel).filter((i) => i < nRuns()).sort((a, b) => a - b);
  if (!rows.length) { toast(t("select_rows")); return; }
  if (!(await ask(t("confirm_del", { n: rows.length })))) return;
  const P = S.P, drop = new Set(rows);
  const keep = P.X.map((_, i) => i).filter((i) => !drop.has(i));
  P.X = keep.map((i) => P.X[i]);
  P.Y = keep.map((i) => P.Y[i]);
  P.point_types = keep.map((i) => P.point_types[i]);
  const order = keep.map((i) => P.run_order[i]);
  const sorted = order.slice().sort((a, b) => a - b);
  P.run_order = order.map((o) => sorted.indexOf(o) + 1);
  wsSel.clear();
  invalidate();
  renderSheet();
}
function rerandomize() {
  const n = nRuns(), perm = Array.from({ length: n }, (_, i) => i + 1);
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const tmp = perm[i]; perm[i] = perm[j]; perm[j] = tmp;
  }
  S.P.run_order = perm;
  markDirty();
  renderSheet();
}

// ============================================================ 4. analysis
let MT = null;
function sigmaToProject() {
  const s = num(S.an.sigma), df = Math.max(1, Math.round(num(S.an.df) || 10));
  if (S.an.known && s !== null && s > 0) { S.P.sigma_known = s; S.P.df_known = df; }
  else { S.P.sigma_known = null; S.P.df_known = null; }
}
async function renderAnalysis() {
  const P = S.P;
  const names = P.responses.map((r) => r.name);
  if (names.indexOf(S.an.resp) < 0) S.an.resp = names[0] || "";
  $("anResp").innerHTML = names.map((n) => `<option>${esc(n)}</option>`).join("");
  $("anResp").value = S.an.resp;
  if (P.sigma_known) { S.an.known = true; S.an.sigma = fmt(P.sigma_known); S.an.df = String(P.df_known || 10); }
  $("anKnown").checked = !!S.an.known;
  $("anSigma").value = S.an.sigma;
  $("anDf").value = S.an.df;
  $("anAlpha").value = S.an.alpha;
  await renderTerms();
  showReport();
}
async function renderTerms() {
  const r = S.an.resp;
  if (!r) { $("anTerms").innerHTML = ""; $("anPreset").innerHTML = ""; return; }
  try { MT = await call("model_terms", { project: S.P, response: r }); }
  catch (e) { showError(e); return; }
  S.P.models[r] = MT.terms;
  $("anPreset").innerHTML = MT.presets.map((p) => `<option value="${p.key}">${esc(trD(p.label))}</option>`).join("") +
    `<option value="custom">${t("custom")}</option>`;
  $("anPreset").value = MT.preset;
  const sel = new Set(MT.terms.map((x) => JSON.stringify(x)));
  $("anTerms").innerHTML = MT.candidates.map((c, i) =>
    `<label><input type="checkbox" data-t="${i}"${sel.has(JSON.stringify(c.term)) ? " checked" : ""}>` +
    `<code>${esc(c.coef)}</code><span>${esc(c.label)}</span></label>`).join("");
}
function identifyPreset(terms) {
  const key = (ts) => ts.map((x) => JSON.stringify(x)).sort().join("|");
  const k = key(terms);
  const p = MT.presets.find((pr) => key(pr.terms) === k);
  return p ? p.key : "custom";
}
function showReport() {
  const r = S.an.resp;
  $("anReport").innerHTML = !r ? `<p>${t("no_resp")}</p>` : (S.reports[r] || t("not_fitted", { r: esc(r) }));
}
function onTermToggle() {
  const r = S.an.resp;
  const terms = [];
  $("anTerms").querySelectorAll("input[data-t]").forEach((cb) => { if (cb.checked) terms.push(MT.candidates[Number(cb.dataset.t)].term); });
  S.P.models[r] = terms;
  delete S.reports[r];
  $("anPreset").value = identifyPreset(terms);
  markDirty();
  showReport();
}
async function onPreset() {
  const key = $("anPreset").value, r = S.an.resp;
  if (key === "custom") return;
  const p = MT.presets.find((pr) => pr.key === key);
  S.P.models[r] = p.terms;
  delete S.reports[r];
  markDirty();
  await renderTerms();
  showReport();
}
async function fitCurrent() {
  const r = S.an.resp;
  if (!r || !nRuns()) { toast(t("need_design")); return; }
  sigmaToProject();
  try { S.reports[r] = (await call("fit", { project: S.P, response: r })).html; }
  catch (e) { showError(e); return; }
  showReport();
  saveSoon();
}
async function fitAll(quiet) {
  if (!nRuns()) { if (!quiet) toast(t("need_design")); return; }
  sigmaToProject();
  try {
    const r = await call("fit_all", { project: S.P });
    Object.assign(S.reports, r.reports);
    if (!quiet) {
      if (r.errors.length) toast(r.errors.join("\n"), true);
      else toast(t("all_fitted"));
    }
  } catch (e) { if (!quiet) showError(e); }
  if (S.tab === "analysis") showReport();
  saveSoon();
}
async function eliminate() {
  const r = S.an.resp;
  if (!r || !nRuns()) return;
  sigmaToProject();
  try {
    const res = await call("eliminate", { project: S.P, response: r, alpha: num(S.an.alpha) || 0.05 });
    S.P.models[r] = res.terms;
    S.reports[r] = res.html;
    markDirty();
    await renderTerms();
    showReport();
    toast(t("removed", { n: res.removed }));
  } catch (e) { showError(e); }
}

// ============================================================ 5. graphs
function graphKinds() { return PLOTS[kindOf()]; }
function needsAxes(kind) {
  if (["contour", "surface", "interaction"].indexOf(kind) >= 0) return 2;
  if (["ternary", "design"].indexOf(kind) >= 0) return 3;
  if (kind === "variance" || kind === "desir") return isMix() ? 3 : 2;
  return 0;
}
function hasLevels(kind) { return ["contour", "variance", "desir", "ternary"].indexOf(kind) >= 0; }
function usesFixed(kind) { return ["contour", "surface", "main", "interaction", "variance", "desir", "ternary", "design"].indexOf(kind) >= 0; }
function renderGraphs() {
  const P = S.P, g = S.gr, k = nVar();
  const kinds = graphKinds();
  if (kinds.indexOf(g.kind) < 0) g.kind = kinds[0];
  const li = LANG === "fr" ? 0 : 1;
  $("grKind").innerHTML = kinds.map((kd) => `<option value="${kd}">${esc(GRAPH_LABELS[kd][li])}</option>`).join("");
  $("grKind").value = g.kind;
  const names = P.responses.map((r) => r.name);
  if (names.indexOf(g.resp) < 0) g.resp = names[0] || "";
  $("grResp").innerHTML = names.map((n) => `<option>${esc(n)}</option>`).join("");
  $("grResp").value = g.resp;
  const opts = vars().map((v, j) => `<option value="${j}">${esc(v.name)}</option>`).join("");
  for (let a = 0; a < 3; a++) {
    $("grAx" + a).innerHTML = opts;
    if (!(g.axes[a] < k)) g.axes[a] = Math.min(a, k - 1);
    $("grAx" + a).value = String(g.axes[a]);
  }
  while (g.fixed.length < k) g.fixed.push("");
  g.fixed.length = k;
  $("grFixed").innerHTML = vars().map((v, j) =>
    `<label>${esc(varLabel(j))}</label><input class="num" inputmode="decimal" data-fx="${j}" value="${esc(g.fixed[j])}" placeholder="${fmt(isMix() ? v.lower : (v.low + v.high) / 2)}">`).join("");
  document.querySelectorAll("input[name=grLvMode]").forEach((r) => { r.checked = r.value === g.lvMode; });
  $("grLevelsN").value = g.levels;
  $("grVmin").value = g.vmin;
  $("grVstep").value = g.vstep;
  $("grPoints").checked = g.points;
  $("grCircle").checked = g.circle;
  $("grHex").checked = g.hexagon;
  $("grCmap").value = g.cmap;
  $("grLabels").checked = g.labels;
  renderLimit();
  renderZone();
  showSub(g.sub);
  graphVisibility();
  redrawSoon();
}
function graphVisibility() {
  const g = S.gr, nAx = needsAxes(g.kind), tern = nAx === 3;
  $("grAxLab0").textContent = tern ? t("ax_a") : "X :";
  $("grAxLab1").textContent = tern ? t("ax_b") : "Y :";
  $("grAxLab2").textContent = t("ax_c");
  for (let a = 0; a < 3; a++) {
    const show = a < nAx;
    $("grAx" + a).style.display = show ? "" : "none";
    $("grAxLab" + a).style.display = show ? "" : "none";
  }
  $("grLevels").style.display = hasLevels(g.kind) ? "" : "none";
  const procContour = !isMix() && ["contour", "variance", "desir"].indexOf(g.kind) >= 0;
  $("grCircleL").style.display = procContour ? "" : "none";
  $("grHexL").style.display = procContour ? "" : "none";
  $("grFixed").closest(".card").style.display = usesFixed(g.kind) ? "" : "none";
  // experimental points are only drawn on these graphs
  const withPoints = ["boxplot", "contour", "surface", "variance", "desir", "ternary"];
  $("grPointsL").style.display = withPoints.indexOf(g.kind) >= 0 ? "" : "none";
  // Colours / Limit / Zone: contour plot only
  $("grSub").style.display = g.kind === "contour" ? "" : "none";
}
function curLimit() {
  const g = S.gr;
  if (!g.limits[g.resp]) g.limits[g.resp] = { enabled: false, value: "", dir: "gt", shade: true };
  return g.limits[g.resp];
}
function renderLimit() {
  const l = curLimit();
  $("grLimOn").checked = l.enabled;
  $("grLimVal").value = l.value;
  $("grLimDir").value = l.dir;
  $("grLimShade").checked = l.shade;
}
function respOptions(sel) {
  return S.P.responses.map((r) => `<option${r.name === sel ? " selected" : ""}>${esc(r.name)}</option>`).join("");
}
function renderZone() {
  const z = S.gr.zone, tg = S.gr.target;
  $("grZoneOn").checked = z.enabled;
  let h = `<tr><th></th><th>${t("col_resp")}</th><th>${t("col_cond")}</th><th>${t("col_limit")}</th></tr>`;
  z.rows.forEach((r, i) => {
    h += `<tr><td class="idx"><input type="checkbox" data-z="${i}" data-f="active"${r.active ? " checked" : ""}></td>` +
      `<td><select data-z="${i}" data-f="response">${respOptions(r.response)}</select></td>` +
      `<td><select data-z="${i}" data-f="cond"><option value="gt"${r.cond === "gt" ? " selected" : ""}>&gt;</option>` +
      `<option value="lt"${r.cond === "lt" ? " selected" : ""}>&lt;</option></select></td>` +
      `<td><input class="num" inputmode="decimal" data-z="${i}" data-f="limit" value="${esc(r.limit)}"></td></tr>`;
  });
  $("tblZone").innerHTML = h;
  h = `<tr><th></th><th>${t("col_resp")}</th><th>${t("col_value")}</th></tr>`;
  tg.rows.forEach((r, i) => {
    h += `<tr><td class="idx"><input type="checkbox" data-tg="${i}" data-f="active"${r.active ? " checked" : ""}></td>` +
      `<td><select data-tg="${i}" data-f="response">${respOptions(r.response)}</select></td>` +
      `<td><input class="num" inputmode="decimal" data-tg="${i}" data-f="value" value="${esc(r.value)}"></td></tr>`;
  });
  $("tblTarget").innerHTML = h;
}
function showSub(name) {
  S.gr.sub = name;
  document.querySelectorAll(".subtab").forEach((b) => b.classList.toggle("active", b.dataset.sub === name));
  document.querySelectorAll("[data-subpanel]").forEach((p) => { p.hidden = p.dataset.subpanel !== name; });
}
function plotOpts() {
  const g = S.gr;
  return {
    kind: g.kind, response: g.resp, axes: g.axes.map(Number), fixed: g.fixed,
    levels_mode: g.lvMode, levels: Math.max(3, Math.min(60, Math.round(num(g.levels) || 12))),
    vmin: g.vmin, vstep: g.vstep, points: g.points, circle: g.circle, hexagon: g.hexagon,
    cmap: g.cmap, labels: g.labels, limit: curLimit(), zone: g.zone, target: g.target,
  };
}
let plotSeq = 0, plotTimer = null, plotHasFig = false;
function redrawSoon() { clearTimeout(plotTimer); plotTimer = setTimeout(redraw, 150); }
function plotMessage(msg) {
  const el = $("plot");
  if (window.Plotly && plotHasFig) Plotly.purge(el);
  plotHasFig = false;
  el.innerHTML = `<div class="plotmsg">${esc(msg)}</div>`;
}
async function redraw() {
  if (S.tab !== "graphs" || !S.P) return;
  if (!window.Plotly) { window.addEventListener("load", redrawSoon, { once: true }); return; }
  if (!nRuns()) { plotMessage(t("no_data_plot")); return; }
  const seq = ++plotSeq;
  let r;
  try { r = await call("plot", { project: S.P, opts: plotOpts(), lang: LANG }); }
  catch (e) { if (seq === plotSeq) { plotMessage(errText(e)); status(errText(e)); } return; }
  if (seq !== plotSeq || S.tab !== "graphs") return;
  drawFig(r.fig);
}
function drawFig(fig) {
  const el = $("plot");
  const layout = fig.layout;
  delete layout.square;
  // square figure: side = available width, limited by the window height
  const avail = el.parentElement.clientWidth - 24;
  const side = Math.round(Math.max(360, Math.min(avail, window.innerHeight - 150, 900)));
  if (!plotHasFig) el.innerHTML = "";
  el.style.width = side + "px";
  el.style.height = side + "px";
  layout.autosize = true;
  Plotly.react(el, fig.data, layout, { responsive: true, displaylogo: false,
    toImageButtonOptions: { filename: safeName(S.P.title) + "_" + S.gr.kind } });
  plotHasFig = true;
  status("");
}

// ============================================================ 6. optimization
function renderOptim() {
  const P = S.P, k = nVar();
  let h = `<tr><th>${t("col_resp")}</th><th>${t("col_goal")}</th><th>${t("col_low")}</th><th>${t("col_target")}</th>` +
    `<th>${t("col_high")}</th><th>${t("col_s")}</th><th>${t("col_t")}</th><th>${t("col_imp")}</th></tr>`;
  P.responses.forEach((r, i) => {
    h += `<tr><td class="ro">${esc(r.name)}</td><td><select data-g="${i}" data-f="goal">` +
      GOALS.map((g) => `<option value="${g}"${r.goal === g ? " selected" : ""}>${t("g_" + g)}</option>`).join("") + "</select></td>" +
      ["low", "target", "high", "s", "t", "importance"].map((a) =>
        `<td><input class="num" inputmode="decimal" data-g="${i}" data-f="${a}" value="${fmt(r[a])}"></td>`).join("") + "</tr>";
  });
  $("tblGoals").innerHTML = h;
  if (S.op.point.length !== k) S.op.point = vars().map((v) => fmt(isMix() ? v.lower : (v.low + v.high) / 2));
  h = "<tr>" + vars().map((v, j) => `<th>${esc(varLabel(j))}</th>`).join("") + "</tr><tr>" +
    S.op.point.map((v, j) => `<td><input class="num" inputmode="decimal" data-pt="${j}" value="${esc(v)}"></td>`).join("") + "</tr>";
  $("tblPoint").innerHTML = h;
  $("opOut").innerHTML = S.op.out;
}
function onGoal(el) {
  const r = S.P.responses[Number(el.dataset.g)], f = el.dataset.f;
  if (f === "goal") r.goal = el.value;
  else {
    const v = num(el.value);
    if (v === null) { toast(t("not_number", { v: el.value }), true); el.value = fmt(r[f]); return; }
    r[f] = v;
    el.value = fmt(v);
  }
  markDirty();
}
async function runOptimize() {
  try {
    const r = await call("optimize", { project: S.P });
    S.op.out = r.html;
    S.op.point = r.real.map((v) => fmt(v, 6));
    renderOptim();
    saveSoon();
  } catch (e) { showError(e); }
}
async function predict() {
  try {
    const r = await call("predict", { project: S.P, real: S.op.point.map(num) });
    S.op.out = r.html;
    $("opOut").innerHTML = r.html;
    saveSoon();
  } catch (e) { showError(e); }
}

// ================================================================== help
function renderHelp() {
  $("helpText").innerHTML = LANG === "fr" ? `
<h2>JohnDOE — plans d'expériences dans le navigateur</h2>
<p>Version web de JohnDOE. Les calculs (numpy, scipy) sont faits par Python dans le navigateur
(Pyodide) : aucune donnée n'est envoyée à un serveur. L'étude en cours est conservée dans ce navigateur ;
utilisez <b>Fichiers ▸ Enregistrer l'étude (.jdoe)</b> pour la garder ou l'ouvrir dans la version de bureau.</p>
<h3>Démarche</h3>
<ol>
<li><b>Étude</b> : titre, type d'étude (MCF, Doehlert ou mélange), facteurs ou constituants, réponses, puis <b>Appliquer</b>.</li>
<li><b>Plan</b> : choisissez le plan et ses paramètres, puis <b>Générer le plan</b>. La matrice codée, le plan en unités
réelles et les propriétés du plan pour le modèle a priori sont affichés.</li>
<li><b>Feuille de saisie</b> : saisissez les résultats dans les colonnes jaunes (un bloc copié depuis Excel se colle avec Ctrl+V).
Les valeurs des facteurs peuvent être corrigées pour noter les conditions réelles.</li>
<li><b>Analyse</b> : choisissez le modèle (ou cochez les termes), puis <b>Ajuster le modèle</b>. Élimination descendante des termes non significatifs, écart-type connu en option.</li>
<li><b>Graphiques</b> : boxplot, effets, résidus ; pour Doehlert et mélanges, courbes isoréponses, surface 3D, fonction de variance, désirabilité,
diagramme ternaire. Onglets Limite / Zone : limite rouge, zone acceptable multi-réponses et point cible.</li>
<li><b>Optimisation</b> : objectifs de désirabilité (Derringer) puis <b>Trouver l'optimum</b> ; prédiction en un point.</li>
</ol>
<h3>Fichiers</h3>
<p>Les fichiers .jdoe sont les mêmes que ceux de la version de bureau. La feuille de saisie s'échange en CSV (séparateur « ; »).</p>
<h3>Hors ligne / tablettes</h3>
<p>Après la première visite, Python est en cache. Sur Android : menu ⋮ de Chrome → « Ajouter à l'écran d'accueil ».</p>
<p class="hint">JohnDOE web ${VERSION}</p>` : `
<h2>JohnDOE — design of experiments in the browser</h2>
<p>Web version of JohnDOE. The calculations (numpy, scipy) run in Python inside the browser (Pyodide):
no data is sent to a server. The current study is kept in this browser; use <b>Files ▸ Save the study (.jdoe)</b>
to keep it or to open it in the desktop version.</p>
<h3>Workflow</h3>
<ol>
<li><b>Study</b>: title, study type (MCF, Doehlert or mixture), factors or components, responses, then <b>Apply</b>.</li>
<li><b>Design</b>: choose the design and its parameters, then <b>Generate design</b>. The coded matrix, the plan in real
units and the design properties for the a-priori model are shown.</li>
<li><b>Worksheet</b>: enter the results in the yellow columns (a block copied from Excel is pasted with Ctrl+V).
Factor values can be corrected to record the actual conditions.</li>
<li><b>Analysis</b>: choose the model (or tick terms), then <b>Fit model</b>. Backward elimination of non-significant terms, optional known standard deviation.</li>
<li><b>Graphics</b>: boxplot, effects, residuals; for Doehlert and mixture studies, contour plots, 3D surface, variance function,
desirability, ternary plot. Limit / Zone tabs: red limit, multi-response acceptable zone and target point.</li>
<li><b>Optimization</b>: desirability goals (Derringer), then <b>Find the optimum</b>; prediction at a given point.</li>
</ol>
<h3>Files</h3>
<p>.jdoe files are the same as in the desktop version. The worksheet is exchanged as CSV (";" separator).</p>
<h3>Offline / tablets</h3>
<p>After the first visit Python is cached. On Android: Chrome ⋮ menu → “Add to Home screen”.</p>
<p class="hint">JohnDOE web ${VERSION}</p>`;
}

// ================================================================== tabs
async function switchTab(name) {
  if (S.tab === "study" && name !== "study" && S.study.dirty) {
    if (!(await applyStudy(false))) return;
  }
  S.tab = name;
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".tabpanel").forEach((p) => { p.hidden = p.id !== name; });
  saveSoon();
  if (!S.P) return;
  if (name === "study") renderStudy();
  else if (name === "design") await renderDesign();
  else if (name === "sheet") renderSheet();
  else if (name === "analysis") await renderAnalysis();
  else if (name === "graphs") renderGraphs();
  else if (name === "optim") renderOptim();
  else if (name === "help") renderHelp();
}
function renderAll() {
  applyI18n();
  renderFiles();
  renderHelp();
  switchTab(S.tab);
}
async function loadProject(p, fileName) {
  setProject(p);
  studyFromProject();
  S.fileName = fileName || "";
  S.dirty = false;
  S.reports = {};
  S.op = { point: [], out: "" };
  S.design.model = "";
  wsSel.clear();
  renderFiles();
}
async function confirmDiscard() { return !S.dirty || ask(t("confirm_discard")); }

// ================================================================== menu
async function menuAction(act) {
  $("fileMenu").hidden = true;
  try {
    if (act === "new") {
      if (!(await confirmDiscard())) return;
      await loadProject((await call("new", {})).project, "");
      await switchTab("study");
      toast(t("new_hint"));
    } else if (act === "open") {
      if (!(await confirmDiscard())) return;
      pickFile(".jdoe,.json", async (text, name) => {
        try {
          const r = await call("parse_project", { text });
          await loadProject(r.project, name);
          toast(t("opened", { n: name }));
          await switchTab(nRunsSafe() ? "sheet" : "study");
        } catch (e) { showError(e); }
      });
    } else if (act === "save") {
      if (S.study.dirty && S.tab === "study" && !(await applyStudy(false))) return;
      const name = S.fileName && /\.jdoe$/i.test(S.fileName) ? S.fileName : safeName(S.P.title) + ".jdoe";
      download(name, JSON.stringify(S.P, null, 1), "application/json");
      S.fileName = name;
      S.dirty = false;
      renderFiles();
      saveSoon();
      toast(t("saved", { n: name }));
    } else if (act === "importCsv") {
      pickFile(".csv,.txt", async (text) => {
        try {
          const r = await call("import_csv", { project: S.P, text });
          setProject(r.project);
          invalidate();
          toast(t("imported", { n: nRuns() }));
          if (S.tab === "sheet") renderSheet(); else await switchTab("sheet");
        } catch (e) { showError(e); }
      });
    } else if (act === "exportCsv") {
      const r = await call("export_csv", { project: S.P, coded: S.ws.coded });
      download(safeName(S.P.title) + "_worksheet.csv", r.text, "text/csv;charset=utf-8");
    } else if (act === "report") {
      const names = S.P.responses.map((x) => x.name).filter((n) => S.reports[n]);
      if (!names.length) { toast(t("nothing_report"), true); return; }
      sigmaToProject();
      const r = await call("report", { project: S.P, responses: names });
      download(safeName(S.P.title) + ".html", r.html, "text/html;charset=utf-8");
    } else if (act === "png") {
      if (!plotHasFig || !window.Plotly) { toast(t("no_plot"), true); return; }
      const el = $("plot");
      Plotly.downloadImage(el, { format: "png", filename: safeName(S.P.title) + "_" + S.gr.kind,
        width: el.clientWidth, height: el.clientHeight, scale: 2 });
    } else if (act.startsWith("ex:")) {
      if (!(await confirmDiscard())) return;
      const r = await call("example", { name: act.slice(3) });
      await loadProject(r.project, "");
      await fitAll(true);
      await switchTab("sheet");
    } else if (act === "reset") {
      if (!(await ask(t("confirm_reset")))) return;
      try { localStorage.removeItem(STORE_KEY); } catch (e) { /* */ }
      S = defaults();
      FORMS = null;
      await loadProject((await call("new", {})).project, "");
      await switchTab("study");
    }
  } catch (e) { showError(e); }
}
function nRunsSafe() { return S.P && S.P.X ? S.P.X.length : 0; }

// ================================================================== wiring
function wire() {
  $("btnFile").onclick = (e) => { e.stopPropagation(); $("fileMenu").hidden = !$("fileMenu").hidden; };
  document.addEventListener("click", (e) => { if (!e.target.closest(".menu-wrap")) $("fileMenu").hidden = true; });
  document.querySelectorAll("[data-act]").forEach((b) => { b.onclick = () => menuAction(b.dataset.act); });
  $("btnStop").onclick = stopWorker;
  $("btnStop2").onclick = stopWorker;
  $("btnLang").onclick = () => {
    LANG = LANG === "fr" ? "en" : "fr";
    try { localStorage.setItem(LANG_KEY, LANG); } catch (e) { /* */ }
    renderAll();
  };
  document.querySelectorAll(".tab").forEach((b) => { b.onclick = () => switchTab(b.dataset.tab); });

  // 1. study
  $("stTitle").oninput = () => { S.study.title = $("stTitle").value; S.study.dirty = true; saveSoon(); };
  document.querySelectorAll("input[name=stKind]").forEach((r) => {
    r.onchange = () => { S.study.mode = r.value; S.study.dirty = true; renderStudy(); saveSoon(); };
  });
  $("stNVar").onchange = () => {
    const mode = S.study.mode, mn = mode === "mcf" ? 1 : 2;
    const n = Math.max(mn, Math.min(25, Math.round(num($("stNVar").value) || mn)));
    ensureVarCount(mode, n);
    S.study.dirty = true;
    renderStudy();
    saveSoon();
  };
  $("stNResp").onchange = () => {
    const rows = S.study.resp[S.study.mode];
    const n = Math.max(1, Math.min(50, Math.round(num($("stNResp").value) || 1)));
    while (rows.length < n) rows.push({ name: `Y${rows.length + 1}`, unit: "" });
    rows.length = n;
    S.study.dirty = true;
    renderStudy();
    saveSoon();
  };
  $("tblVars").addEventListener("input", (e) => {
    const el = e.target;
    if (el.dataset.v === undefined) return;
    S.study.vars[S.study.mode][Number(el.dataset.v)][el.dataset.f] = el.value;
    S.study.dirty = true;
    saveSoon();
  });
  $("tblResp").addEventListener("input", (e) => {
    const el = e.target;
    if (el.dataset.r === undefined) return;
    S.study.resp[S.study.mode][Number(el.dataset.r)][el.dataset.f] = el.value;
    S.study.dirty = true;
    saveSoon();
  });
  $("btnApply").onclick = () => applyStudy(true);

  // 2. design
  $("dsKind").onchange = () => { S.design.key = $("dsKind").value; renderDesignParams(); saveSoon(); };
  $("dsRandom").onchange = () => { S.design.randomize = $("dsRandom").checked; saveSoon(); };
  $("dsParams").addEventListener("change", (e) => { if (e.target.dataset.p) onDesignParam(e.target); });
  $("btnGenerate").onclick = generate;
  $("dsModel").onchange = () => { S.design.model = $("dsModel").value; renderDesignView(); saveSoon(); };

  // 3. worksheet
  $("wsCoded").onchange = () => { S.ws.coded = $("wsCoded").checked; renderSheet(); saveSoon(); };
  $("wsOrder").onchange = () => { S.ws.byOrder = $("wsOrder").checked; renderSheet(); saveSoon(); };
  $("wsAdd").onclick = addRun;
  $("wsDel").onclick = deleteRuns;
  $("wsRand").onclick = rerandomize;
  $("tblSheet").addEventListener("change", (e) => {
    const el = e.target;
    if (el.dataset.sel !== undefined) {
      const i = Number(el.dataset.sel);
      if (el.checked) wsSel.add(i); else wsSel.delete(i);
      el.closest("tr").classList.toggle("sel", el.checked);
    } else if (el.dataset.c !== undefined) onSheetChange(el);
  });
  $("tblSheet").addEventListener("paste", onSheetPaste);
  $("tblSheet").addEventListener("keydown", (e) => {
    const el = e.target;
    if (e.key !== "Enter" || el.dataset.c === undefined) return;
    e.preventDefault();
    const next = $("tblSheet").querySelector(`input[data-r="${Number(el.dataset.r) + 1}"][data-c="${el.dataset.c}"]`);
    if (next) { next.focus(); next.select(); } else el.blur();
  });

  // 4. analysis
  $("anResp").onchange = async () => { S.an.resp = $("anResp").value; await renderTerms(); showReport(); saveSoon(); };
  $("anPreset").onchange = onPreset;
  $("anTerms").addEventListener("change", onTermToggle);
  $("anKnown").onchange = () => { S.an.known = $("anKnown").checked; sigmaToProject(); markDirty(); };
  $("anSigma").onchange = () => { S.an.sigma = $("anSigma").value; sigmaToProject(); markDirty(); };
  $("anDf").onchange = () => { S.an.df = $("anDf").value; sigmaToProject(); markDirty(); };
  $("anAlpha").onchange = () => { S.an.alpha = $("anAlpha").value; saveSoon(); };
  $("anFit").onclick = fitCurrent;
  $("anFitAll").onclick = () => fitAll(false);
  $("anElim").onclick = eliminate;

  // 5. graphs
  const g = () => S.gr;
  const changed = () => { saveSoon(); redrawSoon(); };
  $("grKind").onchange = () => { g().kind = $("grKind").value; graphVisibility(); changed(); };
  $("grResp").onchange = () => { g().resp = $("grResp").value; renderLimit(); changed(); };
  for (let a = 0; a < 3; a++) $("grAx" + a).onchange = () => { g().axes[a] = Number($("grAx" + a).value); changed(); };
  document.querySelectorAll("input[name=grLvMode]").forEach((r) => { r.onchange = () => { g().lvMode = r.value; changed(); }; });
  $("grLevelsN").onchange = () => { g().levels = $("grLevelsN").value; g().lvMode = "auto"; renderLvMode(); changed(); };
  $("grVmin").onchange = () => { g().vmin = $("grVmin").value; g().lvMode = "step"; renderLvMode(); changed(); };
  $("grVstep").onchange = () => { g().vstep = $("grVstep").value; g().lvMode = "step"; renderLvMode(); changed(); };
  [["grPoints", "points"], ["grCircle", "circle"], ["grHex", "hexagon"], ["grLabels", "labels"]].forEach((p) => {
    $(p[0]).onchange = () => { g()[p[1]] = $(p[0]).checked; changed(); };
  });
  $("grCmap").onchange = () => { g().cmap = $("grCmap").value; changed(); };
  $("grFixed").addEventListener("change", (e) => {
    if (e.target.dataset.fx === undefined) return;
    g().fixed[Number(e.target.dataset.fx)] = e.target.value;
    changed();
  });
  document.querySelectorAll(".subtab").forEach((b) => { b.onclick = () => { showSub(b.dataset.sub); saveSoon(); }; });
  $("grLimOn").onchange = () => { curLimit().enabled = $("grLimOn").checked; changed(); };
  $("grLimVal").onchange = () => { curLimit().value = $("grLimVal").value; if (num($("grLimVal").value) !== null) curLimit().enabled = true; renderLimit(); changed(); };
  $("grLimDir").onchange = () => { curLimit().dir = $("grLimDir").value; changed(); };
  $("grLimShade").onchange = () => { curLimit().shade = $("grLimShade").checked; changed(); };
  $("grZoneOn").onchange = () => { g().zone.enabled = $("grZoneOn").checked; changed(); };
  $("tblZone").addEventListener("change", (e) => {
    const el = e.target;
    if (el.dataset.z === undefined) return;
    g().zone.rows[Number(el.dataset.z)][el.dataset.f] = el.type === "checkbox" ? el.checked : el.value;
    if (g().zone.enabled) changed(); else saveSoon();
  });
  $("tblTarget").addEventListener("change", (e) => {
    const el = e.target;
    if (el.dataset.tg === undefined) return;
    g().target.rows[Number(el.dataset.tg)][el.dataset.f] = el.type === "checkbox" ? el.checked : el.value;
    if (g().target.placed) changed(); else saveSoon();
  });
  $("grZoneAdd").onclick = () => {
    g().zone.rows.push({ active: true, response: g().resp, cond: "gt", limit: "" });
    renderZone();
    saveSoon();
  };
  $("grTgAdd").onclick = () => {
    g().target.rows.push({ active: true, response: g().resp, value: "" });
    renderZone();
    saveSoon();
  };
  $("grTgPlace").onclick = () => { g().target.placed = true; changed(); };
  $("grTgClear").onclick = () => { g().target.placed = false; changed(); };
  window.addEventListener("resize", () => { if (S.tab === "graphs" && plotHasFig) redrawSoon(); });

  // 6. optimization
  $("tblGoals").addEventListener("change", (e) => { if (e.target.dataset.g !== undefined) onGoal(e.target); });
  $("tblPoint").addEventListener("change", (e) => {
    if (e.target.dataset.pt === undefined) return;
    S.op.point[Number(e.target.dataset.pt)] = e.target.value;
    saveSoon();
  });
  $("opRun").onclick = runOptimize;
  $("opPredict").onclick = predict;

  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && busyCount) stopWorker(); });
  window.addEventListener("beforeunload", saveState);
}
function renderLvMode() {
  document.querySelectorAll("input[name=grLvMode]").forEach((r) => { r.checked = r.value === S.gr.lvMode; });
}

// =================================================================== start
async function start() {
  wire();
  const restored = loadState();
  applyI18n();
  renderHelp();
  startWorker(false);
  try { await readyPromise; } catch (e) { return; }
  if (!restored) {
    try { await loadProject((await call("new", {})).project, ""); }
    catch (e) { showError(e); return; }
    S.tab = "study";
    status(t("new_hint"));
  } else {
    status(t("ready"));
  }
  renderFiles();
  await switchTab(S.tab || "study");
}
start();
