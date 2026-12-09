# CREATE YOUR INFINITY (software 3.3)

**A unified, notebook-native vectorized framework for reproducible interactive exploration of escape-time, root-finding, and chaotic dynamical fractals in computational notebooks.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX) <!-- [PENDING: replace XXXXXXX with the Zenodo DOI minted for release v3.3-audit] -->
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Companion software of the manuscript *"Marco vectorizado unificado para la exploración interactiva y reproducible de fractales escape-time, de búsqueda de raíces y de dinámicas caóticas en cuadernos computacionales"* (submitted to the Revista de la Academia Colombiana de Ciencias Exactas, Físicas y Naturales — RACCEFYN).

## What it is

Nineteen fractals across three complexity classes — escape-time, root-finding/rational, and chaotic density/IFS — integrated in a **single vectorized NumPy engine** (`f33_core.py`) with an interactive **ipywidgets UI** (`f33_ui.py`) and a **gallery renderer** (`f33_galeria.py`), packaged as a self-contained Jupyter/Colab notebook.

Key engineering results (all measured over **N = 50 runs** per configuration at 800×560, with medians, 95% CI, and Mann–Whitney *U* per-family tests):

| Component | Result |
|---|---|
| Compact active-set kernel | Aggregate speedup **×1.83** (median ×2.24) over the full-plane reference |
| Survivor workload `W_s = Σ_k |A_k|` | Predicts runtime better than the nominal `W·H·k_max` (R² = 0.96 pooled) |
| Warm start (strange attractors) | 180k → 150k samples at validated structural equivalence |
| Numerical-fidelity protocol | **Bit-exact** equivalence (compact vs. full-plane kernel, 12 families, under hypothesis H1); caught a visually-invisible *survivor-state defect* |
| Adaptive compaction (Algorithm 3 pilot) | ×1.25 (standard Mandelbrot) and ×1.34 (deep view), bit-exact; compaction events 300 → 32 |
| Box-counting (Julia sets) | Estimator bias +0.024, resolution ±0.002; cannot discriminate Ruelle's small-|c| expansion at 4096² (constructive negative) |
| Lucas-parity benchmark (bitwise) | Asymptotically superior, not wall-clock-superior in CPython |

## Repository layout

```
├── f33_core.py                    # engine v3.3: 19 fractals, active-set kernels, warm start
├── f33_ui.py                      # interactive ipywidgets UI
├── f33_galeria.py                 # 19-fractal gallery renderer
├── fractals_core.py / fractals_ui.py   # legacy v3.2 engine (kept for the v3.2-vs-v3.3 benchmark)
├── notebooks/
│   ├── CREATE_YOUR_INFINITY_3.3_MathFest.ipynb   # open directly in Colab/Jupyter
│   └── create_your_infinity_3.3.py               # cell-by-cell source of the same notebook
├── tests/                         # 6 runnable validation suites (scripts)
├── experiments/                   # benchmark, audit, decay, box-counting, Lucas, fidelity, pilot scripts
├── verification/                  # frozen statistical outputs (JSON) backing every table of the manuscript
├── figs/                          # publication figures (300 dpi PNG)
└── tmp/                           # scratch directory used by experiments
```

## Quickstart

**Google Colab (zero install):**
`File → Open notebook → GitHub → mathfest/create-your-infinity → notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb`
(or https://colab.research.google.com/github/mathfest/create-your-infinity/blob/main/notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb)

**Local (Python ≥ 3.10):**
```bash
pip install -r requirements.txt
jupyter lab notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb
```

**Run the validation suites (each is a runnable script):**
```bash
python tests/test_presets.py       # applies every UI preset and mounts the check sheet
python tests/test_render.py        # render pipeline sanity
python tests/test_candidatos.py    # candidate fractals
python tests/test_notebook_e2e.py  # notebook end-to-end
python tests/test_ui.py            # legacy UI
python tests/test_ui_33.py         # v3.3 UI
```

## Reproducibility

- All benchmark timings: N = 50 runs per configuration, medians and 95% CI (t-distribution), Mann–Whitney *U* with Holm correction for per-family tests.
- Random seeds are fixed and documented in the code (auto-framing clouds, IFS point clouds: `seed=7`, `seed=3`, `seed=5`, ...).
- `verification/` contains the frozen JSON files behind every statistical claim (benchmark stats, decay fit, warm-start metrics, fidelity results, Lucas IQR, Algorithm 3 pilot).
- `experiments/pilot_alg3.py` re-runs the Algorithm 3 pilot (m_min=1, m_max=10, ρ_min=0.95) and verifies bit-exactness of the adaptive kernel against the published kernel.
- Experiment scripts write outputs under `tmp/` (scratch); experiment figures are reproduced with `experiments/paper_figs.py` into `figs/`.

## Citation

Cite this software via `CITATION.cff` (or the Zenodo DOI above once minted). A BibTeX block and the preferred manuscript citation are included there.

## Contact

Fernando José Hernández-Gómez — Keiser University Latin American Campus (KULAC–San Marcos); Universidad Nacional Autónoma de Nicaragua, Managua (UNAN–Managua) — matematicas527@gmail.com — ORCID 0000-0002-5132-2769

## License

Released under the [MIT License](LICENSE).
