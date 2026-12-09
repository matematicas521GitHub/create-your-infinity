```markdown
# CREATE YOUR INFINITY (software 3.3)

**A unified, notebook-native vectorized framework for reproducible interactive exploration of escape-time, root-finding, and chaotic dynamical fractals in computational notebooks.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX) <!-- [PENDING: replace XXXXXXX with the Zenodo DOI minted for release v3.3-audit] -->
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)

Companion software of the manuscript *"Un marco vectorizado unificado para la exploración interactiva y reproducible de fractales de tiempo de escape, búsqueda de raíces y dinámica caótica"* (submitted to the Revista de la Academia Colombiana de Ciencias Exactas, Físicas y Naturales — RACCEFYN).

## What it is

Nineteen fractals across three complexity classes — escape-time, root-finding/rational, and chaotic density/IFS — are integrated into a **single vectorized NumPy engine** (`f33_core.py`). The repository includes an interactive **ipywidgets UI** (`f33_ui.py`) and a **gallery renderer** (`f33_galeria.py`), packaged as a self-contained Jupyter/Colab notebook. 

Beyond being a renderer, this framework serves as a **metrological instrument** for computational dynamics: it makes numerical fidelity, spatial resolution, and algorithmic efficiency simultaneously observable under identical instrumentation. 

## Key engineering results

All results are measured over **N = 50 runs** per configuration at 800×560, using medians, 95% confidence intervals, and Mann–Whitney *U* tests per family. In accordance with the manuscript, we report **three isolated contrasts** rather than a heterogeneous aggregate:

| Component | Result |
|---|---|
| **Compact active-set kernel** (12 families) | Median speedup **×3.79** over the full-plane reference (arithmetic mean ×3.70, ratio of sums ×3.16). |
| **Warm start** (strange attractors) | Median speedup **×1.16** by reducing the sample budget from 180k to 150k at validated structural equivalence. |
| **float32 vs. float64** (Lyapunov kernel) | **×1.83** memory-bandwidth gain, with the orbit divergence cost quantified. |
| **Survivor workload** `W_s = Σ_k |A_k|` | Predicts runtime better than the nominal `W·H·k_max` (pooled R² = 0.96 vs. 0.58; a constant factor, not asymptotic). |
| **Numerical fidelity** | **Bit-exact** equivalence (compact vs. full-plane) under explicit hypotheses (H1)–(H4). The protocol successfully caught a visually-invisible *survivor-state defect*. |
| **Adaptive compaction** (Algorithm 3 pilot) | ×1.25 (standard Mandelbrot) and ×1.34 (deep view), preserving bit-exactness. |
| **Box-counting** (Julia sets) | Estimator bias **+0.024**, LOSO resolution **±0.0025–0.0035**. At 4096², it cannot discriminate Ruelle's small-\|c\| expansion (a constructive negative result). |
| **Lucas parity** | Asymptotically superior, but not wall-clock-superior for single coefficients in CPython. |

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
Click here to open the notebook directly in Colab: 
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mathfest/create-your-infinity/blob/main/notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb)
*(Note: Ensure the GitHub organization `mathfest` matches your actual repository URL).*

**Local installation (Python ≥ 3.10):**

```bash
git clone https://github.com/mathfest/create-your-infinity.git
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

This repository is designed to meet the FAIR principles for scientific software:

*   **Frozen data:** The `verification/` directory contains the exact JSON/CSV/log artifacts backing every statistical claim in the manuscript (benchmark stats, decay fits, warm-start metrics, fidelity results, Lucas IQR, and the Algorithm 3 pilot). 
*   **Deterministic seeds:** All random seeds (auto-framing clouds, IFS point clouds) are fixed and documented in the code (`seed=7`, `seed=3`, `seed=5`, etc.).
*   **Bit-exact protocol:** `experiments/pilot_alg3.py` re-runs the Algorithm 3 pilot (`m_min=1, m_max=10, ρ_min=0.95`) and verifies the bit-exactness of the adaptive kernel against the published kernel.
*   **Regeneration:** Experiment scripts write outputs under `tmp/`, and publication figures are reproduced using `experiments/paper_figs.py` into `figs/`.

## How to cite

If you use this software in your research, please cite the manuscript and the software archive. Citation metadata is available in the [`CITATION.cff`](CITATION.cff) file. 

Once minted, the permanent DOI for the `v3.3-audit` snapshot will be: `10.5281/zenodo.XXXXXXX`.

## Contact

**Fernando José Hernández-Gómez**
Keiser University Latin American Campus (KULAC–San Marcos) & Universidad Nacional Autónoma de Nicaragua, Managua (UNAN–Managua).
Email: `matematicas527@gmail.com` | ORCID: [0000-0002-5132-2769](https://orcid.org/0000-0002-5132-2769)

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
```

### Resumen de las mejoras aplicadas:
1. **Métricas alineadas con el Q1:** Se eliminó el "Agregate speedup ×1.83" y se reemplazó por la tabla de **tres contrastes separados** (×3.79, ×1.16, ×1.83), idéntica a la del manuscrito final. 
2. **Tono "Metrológico":** La introducción ahora menciona que el software no es solo un renderizador, sino un *"metrological instrument"*, reflejando el posicionamiento exacto del paper.
3. **Badges Profesionales:** Se añadieron los escudos (badges) de Python, Licencia y el botón de *Open in Colab*, lo que da una apariencia inmediata de calidad y facilidad de uso.
4. **FAIR Compliance:** Se creó una sección dedicada exclusivamente a explicar *por qué* el repositorio es reproducible (carpeta `verification/`, semillas fijas y el protocolo bit-exacto).
5. **Consistencia de URL:** Se estandarizó la URL a `mathfest/create-your-infinity` (como figura en el DOI y en el paper). *(Nota: Si tu usuario real de GitHub es `matematicas521GitHub`, asegúrate de cambiar `mathfest` por tu usuario real en todo el documento).*
