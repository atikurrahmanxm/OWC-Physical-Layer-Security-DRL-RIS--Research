# Project Directory & File Index (`OWC`)

Clean, organized structure of the **RIS + Friendly Jamming + VLC + DRL** research workspace.

## 1. Final Research Manuscript (`manuscript/research_draft_v2/`)
- **`main.pdf`** — Compiled 11-page IEEE Transactions two-column PDF (`IEEEtran` + BibTeX, 44 references, Tables I–VI, Figures 1–9, Algorithm 1).
- **`main.docx`** — Synchronized two-column IEEE Word manuscript.
- **`main.tex`** & **`references.bib`** — Self-contained LaTeX source and 44-entry verified BibTeX bibliography.
- **`source_package.zip`** — Ready-to-upload Overleaf package.
- **`equation.pdf`** — 6-page visual equation guide (English + Bengali) highlighting Baseline vs. Newly Added RIS & 4-PAM equations.
- **`draft.md`**, **`claim_evidence.md`**, **`citation_audit.md`**, **`review_and_revision.md`**, **`evidence_manifest.json`**.

## 2. Interactive Demo & Visualizer (Root Entrypoints)
- **`run_supervisor_demo.bat`** / **`launch_supervisor_demo.py`** — Launch the local demo server (`/demo`, `/ris`, `/`).
- **`app_server.py`**, **`app_desktop.py`**, **`main.py`**, **`run.py`**.
- **`supervisor_demo.html`**, **`visualizer.html`**, **`index.html`**, **`ris.html`**, **`supervisor_results.json`**.

## 3. Core Simulation, Build Scripts & Tests
- **`vlc/`** — Core channel, optical RIS (`ris.py`), environment (`ris_environment.py`), secrecy/BER (`secrecy.py`), and DRL-FJ (`drl_fj.py`).
- **`simulations/`** — Study runners (`sim_training_budget_study.py`).
- **`scripts/`** — Analysis, audit, and manuscript/figure build scripts (`build_ieee_docx.py`, `build_professional_fig2.py`, `build_spatial_fig.py`, `build_equation_pdf.py`, `create_math_report.py`, etc.).
- **`tests/`** — 98 unit and regression tests (`python -m unittest discover tests`).

## 4. Datasets, Supervisor Package & Documentation
- **`output_figures/`** — 90 matched-v2 runs (`training_budget_study_matched_v2/`), 68 legacy diagnostic runs (`training_budget_study/`), and audit plots.
- **`supervisor_package/`** — Delivery reports (`JOINT_CONTROLLER_AUDIT.md`, `TRAINING_BUDGET_COMPLETION_REPORT.md`, `CODEX_REVIEW_HANDOFF.md`) and poster assets.
- **`docs/`** — Reference guides (`PAPER_REPRODUCTION.md`, `PHYSICAL_MODEL.md`, `RUN.md`, formula reports) and `docs/legacy/` historical status reports.
- **`antigravity_report/`** — Task directives and audit specifications.

## 5. Tools & Consolidated Archives
- **`.tools/tectonic/`** — Portable LaTeX compiler (`tectonic.exe`) used to compile `main.pdf`.
- **`archive/`** — All unwanted/temporary/backup items consolidated cleanly (`unwanted_temp_files.zip`, `scratch_leftovers.zip`, `anti_backup/`).
