# AI_flatmat_2D
Predict flatbands from 2DMatPedia bandstructures with a supervised CNN, cluster flatband compounds, analyze topological signatures, and prepare an on-device KEM/TDA agent via LiteRT-LM.

## Modules
1. `Trained_CNN_from_Materials_project`
2. `Processing_2Dmatepedia_downloaded_data_for_NN_model`
3. `Flatness_prediction_&_visualize_2Dmatpedia_BS_segments`
4. `Compound_flatness_calculation`
5. `Sublattice_extraction_and_vectorization`
6. `Clustering_module`

## Status
- Phase A/B/C/D: CLI + TDA contracts + real `ripser` backend + 3 geometry modes
- Local TDA search: stable dataset, trained artifacts, `tda_local_api.py`
- LiteRT-LM agent track: Colab notebook, FastAPI backend, Pake wrapper config

## Quick start
```bash
python materials_lab_cli.py lab run-tda --help
python run_smoke_phase_d.py
cd backend && uvicorn app.main:app --reload
```

## Docs
- `TODO.md` — current task board
- `handoff.md` — current state, touched files, next steps
- `docs/litertlm_parallel_plan.md` — parallel execution plan
- `docs/litertlm_local_stack.md` — local runbook
