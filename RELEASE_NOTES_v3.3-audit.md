# Release v3.3-audit — frozen snapshot for journal submission

**Tag:** `v3.3-audit` · **Date:** release date at deposit · **Zenodo DOI:** [PENDING: 10.5281/zenodo.XXXXXXX]

This is the frozen snapshot (software, seeds, experiment scripts, and frozen statistical outputs) that accompanies the manuscript *"Marco vectorizado unificado para la exploración interactiva y reproducible de fractales escape-time, de búsqueda de raíces y de dinámicas caóticas en cuadernos computacionales"* submitted to RACCEFYN.

## Included

- **Engine 3.3** (`f33_core.py`): 19 fractals of three complexity classes; compact active-set kernels with survivor shrinkage `O(Σ|A_k|)`; escape (z^n+c and variants), Phoenix, Nova, Magnet, Newton/Halley, Lyapunov (float32), density/IFS accumulation with warm start, Popcorn.
- **UI and gallery** (`f33_ui.py`, `f33_galeria.py`) and the self-contained notebook `notebooks/CREATE_YOUR_INFINITY_3.3_MathFest.ipynb` (+ cell-by-cell source `create_your_infinity_3.3.py`).
- **Legacy engine 3.2** (`fractals_core.py`, `fractals_ui.py`) kept so the published v3.2-vs-v3.3 benchmark remains reproducible.
- **Validation suites** (`tests/`, 6 runnable scripts): presets, render, UI, notebook end-to-end, candidates. (Converting them into pytest collections is part of the proposed release infrastructure in the manuscript, §9.)
- **Experiments** (`experiments/`): benchmark protocol (`bench_33.py`), Algorithm 3 pilot with bit-exactness verification (`pilot_alg3.py`; guards m_min=1, m_max=10, ρ_min=0.95, N=50 per scene), survivor-decay fit (`paper_exp_decay.py`), fidelity protocol (`paper_exp_fidelity.py`, `audit_verify.py`, `audit_warmstart.py`), box-counting study (`paper_exp_boxcount.py`, `audit_ruelle*.py`), Lucas benchmark (`paper_exp_lucas.py`, `audit_lucas.py`), benchmark statistics (`paper_exp_bench_stats.py`), figure reproduction (`paper_figs.py`, 300 dpi outputs), notebook builder (`build_ipynb*.py`).
- **Frozen outputs** (`verification/`): 12 JSON files + the pilot log — per-family speedups and 95% CI, effect sizes, warm-start distributional metrics, fidelity results (incl. the survivor-state defect evidence), box-counting curves/results, Lucas IQR, decay fit, and the Algorithm 3 pilot results.
- **Figures** (`figs/`): the seven publication figures at 300 dpi.

## Changes vs. the public 3.3 snapshot

- Added the Algorithm 3 pilot (adaptive compaction policy) with bit-exactness assertions and its frozen results (`verification/pilot_alg3.json`).
- Path-independent scripts: all experiment/test scripts resolve the repository root dynamically; no machine-specific absolute paths.
- Added machine-readable citation metadata (`CITATION.cff`, `.zenodo.json`), MIT license, and pinned minimum requirements.

## Known boundaries (documented in the manuscript)

- Deep zoom beyond float64 requires arbitrary-precision arithmetic (out of scope).
- GPU-native renderers remain faster per set; the framework targets notebook-based, reproducible exploration.
- Popcorn/Barnsley show null speedups by design (no escape set; warm-start/code-path nulls).
