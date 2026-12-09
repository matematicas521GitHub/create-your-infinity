```markdown
# CREATE YOUR INFINITY (software 3.3)

**A unified, notebook-native vectorized framework for reproducible interactive exploration of escape-time, root-finding, and chaotic dynamical fractals in computational notebooks.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/matematicas521GitHub/create-your-infinity/blob/main/notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb)

Companion software of the manuscript *"Un marco vectorizado unificado para la exploración interactiva y reproducible de fractales de tiempo de escape, búsqueda de raíces y dinámica caótica"* (submitted to the *Revista de la Academia Colombiana de Ciencias Exactas, Físicas y Naturales* — RACCEFYN).

## What it is

Nineteen fractals across three complexity classes — escape-time, root-finding/rational, and chaotic density/IFS — are integrated into a **single vectorized NumPy engine** (`f33_core.py`). The repository bundles an interactive **ipywidgets UI** (`f33_ui.py`) and a **gallery renderer** (`f33_galeria.py`) inside a self-contained Jupyter/Colab notebook.

Beyond rendering, this framework acts as a **metrological instrument** for computational dynamics: it makes numerical fidelity, spatial resolution, and algorithmic efficiency simultaneously observable under identical instrumentation.

## Key engineering results

All benchmarks are measured over **N = 50 runs** per configuration at 800×560, reporting medians, 95% confidence intervals, and Mann–Whitney *U* tests per family. Consistent with the manuscript, we report **three isolated contrasts** rather than a single heterogeneous aggregate:

| Component | Result |
|---|---|
| **Compact active-set kernel** (12 families) | Median speedup **×3.79** over the full-plane reference (arithmetic mean ×3.70, ratio of sums ×3.16). |
| **Warm start** (strange attractors) | Median speedup **×1.16** by reducing the sample budget from 180k to 150k at validated structural equivalence. |
| **float32 vs. float64** (Lyapunov kernel) | **×1.83** memory-bandwidth gain, with orbit divergence cost explicitly quantified. |
| **Survivor workload** `W_s = Σ_k \|A_k\|` | Predicts runtime better than nominal `W·H·k_max` (pooled R² = 0.96 vs. 0.58; a constant factor, not asymptotic). |
| **Numerical fidelity** | **Bit-exact** equivalence (compact vs. full-plane) under explicit hypotheses (H1)–(H4). The protocol caught a visually invisible *survivor-state defect*. |
| **Adaptive compaction** (Algorithm 3 pilot) | ×1.25 (standard Mandelbrot) and ×1.34 (deep view), preserving bit-exactness. |
| **Box-counting** (Julia sets) | Estimator bias **+0.024**, LOSO resolution **±0.0025–0.0035**. At 4096², it cannot discriminate Ruelle's small-\|c\| expansion (a constructive negative result). |
| **Lucas parity** | Asymptotically superior, though not wall-clock-superior for single coefficients in CPython. |

## Repository layout

```text
├── f33_core.py                          # Engine v3.3: 19 fractals, active-set kernels, warm start
├── f33_ui.py                            # Interactive ipywidgets UI
├── f33_galeria.py                       # 19-fractal gallery renderer
├── fractals_core.py / fractals_ui.py    # Legacy v3.2 engine (kept for v3.2 vs. v3.3 benchmarks)
├── notebooks/
│   ├── CREATE_YOUR_INFINITY_3.3_MathFest.ipynb   # Open directly in Colab/Jupyter
│   └── create_your_infinity_3.3.py               # Cell-by-cell Python source
├── tests/                               # Validation suites
├── experiments/                         # Benchmark, audit, decay, box-counting, Lucas, and pilot scripts
├── verification/                        # Frozen statistical outputs (JSON/CSV/logs) backing every manuscript table
├── figs/                                # Publication figures (300 dpi PNG)
└── tmp/                                 # Scratch directory generated locally during experiment runs

```

## Quickstart

**Google Colab (zero install):**

Click the **Open in Colab** badge at the top of this page, or open the notebook via `File → Open notebook → GitHub → matematicas521GitHub/create-your-infinity`.

**Local installation (Python ≥ 3.10):**

```bash
git clone [https://github.com/matematicas521GitHub/create-your-infinity.git](https://github.com/matematicas521GitHub/create-your-infinity.git)
cd create-your-infinity
pip install -r requirements.txt
jupyter lab notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb

```

**Run the validation suites:**

```bash
python tests/test_presets.py       # Applies every UI preset and mounts the check sheet
python tests/test_render.py        # Render pipeline sanity
python tests/test_candidatos.py    # Candidate fractals
python tests/test_notebook_e2e.py  # Notebook end-to-end
python tests/test_ui.py            # Legacy UI
python tests/test_ui_33.py         # v3.3 UI

```

## Reproducibility & FAIR compliance

This repository follows the FAIR principles for scientific software:

* **Frozen data:** The `verification/` directory archives the exact JSON, CSV, and log artifacts supporting every statistical claim in the manuscript (benchmark stats, decay fits, warm-start metrics, fidelity checks, Lucas IQR, and the Algorithm 3 pilot).
* **Deterministic seeds:** All random seeds (auto-framing clouds, IFS point clouds) are fixed and documented in the codebase (`seed=7`, `seed=3`, `seed=5`, etc.).
* **Bit-exact protocol:** `experiments/pilot_alg3.py` reproduces the Algorithm 3 pilot (`m_min=1, m_max=10, ρ_min=0.95`) and verifies bit-exactness against the published kernel.
* **Regeneration:** Experiment scripts output artifacts under `tmp/`, and publication figures are regenerated into `figs/` via `experiments/paper_figs.py`.

## How to cite

If you use this software in your research, please cite both the companion manuscript and the software archive. Machine-readable citation metadata is provided in `CITATION.cff` and `.zenodo.json`.

Once minted, the permanent DOI for the `v3.3-audit` snapshot will be `10.5281/zenodo.XXXXXXX`.

## Contact

**Fernando José Hernández-Gómez**

Keiser University Latin American Campus (KULAC–San Marcos) & Universidad Nacional Autónoma de Nicaragua, Managua (UNAN–Managua)

Email: `matematicas527@gmail.com` | ORCID: [0000-0002-5132-2769](https://orcid.org/0000-0002-5132-2769)

## License

This project is licensed under the MIT License — see the LICENSE file for details.

```

### Pasos para aplicar el cambio en GitHub
1. Haz clic en el ícono del lápiz (**Edit this file**) en la esquina superior derecha de [README.md](https://github.com/matematicas521GitHub/create-your-infinity/tree/main).
2. Selecciona todo el contenido (`Ctrl + A`), pégalo y revisa la pestaña **Preview** para confirmar que no quede ningún texto sobrante al final.
3. Haz clic en **Commit changes...** con el mensaje: `docs: clean final README with Colab badge and isolated contrasts`.

<ElicitationsGroup message="¿Cómo quieres continuar con la publicación científica del repositorio?">
  <Elicitation label="Auditar CITATION.cff y .zenodo.json antes de acuñar el DOI" query="Revisa y actualiza CITATION.cff y .zenodo.json en matematicas521GitHub/create-your-infinity para asegurar que coincidan con el README.md y el release v3.3-audit."/>
  <Elicitation label="Redactar las notas del Release v3.3-audit en GitHub" query="Redacta el título y las notas de lanzamiento listas para publicar el Release v3.3-audit en matematicas521GitHub/create-your-infinity."/>
</ElicitationsGroup>

```
