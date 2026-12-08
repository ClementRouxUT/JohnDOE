/* Web worker (module worker): runs Python (Pyodide) with numpy, scipy and the JohnDOE core.
   Keeping the calculations here keeps the page responsive.
   Pyodide >= 314 only supports module workers: the page creates this worker with
   new Worker("worker.js", { type: "module" }). */
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const PY_FILES = [
  "johndoe/__init__.py", "johndoe/core/__init__.py",
  "johndoe/core/analysis.py", "johndoe/core/designs.py", "johndoe/core/models.py",
  "johndoe/core/optimize.py", "johndoe/core/project.py", "johndoe/core/report.py",
  "webgraphs.py", "webapi.py",
];
// Optional files: if the host does not serve them (e.g. GitHub Pages without
// .nojekyll drops files whose name starts with "_"), an empty file is used.
const OPTIONAL = new Set(["johndoe/__init__.py", "johndoe/core/__init__.py"]);

let api = null;
let base = new URL("./", self.location.href).href;

async function init(version) {
  try {
    postMessage({ status: "loading_python" });
    const py = await loadPyodide({ indexURL: PYODIDE_URL });
    postMessage({ status: "loading_scipy" });
    await py.loadPackage(["numpy", "scipy"]);
    postMessage({ status: "loading_jd" });
    py.FS.mkdirTree("/home/pyodide/jd/johndoe/core");
    const texts = await Promise.all(PY_FILES.map(async (f) => {
      const r = await fetch(`${base}py/${f}?v=${version}`);
      if (!r.ok) {
        if (OPTIONAL.has(f)) return "";
        throw new Error(`cannot load py/${f} (${r.status})`);
      }
      return r.text();
    }));
    PY_FILES.forEach((f, i) => py.FS.writeFile(`/home/pyodide/jd/${f}`, texts[i]));
    py.runPython(`
import sys
sys.path.insert(0, "/home/pyodide/jd")
import webapi
`);
    api = py.globals.get("webapi").api;
    postMessage({ status: "ready" });
  } catch (err) {
    postMessage({ status: "failed", error: String((err && err.message) || err) });
  }
}

self.onmessage = (e) => {
  const msg = e.data;
  if (msg.init) {
    if (msg.base) base = msg.base;
    init(msg.version || "1");
    return;
  }
  const { id, cmd, payload } = msg;
  if (!api) { postMessage({ id, result: JSON.stringify({ error: "Python is not ready" }) }); return; }
  try {
    const out = api(cmd, JSON.stringify(payload));
    postMessage({ id, result: out });
  } catch (err) {
    postMessage({ id, result: JSON.stringify({ error: String((err && err.message) || err) }) });
  }
};
