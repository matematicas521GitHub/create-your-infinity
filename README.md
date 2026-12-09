# Create Your Infinity (v3.3-audit)

**A unified, notebook-native, vectorized framework for the reproducible, interactive exploration of escape-time, root-finding, and chaotic dynamical fractals.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/matematicas521GitHub/create-your-infinity/blob/main/notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb)

Companion software for the manuscript *"Un marco vectorizado unificado para la exploración interactiva y reproducible de fractales de tiempo de escape, búsqueda de raíces y dinámica caótica"* (*A Unified Vectorized Framework for Reproducible Interactive Exploration of Escape-Time, Root-Finding, and Chaotic Dynamical Fractals in Computational Notebooks*), submitted to the *Revista de la Academia Colombiana de Ciencias Exactas, Físicas y Naturales* (RACCEFYN).

## Overview

Create Your Infinity brings **19 fractals from three complexity classes** into a single vectorized NumPy engine (`f33_core.py`). An interactive `ipywidgets` interface (`f33_ui.py`) and a gallery renderer (`f33_galeria.py`) sit on top of it, all inside one self-contained Jupyter/Colab notebook.

The project is positioned as a **reproducible methodology**, not as algorithmic novelty. Active-set compaction is a known technique; what the framework adds is that numerical fidelity, spatial resolution, and algorithmic efficiency can all be observed under the same instrumentation. In that sense the notebook works as a small *metrological instrument* for computational dynamics, and not only as a renderer.

| Complexity class | What it covers |
| :--- | :--- |
| **1. Escape-time** | Compact active-set iteration for Mandelbrot, Julia, Burning Ship, Tricorn, Celtic, Buffalo, Multibrot, and Phoenix. |
| **2. Root-finding** | Basins of attraction and critical-orbit dynamics: Newton, Halley, Nova, and Magnet 1. |
| **3. Chaotic density and IFS** | Trajectory histograms and contractive affine systems, with warm start where it applies: Lyapunov, Clifford, De Jong, Tinkerbell, Popcorn, Barnsley fern, and Sierpiński. |

## Key results

Every benchmark uses **N = 50 runs** per configuration at 800 × 560 pixels, with medians, 95% bootstrap confidence intervals, and per-family Mann–Whitney *U* tests (Holm-corrected). As in the manuscript, we report **three separate contrasts** rather than one aggregate, because they answer different questions.

| Component | Finding |
| :--- | :--- |
| **Compact active-set kernel** (12 families) | **×3.79** median speedup over full-plane evaluation (arithmetic mean ×3.70, ratio of sums ×3.16). A constant-factor gain, not an asymptotic one. |
| **Warm start** (3 strange attractors) | **×1.16** median speedup from reducing the sample budget from 180k to 150k points. The warm start is *structurally* equivalent to the cold start, not statistically indistinguishable (see Table S5 of the supplement). |
| **Precision ablation** (float32 vs. float64, Lyapunov) | **×1.83** speedup from lower memory traffic. Float32 suits visualization; use float64 for quantitative work. |
| **Survivor workload** ($\mathcal{W}_s = \sum_k \lvert A_k \rvert$) | Predicts runtime better than the nominal $WHk_{\max}$ (pooled $R^2 = 0.96$ vs. $0.58$). |
| **Numerical fidelity protocol** | Compact and full-plane kernels are bit-identical under four explicit hypotheses (H1)–(H4), verified on one platform. The protocol exposed a *survivor-state defect* that visual inspection could not see. |
| **Adaptive compaction pilot** | ×1.25 (standard Mandelbrot view) and ×1.34 (deep zoom) with bit-exact output; ×0.78 on the Newton negative control. It stays **opt-in** until full-suite validation is done. |
| **Box-counting dimension** (Julia sets) | Estimator bias of +0.024 and leave-one-scale-out sensitivity of 0.0025–0.0035 in the Ruelle regime. At 4096² the estimator cannot discriminate Ruelle's small-$\lvert c \rvert$ expansion (a constructive negative result). |
| **Lucas-parity benchmark** | Asymptotically superior, but not faster in wall-clock terms for single coefficients in CPython. For full triangles, vectorized Pascal DP overtakes the Lucas bitmap beyond n ≈ 2048 in our implementation. |

## Scope and limitations

- Bit-exactness is **platform-specific**. It was verified on Intel Xeon with NumPy 2.1.3 and Python 3.12.16, and must be re-verified on any other NumPy build (SVML or AVX-512 dispatch may change hypothesis H1).
- GPU renderers and JIT-compiled kernels are faster. A Numba full-plane baseline beats our NumPy active-set kernel by about 2.7–2.8×, so the framework is complementary to them, not a replacement.
- Zoom depth is limited by float64 precision.
- The adaptive compaction policy has been validated on three scenes only.

## Repository structure

```text
├── f33_core.py                          # Engine v3.3: 19 fractals, active-set kernels, warm start
├── f33_ui.py                            # Interactive ipywidgets UI
├── f33_galeria.py                       # 19-fractal gallery renderer
├── fractals_core.py / fractals_ui.py    # Legacy v3.2 engine (kept for v3.2 vs. v3.3 benchmarks)
├── notebooks/
│   ├── CREATE_YOUR_INFINITY_3.3_MathFest.ipynb   # Ready-to-run Colab/Jupyter notebook
│   └── create_your_infinity_3.3.py               # Cell-by-cell Python source
├── tests/                               # Automated validation suites
├── experiments/                         # Benchmark, audit, decay, box-counting, Lucas, and pilot scripts
├── verification/                        # Frozen statistical outputs (JSON/CSV/logs) behind the manuscript tables
├── figs/                                # Publication figures (300 dpi PNG)
└── tmp/                                 # Scratch directory created during experiment runs
```

## Quickstart

### 1. Google Colab (no installation)

Click the **Open in Colab** badge above, or use *File → Open notebook → GitHub* and enter `matematicas521GitHub/create-your-infinity`.

### 2. Local installation (Python ≥ 3.10)

```bash
git clone https://github.com/matematicas521GitHub/create-your-infinity.git
cd create-your-infinity
pip install -r requirements.txt
jupyter lab notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb
```

The reference environment is Python 3.12.16, NumPy 2.1.3, and Matplotlib 3.9.2 on Linux x86-64, single-threaded (`OMP_NUM_THREADS=1`).

### 3. Validation suites

```bash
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
  version   = {3.3-audit},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.XXXXXXX},
  url       = {https://github.com/matematicas521GitHub/create-your-infinity}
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
