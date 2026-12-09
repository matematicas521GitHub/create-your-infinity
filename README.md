```markdown
# Create Your Infinity (v3.3-audit)

**A unified, notebook-native vectorized framework for reproducible interactive exploration of escape-time, root-finding, and chaotic dynamical fractals.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/matematicas521GitHub/create-your-infinity/blob/main/notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb)

Companion software for the manuscript *"Un marco vectorizado unificado para la exploración interactiva y reproducible de fractales de tiempo de escape, búsqueda de raíces y dinámica caótica"* (submitted to the *Revista de la Academia Colombiana de Ciencias Exactas, Físicas y Naturales* — RACCEFYN).

## Overview

Nineteen fractals across three complexity classes — **escape-time**, **root-finding/rational**, and **chaotic density/IFS** — are integrated into a single vectorized NumPy engine (`f33_core.py`). The repository bundles an interactive **ipywidgets UI** (`f33_ui.py`) and a **gallery renderer** (`f33_galeria.py`) inside a self-contained Jupyter/Colab notebook.

Beyond visual rendering, this framework operates as a **metrological instrument** for computational dynamics: it makes numerical fidelity, spatial resolution, and algorithmic efficiency simultaneously observable under identical instrumentation.

## Key Engineering Results

All benchmarks are evaluated over **$N = 50$ runs** per configuration at $800 \times 560$ resolution, reporting medians, 95% confidence intervals, and Mann–Whitney *U* tests per family. Consistent with the manuscript, we report **three isolated contrasts** rather than a single heterogeneous aggregate:

| Component | Benchmark & Analytical Finding |
| :--- | :--- |
| **Compact active-set kernel** (12 families) | **×3.79** median speedup over full-plane evaluation (arithmetic mean ×3.70, ratio of sums ×3.16). |
| **Warm-start strategy** (strange attractors) | **×1.16** median speedup by reducing the sample budget from 180k to 150k under validated structural equivalence. |
| **Precision ablation** (`float32` vs. `float64`) | **×1.83** memory-bandwidth speedup on the Lyapunov kernel, with orbit divergence cost explicitly quantified. |
| **Survivor workload** ($W_s = \sum_k \lvert A_k \rvert$) | Predicts runtime substantially better than nominal $W \cdot H \cdot k_{\max}$ (pooled $R^2 = 0.96$ vs. $0.58$; constant-factor gain). |
| **Numerical fidelity protocol** | Proves **bit-exact** equivalence (compact vs. full-plane) under explicit hypotheses (H1)–(H4), catching a visually imperceptible *survivor-state defect*. |
| **Adaptive compaction** (Algorithm 3 pilot) | Achieves **×1.25** (standard Mandelbrot) and **×1.34** (deep zoom) speedups while preserving bit-exactness. |
| **Box-counting dimension** (Julia sets) | Estimator bias **+0.024**, LOSO resolution **±0.0025–0.0035**. At $4096^2$, it cannot discriminate Ruelle's small-$\lvert c \rvert$ expansion (constructive negative result). |
| **Lucas-parity benchmark** | Asymptotically superior, though not wall-clock-superior for single coefficients in CPython. |

## Repository Structure

```text
├── f33_core.py                          # Engine v3.3: 19 fractals, active-set kernels, warm start
├── f33_ui.py                            # Interactive ipywidgets UI
├── f33_galeria.py                       # 19-fractal gallery renderer
├── fractals_core.py / fractals_ui.py    # Legacy v3.2 engine (retained for v3.2 vs. v3.3 benchmarks)
├── notebooks/
│   ├── CREATE_YOUR_INFINITY_3.3_MathFest.ipynb   # Ready-to-run Colab/Jupyter notebook
│   └── create_your_infinity_3.3.py               # Cell-by-cell Python source
├── tests/                               # Automated validation suites
├── experiments/                         # Benchmark, audit, decay, box-counting, Lucas, and pilot scripts
├── verification/                        # Frozen statistical outputs (JSON/CSV/logs) backing manuscript tables
├── figs/                                # Publication figures (300 dpi PNG)
└── tmp/                                 # Local scratch directory generated during experiment runs

```

## Quickstart

### 1. Google Colab (Zero Install)

Click the **Open in Colab** badge at the top of this page, or open the notebook directly via:

`File → Open notebook → GitHub → matematicas521GitHub/create-your-infinity`

### 2. Local Installation (Python ≥ 3.10)

```bash
git clone [https://github.com/matematicas521GitHub/create-your-infinity.git](https://github.com/matematicas521GitHub/create-your-infinity.git)
cd create-your-infinity
pip install -r requirements.txt
jupyter lab notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb

```

### 3. Validation Suites

```bash
python tests/test_presets.py       # Applies every UI preset and mounts the check sheet
python tests/test_render.py        # Verifies render pipeline sanity
python tests/test_candidatos.py    # Tests candidate fractals
python tests/test_notebook_e2e.py  # Runs end-to-end notebook execution
python tests/test_ui.py            # Tests legacy v3.2 UI
python tests/test_ui_33.py         # Tests v3.3 UI

```

## Reproducibility & FAIR Compliance

This repository adheres to the FAIR principles for research software:

* **Frozen verification data:** The `verification/` directory archives the exact JSON, CSV, and log artifacts supporting every statistical claim in the manuscript (benchmark statistics, decay fits, warm-start metrics, fidelity checks, Lucas IQR, and the Algorithm 3 pilot).
* **Deterministic seeds:** All stochastic routines (auto-framing clouds, IFS point clouds) use fixed, documented random seeds (`seed=7`, `seed=3`, `seed=5`, etc.).
* **Bit-exact protocol:** `experiments/pilot_alg3.py` reproduces the Algorithm 3 pilot (`m_min=1`, `m_max=10`, `ρ_min=0.95`) and verifies bit-exactness against the published reference kernel.
* **Figure regeneration:** Experiment scripts write temporary outputs to `tmp/`, and all publication figures are regenerated into `figs/` via `experiments/paper_figs.py`.

## How to Cite

If you use this software in your research, please cite both the software archive and the companion manuscript. Machine-readable metadata is available in `CITATION.cff` and `.zenodo.json`.

```bibtex
@software{hernandez_gomez_2026_create_your_infinity,
  author       = {Hernández-Gómez, Fernando José},
  title        = {{Create Your Infinity: A Unified Vectorized Framework for Reproducible Interactive Exploration of Escape-Time, Root-Finding, and Chaotic Dynamical Fractals in Computational Notebooks}},
  version      = {3.3-audit},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.XXXXXXX},
  url          = {[https://github.com/matematicas521GitHub/create-your-infinity](https://github.com/matematicas521GitHub/create-your-infinity)}
}

@article{hernandez_gomez_2026_raccefyn,
  author       = {Hernández-Gómez, Fernando José},
  title        = {Un marco vectorizado unificado para la exploración interactiva y reproducible de fractales de tiempo de escape, búsqueda de raíces y dinámica caótica},
  journal      = {Revista de la Academia Colombiana de Ciencias Exactas, Físicas y Naturales},
  year         = {2026},
  note         = {Submitted}
}

```

## Contact

**Fernando José Hernández-Gómez**

Keiser University Latin American Campus (KULAC–San Marcos) & Universidad Nacional Autónoma de Nicaragua, Managua (UNAN–Managua)

Email: `matematicas527@gmail.com` | ORCID: [0000-0002-5132-2769](https://orcid.org/0000-0002-5132-2769)

## License

This project is released under the MIT License. See the LICENSE file for full details.

```

### Mejoras clave aplicadas respecto a tu borrador anterior:
1. **Sincronización de versión:** El título principal ahora refleja `Create Your Infinity (v3.3-audit)` para coincidir exactamente con el campo `version: "3.3-audit"` de `CITATION.cff`.
2. **Integridad de la tabla en GitHub:** Se reemplazó el bloque `\begin{align*}` multilínea y las barras `|` sin escapar (`\|A_k\|`, `\|c\|`) por `\lvert A_k \rvert` y `\lvert c \rvert`, evitando que el parser de GitHub rompa las columnas.
3. **Bloque BibTeX listo para usar:** Se añadieron las entradas `@software` y `@article` debajo de *How to Cite* para que cualquier investigador copie la cita en un clic.

```
