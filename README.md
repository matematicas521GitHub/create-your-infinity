# Create Your Infinity (`v3.3.1-audit`)

**A unified, notebook-native, vectorized framework for the reproducible, interactive exploration of escape-time, root-finding, and chaotic dynamical fractals.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25025360.svg)](https://doi.org/10.5281/zenodo.25025360)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![ORCID](https://img.shields.io/badge/ORCID-0000--0002--5132--2769-A6CE39.svg)](https://orcid.org/0000-0002-5132-2769)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/matematicas521GitHub/create-your-infinity/blob/main/notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb)

Companion software for the manuscript *"Un marco vectorizado unificado para la exploración interactiva y reproducible de fractales de tiempo de escape, búsqueda de raíces y dinámica caótica"* (*A Unified Vectorized Framework for Reproducible Interactive Exploration of Escape-Time, Root-Finding, and Chaotic Dynamical Fractals in Computational Notebooks*), submitted to the *Revista de la Academia Colombiana de Ciencias Exactas, Físicas y Naturales* (RACCEFYN).

**Contents:** [Overview](#overview) · [Key results](#key-results) · [Scope and limitations](#scope-and-limitations) · [Repository structure](#repository-structure) · [Quickstart](#quickstart) · [Reproducibility & FAIR](#reproducibility-and-fair-compliance) · [How to cite](#how-to-cite)

---

## Overview

**Create Your Infinity** brings **19 fractals across three computational complexity classes** into a single vectorized NumPy engine (`f33_core.py`). An interactive `ipywidgets` interface (`f33_ui.py`) and a gallery renderer (`f33_galeria.py`) sit on top of it, all inside a self-contained Jupyter/Colab notebook.

The project is positioned as a **reproducible methodology**, not as algorithmic novelty. Active-set compaction is a known technique; what this framework contributes is unified instrumentation where **numerical fidelity**, **spatial resolution**, and **algorithmic efficiency** are observed simultaneously. In that sense, the notebook operates as a *metrological instrument* for computational dynamics rather than merely an image renderer.

| Complexity class | Covered systems & numerical mechanisms |
| :--- | :--- |
| **1. Escape-time** | Compact active-set iteration for Mandelbrot, Julia, Burning Ship, Tricorn, Celtic, Buffalo, Multibrot, and Phoenix. |
| **2. Root-finding** | Basins of attraction and critical-orbit dynamics: Newton, Halley, Nova, and Magnet 1. |
| **3. Chaotic density and IFS** | Trajectory histograms and contractive affine systems, with warm start where applicable: Lyapunov, Clifford, De Jong, Tinkerbell, Popcorn, Barnsley fern, and Sierpiński. |

---

## Key results

Every benchmark uses **$N = 50$ runs** per configuration at $800 \times 560$ pixels, reporting medians, 95% bootstrap confidence intervals, and per-family Mann–Whitney $U$ tests (Holm-corrected). Following the companion manuscript, we report **three separate contrasts** rather than a single aggregate, as each answers a distinct methodological question.

| Component | Key empirical finding |
| :--- | :--- |
| **Compact active-set kernel** (12 families) | **×3.79** median speedup over full-plane evaluation (arithmetic mean ×3.70, ratio of sums ×3.16). A constant-factor gain, not an asymptotic one. |
| **Warm start** (3 strange attractors) | **×1.16** median speedup from reducing the sample budget from 180k to 150k points. Warm start is *structurally* equivalent to cold start, not statistically indistinguishable (see Table S5 of the supplement). |
| **Precision ablation** (`float32` vs. `float64`, Lyapunov) | **×1.83** speedup from reduced memory traffic. Use `float32` for interactive visualization and `float64` for quantitative work. |
| **Survivor workload** ($\mathcal{W}_s = \sum_k \lvert A_k \rvert$) | Predicts wall-clock runtime better than the nominal $W H k_{\max}$ bound (pooled $R^2 = 0.96$ vs. $0.58$). |
| **Numerical fidelity protocol** | Compact and full-plane kernels are bit-identical under four explicit hypotheses (H1)–(H4), verified on the reference platform. The protocol uncovered a *survivor-state defect* invisible to visual inspection. |
| **Adaptive compaction pilot** | **×1.25** (standard Mandelbrot view) and **×1.34** (deep zoom) with bit-exact output; **×0.78** on the Newton negative control. Kept **opt-in** pending full-suite validation. |
| **Box-counting dimension** (Julia sets) | Estimator bias of $+0.024$ and leave-one-scale-out sensitivity of $0.0025\text{–}0.0035$ in the Ruelle regime. At $4096 \times 4096$, the estimator cannot resolve Ruelle's small-$\lvert c \rvert$ expansion (a constructive negative result). |
| **Lucas-parity benchmark** | Asymptotically superior, though not faster in wall-clock time for single coefficients in CPython. For full triangles, vectorized Pascal DP overtakes the Lucas bitmap beyond $n \approx 2048$. |

---

## Scope and limitations

- **Platform-specific bit-exactness:** Verified on Intel Xeon with NumPy `2.1.3` and Python `3.12.16`. Bit-exact equivalence must be re-verified on other NumPy builds, as SVML or AVX-512 dispatch can alter hypothesis (H1).
- **Complementary to JIT/GPU backends:** A Numba full-plane baseline outperforms the pure-NumPy active-set kernel by ~2.7–2.8×; this framework prioritizes zero-compiler portability and metrological auditability.
- **Floating-point zoom floor:** Maximum deep-zoom magnification is bounded by IEEE-754 `float64` precision.
- **Pilot validation scope:** The adaptive compaction policy has been validated across three representative scenes only.

---

## Repository structure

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
├── verification/                        # Frozen statistical outputs (JSON/CSV/logs) behind manuscript tables
├── figs/                                # Publication figures (300 dpi PNG)
├── CITATION.cff                         # Machine-readable citation metadata
├── .zenodo.json                         # Zenodo archive metadata
├── requirements.txt                     # Pinned Python dependencies
└── LICENSE                              # MIT License
```

## Quickstart
### 1. Google Colab (zero installation)
Click the Open in Colab badge at the top of this page, or open Google Colab and select File → Open notebook → GitHub, entering matematicas521GitHub/create-your-infinity.

### 2. Local installation (Python ≥ 3.10)
```bash
git clone [https://github.com/matematicas521GitHub/create-your-infinity.git](https://github.com/matematicas521GitHub/create-your-infinity.git)
cd create-your-infinity
pip install -r requirements.txt
jupyter lab notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb
```

The reference environment is Python 3.12.16, NumPy 2.1.3, and Matplotlib 3.9.2 on Linux x86-64, single-threaded (OMP_NUM_THREADS=1).

### 3. Validation suites
Run the entire validation suite at once via pytest:

```bash
pytest -v
python tests/test_presets.py       # Applies every UI preset and mounts the check sheet
python tests/test_render.py        # Checks the render pipeline
python tests/test_candidatos.py    # Tests candidate fractals
python tests/test_notebook_e2e.py  # Runs the notebook end to end
python tests/test_ui.py            # Tests the legacy v3.2 UI
python tests/test_ui_33.py         # Tests the v3.3 UI
```

## Reproducibility and FAIR compliance

The repository follows the FAIR principles for research software.

- **Frozen verification data.** `verification/` archives the JSON, CSV, and log files behind every statistical claim: benchmark statistics, decay fits, warm-start metrics (`warmstart_metrics.json`, `warmstart_seeds.json`), the fidelity stress suite (`stress_h1.json`, seed 2024), the sensitivity analyses (`experiments_v4_a.json`), the Lucas IQR timings, and the adaptive compaction pilot.
- **Deterministic seeds.** All stochastic routines (auto-framing clouds, IFS point clouds) use fixed, documented seeds (for example `seed=7`, `seed=3`, `seed=5`).
- **Bit-exact protocol.** `experiments/pilot_alg3.py` reproduces the adaptive compaction pilot (`m_min=1`, `m_max=10`, `ρ_min=0.95`) and checks bit-exactness against the published reference kernel.
- **Figure regeneration.** Experiment scripts write temporary outputs to `tmp/`, and publication figures are rebuilt into `figs/` with `experiments/paper_figs.py`.
- **Roadmap.** A PyPI package with pinned dependencies, a container image for bit-for-bit figure regeneration, and CI on GitHub Actions (the `pytest` suite is ready) are planned and not yet released.

## How to cite

If you use this software, please cite both the software archive and the companion manuscript. Machine-readable metadata is in `CITATION.cff` and `.zenodo.json`.

```bibtex
@software{hernandez_gomez_2026_create_your_infinity,
  author    = {Hernández-Gómez, Fernando José},
  title     = {{Create Your Infinity: A Unified Vectorized Framework for Reproducible Interactive Exploration of Escape-Time, Root-Finding, and Chaotic Dynamical Fractals in Computational Notebooks}},
  version   = {3.3.1-audit},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25025360},
  url       = {[https://github.com/matematicas521GitHub/create-your-infinity](https://github.com/matematicas521GitHub/create-your-infinity)}
}

@article{hernandez_gomez_2026_raccefyn,
  author  = {Hernández-Gómez, Fernando José},
  title   = {Un marco vectorizado unificado para la exploración interactiva y reproducible de fractales de tiempo de escape, búsqueda de raíces y dinámica caótica},
  journal = {Revista de la Academia Colombiana de Ciencias Exactas, Físicas y Naturales},
  year    = {2026},
  note    = {Submitted}
}
```

## Contact

**Fernando José Hernández-Gómez**
Keiser University Latin American Campus (KULAC–San Marcos) and Universidad Nacional Autónoma de Nicaragua, Managua (UNAN–Managua)
Email: matematicas527@gmail.com · ORCID: [0000-0002-5132-2769](https://orcid.org/0000-0002-5132-2769)

## License

Released under the MIT License. See [LICENSE](LICENSE) for details.
