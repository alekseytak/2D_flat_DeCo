from __future__ import annotations

import argparse
import dataclasses
import json
import subprocess
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from unda_kem_materials_lab.embeddings.material_embeddings_io import (
    load_material_embeddings,
    material_embeddings_to_dataframe,
)
from unda_kem_materials_lab.nems.scores import compute_nems_for_all_materials
from unda_kem_materials_lab.phase_c.flatness_kpi import (
    compute_flatness_kpi_for_structures,
)
from unda_kem_materials_lab.phase_c.quantum_bundle_export import export_quantum_bundle
from unda_kem_materials_lab.pipeline import run_full_pipeline
from unda_kem_materials_lab.structures import load_atomic_structure_jsonl
from unda_kem_materials_lab.tda.backend import run_atomic_tda_backend


def _cmd_compute_embeddings(args: argparse.Namespace) -> int:
    """
    Phase A stub:
    This repo's existing CNN/flatness/embedding code lives in modules 1..6,
    not yet wired into Unda/KEM lab embeddings pipeline.

    We keep this command as a clean entry point.
    """
    input_path = args.input
    output_path = args.output

    if input_path is None:
        print(
            "ERROR: `lab compute-embeddings` requires --input (CSV/parquet).",
            file=sys.stderr,
        )
        return 2
    if output_path is None:
        print("ERROR: `lab compute-embeddings` requires --output.", file=sys.stderr)
        return 2

    # Phase A: treat input as already-embedded if it includes needed columns.
    try:
        records = load_material_embeddings(path=input_path)
    except Exception as e:
        print(
            f"ERROR: Failed to load embeddings from {input_path!s}: {e}",
            file=sys.stderr,
        )
        return 3

    if not records:
        print(f"ERROR: No embeddings loaded from {input_path!s}.", file=sys.stderr)
        return 3

    df = material_embeddings_to_dataframe(records, include_tags_columns=False)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"Embeddings loaded and written to: {out}")
    return 0


def _material_points_from_record(z_m: np.ndarray, n_points: int = 64) -> np.ndarray:
    """
    Deterministically convert a single embedding vector into a synthetic point cloud.
    This is ONLY for Phase A placeholder TDA wiring.
    """
    z = np.asarray(z_m, dtype=float).reshape(-1)
    if z.size == 0:
        raise ValueError("Empty embedding vector z_m")

    # Build a deterministic 2D/3D point cloud by outer products / sin-cos mapping.
    dim = min(3, max(2, z.size))
    t = np.linspace(0.0, 1.0, n_points, dtype=float)
    # Use first dim components as basis
    basis = z[:dim] if z.size >= dim else np.pad(z, (0, dim - z.size), mode="constant")
    pts = np.zeros((n_points, dim), dtype=float)
    for d in range(dim):
        pts[:, d] = (
            np.sin(2.0 * np.pi * (t + 0.07 * (d + 1))) * basis[d]
            + (0.5 * (d + 1)) * z.mean()
        )
    # Add tiny deterministic drift based on mean to avoid identical points
    pts += 1e-6 * np.arange(n_points, dtype=float)[:, None]
    return pts


def _cmd_run_tda(args: argparse.Namespace) -> int:
    material_id = args.material_id
    output_path = args.output
    geometry_mode = getattr(args, "tda_geometry", "montecarlo")
    n_points = int(getattr(args, "tda_num_points", 256))
    backend = getattr(args, "tda_backend", "ripser_cpu")
    max_radius = float(args.max_radius)
    max_dimension = int(args.max_dimension)

    if getattr(args, "atomic_structure", None):
        if material_id is None or output_path is None:
            print(
                "ERROR: atomic TDA requires --material-id and --output.",
                file=sys.stderr,
            )
            return 2
        try:
            structure = load_atomic_structure_jsonl(args.atomic_structure, material_id)
            result = run_atomic_tda_backend(
                structure, max_radius=max_radius, max_dimension=max_dimension
            )
        except Exception as e:
            print(
                f"ERROR: Atomic TDA failed for material_id={material_id!r}: {e}",
                file=sys.stderr,
            )
            return 4
        payload = dataclasses.asdict(result)
        payload["material_id"] = material_id
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"Atomic TDA results written to: {out}")
        return 0

    if "--input" in sys.argv and material_id is not None:
        print(
            "WARNING: --input is deprecated for `lab run-tda`, use --material-id instead.",
            file=sys.stderr,
        )

    if material_id is None or output_path is None:
        print(
            "ERROR: `lab run-tda` requires --material-id and --output.", file=sys.stderr
        )
        return 2
    if max_radius <= 0:
        print("ERROR: `--max-radius` must be > 0.", file=sys.stderr)
        return 2
    if max_dimension < 0:
        print("ERROR: `--max-dimension` must be >= 0.", file=sys.stderr)
        return 2

    try:
        result = run_full_pipeline(
            material_id=material_id,
            geometry_mode=geometry_mode,
            n_points=n_points,
            backend=backend,
            max_radius=max_radius,
            max_dimension=max_dimension,
        )
    except Exception as e:
        print(
            f"ERROR: Pipeline failed for material_id={material_id!r}: {e}",
            file=sys.stderr,
        )
        return 4

    if result.get("errors"):
        error = result["errors"]
        message = (
            error.get("message", "unknown pipeline error")
            if isinstance(error, dict)
            else str(error)
        )
        print(
            f"ERROR: Pipeline failed for material_id={material_id!r}: {message}",
            file=sys.stderr,
        )
        return 4

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Pipeline results written to: {out}")
    return 0


def _cmd_compute_nems(args: argparse.Namespace) -> int:
    input_tda_path = args.input_tda
    output_path = args.output

    if input_tda_path is None or output_path is None:
        print(
            "ERROR: `lab compute-nems` requires --input-tda and --output.",
            file=sys.stderr,
        )
        return 2

    in_path = Path(input_tda_path)
    if not in_path.exists():
        print(f"ERROR: input-tda not found: {in_path}", file=sys.stderr)
        return 3

    try:
        payload = json.loads(in_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: failed to parse JSON from {in_path}: {e}", file=sys.stderr)
        return 3

    # Accept both a single object and a list
    if not isinstance(payload, list):
        payload = [payload]

    materials: List[Dict[str, Any]] = []
    for i, item in enumerate(payload):
        if not isinstance(item, dict):
            print(
                f"ERROR: TDA payload item {i} must be an object/dict.", file=sys.stderr
            )
            return 4
        if "material_id" not in item:
            print(
                f"ERROR: TDA payload item {i} missing 'material_id'.", file=sys.stderr
            )
            return 4

        materials.append(
            {
                "material_id": item["material_id"],
                "source_db": item.get("source_db", "unknown"),
                "S_flat": float(item.get("S_flat", 0.0)),
                "betti_features": item.get("betti_features", None),
                # Phase A: no kem_features and no T2
                "kem_features": None,
                "S_T2": None,
            }
        )

    scores = compute_nems_for_all_materials(materials)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps([s.__dict__ for s in scores], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"NEMS placeholder scores written to: {out}")
    return 0


def _read_json_file(path: str) -> Any:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"file not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def _cmd_load_2d_structures(args: argparse.Namespace) -> int:
    input_path = args.input
    output_path = args.output

    if input_path is None or output_path is None:
        print(
            "ERROR: `lab load-2d-structures` requires --input and --output.",
            file=sys.stderr,
        )
        return 2

    try:
        payload = _read_json_file(input_path)
    except Exception as e:
        print(f"ERROR: failed to load JSON from --input: {e}", file=sys.stderr)
        return 3

    if not isinstance(payload, list):
        print(
            "ERROR: --input must be a JSON list of structure objects.", file=sys.stderr
        )
        return 3

    normalized: List[Dict[str, Any]] = []
    for i, item in enumerate(payload):
        if not isinstance(item, dict):
            print(f"ERROR: structures[{i}] must be an object/dict.", file=sys.stderr)
            return 4
        if "structureId" not in item:
            print(
                f"ERROR: structures[{i}] missing required key 'structureId'.",
                file=sys.stderr,
            )
            return 4

        normalized.append(
            {
                "structureId": str(item["structureId"]),
                "kagomeFlag": bool(item.get("kagomeFlag", False)),
                "flatnessScoreApprox": item.get("flatnessScoreApprox", None),
            }
        )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"2D structures normalized/written to: {out}")
    return 0


def _cmd_compute_flatness_kpi(args: argparse.Namespace) -> int:
    input_path = args.input
    output_path = args.output

    if input_path is None or output_path is None:
        print(
            "ERROR: `lab compute-flatness-kpi` requires --input and --output.",
            file=sys.stderr,
        )
        return 2

    try:
        payload = _read_json_file(input_path)
    except Exception as e:
        print(f"ERROR: failed to load JSON from --input: {e}", file=sys.stderr)
        return 3

    if not isinstance(payload, list):
        print("ERROR: --input must be a JSON list of structures.", file=sys.stderr)
        return 3

    try:
        kpi_items = compute_flatness_kpi_for_structures(payload)
    except Exception as e:
        print(f"ERROR: compute-flatness-kpi failed: {e}", file=sys.stderr)
        return 4

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(kpi_items, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Flatness KPI written to: {out}")
    return 0


def _cmd_export_quantum_bundle(args: argparse.Namespace) -> int:
    input_tda = args.input_tda
    input_nems = args.input_nems
    input_kpi = args.input_kpi
    output_path = args.output

    if (
        input_tda is None
        or input_nems is None
        or input_kpi is None
        or output_path is None
    ):
        print(
            "ERROR: `lab export-quantum-bundle` requires --input-tda, --input-nems, --input-kpi and --output.",
            file=sys.stderr,
        )
        return 2

    try:
        tda_items = _read_json_file(input_tda)
        nems_items = _read_json_file(input_nems)
        kpi_items = _read_json_file(input_kpi)
    except Exception as e:
        print(f"ERROR: failed to read input JSON: {e}", file=sys.stderr)
        return 3

    # Phase C tolerance:
    # - allow `structureId` alias from `materialId`
    # - ensure `specVersion` is present for exporter contract validation
    if isinstance(kpi_items, list):
        for i, item in enumerate(kpi_items):
            if (
                isinstance(item, dict)
                and "structureId" not in item
                and "materialId" in item
            ):
                kpi_items[i] = dict(item)
                kpi_items[i]["structureId"] = item["materialId"]

            if isinstance(item, dict) and (item.get("specVersion") is None):
                kpi_items[i] = dict(item)
                kpi_items[i]["specVersion"] = "materials_lab.flatness-kpi.v0"

    # Accept both a single object and a list
    if not isinstance(tda_items, list):
        tda_items = [tda_items]
    if not isinstance(kpi_items, list):
        kpi_items = [kpi_items]

    # NEMS can be:
    # - list of NEMS score items
    # - export-json wrapper: {"schema": "...", "items": [...]}
    if (
        isinstance(nems_items, dict)
        and "items" in nems_items
        and isinstance(nems_items["items"], list)
    ):
        nems_items = nems_items["items"]

    if not isinstance(nems_items, list):
        print(
            "ERROR: --input-nems must be a JSON list of NEMS items or an export wrapper.",
            file=sys.stderr,
        )
        return 4

    try:
        bundle = export_quantum_bundle(
            tda_items=tda_items,
            nems_items=nems_items,
            flatness_kpi_items=kpi_items,
        )
    except Exception as e:
        print(f"ERROR: export-quantum-bundle failed: {e}", file=sys.stderr)
        return 5

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Quantum bundle written to: {out}")
    return 0


def _validate_material_score_item(item: Any) -> None:
    if not isinstance(item, dict):
        raise ValueError("Each NEMS score item must be a dict/object.")
    # minimal keys
    for k in ["material_id", "S_flat", "S_betti", "S_T2", "S_kem_decogerenc", "NEMS"]:
        if k not in item:
            raise ValueError(f"NEMS item missing required key: {k!r}")


def _cmd_export_json(args: argparse.Namespace) -> int:
    """
    Phase A: minimal export wrapper. Produces a JSON object with score list.
    """
    input_scores = args.input_scores
    output_path = args.output

    if input_scores is None or output_path is None:
        print(
            "ERROR: `lab export-json` requires --input-scores and --output.",
            file=sys.stderr,
        )
        return 2

    in_path = Path(input_scores)
    if not in_path.exists():
        print(f"ERROR: input-scores not found: {in_path}", file=sys.stderr)
        return 3

    try:
        scores_payload = json.loads(in_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: failed to parse JSON from {in_path}: {e}", file=sys.stderr)
        return 3

    if not isinstance(scores_payload, list):
        print("ERROR: input-scores must be a JSON list.", file=sys.stderr)
        return 3

    # structural validation
    for i, item in enumerate(scores_payload):
        try:
            _validate_material_score_item(item)
        except Exception as e:
            print(f"ERROR: invalid NEMS item at index {i}: {e}", file=sys.stderr)
            return 4

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "schema": "material-score.v0",
                "items": scores_payload,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Exported JSON written to: {out}")
    return 0


def _find_llama_cli() -> Optional[str]:
    """Find llama-cli or llama-gemma3-cli binary."""
    candidates = [
        "/tmp/llama.cpp/build/bin/llama-cli",
        "/tmp/llama.cpp/build/bin/llama-gemma3-cli",
        "/usr/local/bin/llama-cli",
        "/opt/homebrew/bin/llama-cli",
        "llama-cli",
    ]
    for c in candidates:
        if (
            Path(c).exists()
            or subprocess.run(["which", c], capture_output=True).returncode == 0
        ):
            return c
    return None


def _cmd_chat(args: argparse.Namespace) -> int:
    backend = getattr(args, "backend", "gguf")
    prompt = args.prompt
    n_tokens = args.n_tokens
    temp = args.temp
    server_mode = args.server
    port = args.port

    if backend == "litertlm":
        return _cmd_chat_litertlm(args)

    # GGUF (llama-cpp) backend
    model_path = args.model
    if not Path(model_path).is_absolute():
        model_path = str(Path.cwd() / model_path)

    if not Path(model_path).exists():
        print(f"ERROR: Model not found: {model_path}", file=sys.stderr)
        return 2

    # Try llama-cpp-python first
    try:
        from llama_cpp import Llama

        print("Using llama-cpp-python...")
        llm = Llama(
            model_path=model_path,
            n_ctx=2048,
            n_gpu_layers=0,
            verbose=False,
        )

        if server_mode:
            # Simple HTTP server mode
            from http.server import HTTPServer, BaseHTTPRequestHandler

            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    if self.path == "/":
                        self.send_response(200)
                        self.send_header("Content-type", "text/html; charset=utf-8")
                        self.end_headers()
                        # Serve chat UI from template file
                        template_path = (
                            Path(__file__).resolve().parent
                            / "backend"
                            / "templates"
                            / "chat_gguf.html"
                        )
                        if template_path.exists():
                            self.wfile.write(template_path.read_bytes())
                        else:
                            self.wfile.write(b"<h1>Chat UI not found</h1>")
                        return
                    self.send_response(404)
                    self.end_headers()

                def do_POST(self):
                    if self.path == "/chat":
                        length = int(self.headers.get("Content-Length", 0))
                        body = self.rfile.read(length).decode()
                        data = json.loads(body)
                        prompt = data.get("prompt", "")

                        # Gemma-3 chat template
                        full_prompt = f"<start_of_turn>user\n{prompt}<end_of_turn>\n<start_of_turn>model\n"

                        out = llm(
                            full_prompt,
                            max_tokens=n_tokens,
                            temperature=temp,
                            stop=["<end_of_turn>", "<start_of_turn>"],
                            echo=False,
                        )
                        response = out["choices"][0]["text"].strip()

                        self.send_response(200)
                        self.send_header(
                            "Content-type", "application/json; charset=utf-8"
                        )
                        self.end_headers()
                        self.wfile.write(
                            json.dumps(
                                {"response": response}, ensure_ascii=False
                            ).encode()
                        )
                        return
                    self.send_response(404)
                    self.end_headers()

                def log_message(self, format, *args):
                    pass

            server = HTTPServer(("", port), Handler)
            print(f"Server running at http://localhost:{port}")
            server.serve_forever()

        else:
            # CLI mode
            if not prompt:
                print("ERROR: --prompt required in CLI mode", file=sys.stderr)
                return 2

            full_prompt = (
                f"<start_of_turn>user\n{prompt}<end_of_turn>\n<start_of_turn>model\n"
            )
            out = llm(
                full_prompt,
                max_tokens=n_tokens,
                temperature=temp,
                stop=["<end_of_turn>", "<start_of_turn>"],
                echo=False,
            )
            print(out["choices"][0]["text"].strip())

        return 0

    except ImportError:
        pass  # Fall back to CLI binary

    # Fallback to llama.cpp binary
    cli = _find_llama_cli()
    if not cli:
        print(
            "ERROR: Neither llama-cpp-python nor llama.cpp binary found.",
            file=sys.stderr,
        )
        print(
            "Install: pip install llama-cpp-python  OR  build llama.cpp",
            file=sys.stderr,
        )
        return 3

    print(f"Using llama.cpp binary: {cli}")

    if server_mode:
        print(
            "HTTP server mode not supported with llama.cpp binary. Install llama-cpp-python.",
            file=sys.stderr,
        )
        return 3

    if not prompt:
        print("ERROR: --prompt required", file=sys.stderr)
        return 2

    # Gemma-3 chat template
    full_prompt = f"<start_of_turn>user\n{prompt}<end_of_turn>\n<start_of_turn>model\n"

    cmd = [
        cli,
        "-m",
        model_path,
        "-p",
        full_prompt,
        "-n",
        str(n_tokens),
        "--temp",
        str(temp),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"ERROR: {result.stderr}", file=sys.stderr)
        return result.returncode

    # Extract model response (after the prompt)
    output = result.stdout
    if "<start_of_turn>model\n" in output:
        output = output.split("<start_of_turn>model\n")[-1]
    if "<end_of_turn>" in output:
        output = output.split("<end_of_turn>")[0]

    print(output.strip())
    return 0


def _cmd_chat_litertlm(args: argparse.Namespace) -> int:
    """Chat using the LiteRT-LM backend (FastAPI generate_reply)."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

    try:
        from app.engine import generate_reply
        from app.models import ChatMessage
    except ImportError as exc:
        print(f"ERROR: Cannot import LiteRT-LM backend: {exc}", file=sys.stderr)
        print(
            "Ensure the backend package is importable and litert-lm-api is installed.",
            file=sys.stderr,
        )
        return 3

    prompt = args.prompt
    n_tokens = args.n_tokens
    temp = args.temp
    server_mode = args.server
    if server_mode:
        print(
            "ERROR: Server mode with litertlm backend is not supported in CLI.",
            file=sys.stderr,
        )
        print("Use `lab serve` to start the FastAPI server instead.", file=sys.stderr)
        return 3

    if not prompt:
        print("ERROR: --prompt required in CLI mode", file=sys.stderr)
        return 2

    messages = [ChatMessage(role="user", content=prompt)]
    try:
        text, tokens_used = generate_reply(
            messages=messages, temperature=temp, max_tokens=n_tokens
        )
    except Exception as exc:
        print(f"ERROR: Generation failed: {exc}", file=sys.stderr)
        return 4

    print(text)
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    host = args.host
    port = args.port
    litertlm_path = os.environ.get("KEM_LITERTLM_PATH", "")

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.app.main:app",
        "--host",
        host,
        "--port",
        str(port),
    ]

    print(f"Starting KEM/TDA Chat API on http://{host}:{port}")
    print("Endpoints:")
    print("  GET  /health")
    print("  POST /v1/chat/completions")
    if litertlm_path:
        print(f"  Model: {litertlm_path}")

    return subprocess.run(cmd).returncode


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="materials_lab_cli",
        description="Unda/KEM Materials Lab CLI (Phase A stubs).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    lab = sub.add_parser("lab", help="Top-level lab commands")
    lab_sub = lab.add_subparsers(dest="lab_cmd", required=True)

    # compute-embeddings
    p_emb = lab_sub.add_parser(
        "compute-embeddings", help="Compute/load embeddings (Phase A stub)."
    )
    p_emb.add_argument(
        "--input",
        type=str,
        default=None,
        help="Input CSV/parquet file containing embeddings.",
    )
    p_emb.add_argument(
        "--output", type=str, default="data/embeddings/embeddings_out.csv"
    )
    p_emb.set_defaults(func=_cmd_compute_embeddings)

    # run-tda
    p_tda = lab_sub.add_parser("run-tda", help="Run TDA/Betti on embeddings.")
    p_tda.add_argument(
        "--material-id",
        type=str,
        default=None,
        help="ID материала в базе (например, 2dm-3).",
    )
    p_tda.add_argument(
        "--input", type=str, default=None, dest="material_id", help=argparse.SUPPRESS
    )
    p_tda.add_argument("--output", type=str, default="data/tda/tda_out.json")
    p_tda.add_argument("--max-radius", type=float, default=1.0)
    p_tda.add_argument("--max-dimension", type=int, default=2)
    p_tda.add_argument(
        "--tda-backend",
        type=str,
        default="ripser_cpu",
        help="TDA backend implementation.",
    )
    p_tda.add_argument(
        "--tda-geometry",
        type=str,
        default="montecarlo",
        help="Geometry mode used to generate point clouds from z_m (Phase D).",
    )
    p_tda.add_argument(
        "--geometry-mode",
        dest="tda_geometry",
        type=str,
        default=argparse.SUPPRESS,
        help="Deprecated alias for --tda-geometry.",
    )
    p_tda.add_argument(
        "--tda-num-points",
        type=int,
        default=256,
        help="Number of points in generated point cloud (Phase D).",
    )
    p_tda.add_argument(
        "--atomic-structure",
        type=str,
        default=None,
        help="JSONL dataset with periodic atomic structures for direct atomic TDA.",
    )
    p_tda.set_defaults(func=_cmd_run_tda)

    # compute-nems
    p_nems = lab_sub.add_parser(
        "compute-nems", help="Compute placeholder NEMS from TDA output."
    )
    p_nems.add_argument(
        "--input-tda", type=str, default=None, help="TDA JSON output from run-tda."
    )
    p_nems.add_argument("--output", type=str, default="data/nems/nems_scores.json")
    p_nems.set_defaults(func=_cmd_compute_nems)

    # export-json
    p_exp = lab_sub.add_parser(
        "export-json", help="Export material scores as JSON (Phase A)."
    )
    p_exp.add_argument("--input-scores", type=str, default=None)
    p_exp.add_argument(
        "--output", type=str, default="data/exports/material-score.v0.json"
    )
    p_exp.set_defaults(func=_cmd_export_json)

    # Phase C: load-2d-structures
    p_load2d = lab_sub.add_parser(
        "load-2d-structures", help="Normalize 2D structure records (Phase C stub)."
    )
    p_load2d.add_argument(
        "--input", type=str, default=None, help="Input JSON list of 2D structures."
    )
    p_load2d.add_argument(
        "--output", type=str, default="data/kpi/structures_normalized.json"
    )
    p_load2d.set_defaults(func=_cmd_load_2d_structures)

    # Phase C: compute-flatness-kpi
    p_kpi = lab_sub.add_parser(
        "compute-flatness-kpi", help="Compute flatness KPI (Phase C stub)."
    )
    p_kpi.add_argument(
        "--input",
        type=str,
        default=None,
        help="Input JSON list of normalized structures.",
    )
    p_kpi.add_argument("--output", type=str, default="data/kpi/flatness_kpi.json")
    p_kpi.set_defaults(func=_cmd_compute_flatness_kpi)

    # Phase C: export-quantum-bundle
    p_bundle = lab_sub.add_parser(
        "export-quantum-bundle", help="Export quantum bundle (Phase C stub)."
    )
    p_bundle.add_argument(
        "--input-tda",
        type=str,
        default=None,
        help="TDA JSON list (materials_lab.tda.v0 items).",
    )
    p_bundle.add_argument(
        "--input-nems", type=str, default=None, help="NEMS JSON list or export wrapper."
    )
    p_bundle.add_argument(
        "--input-kpi",
        type=str,
        default=None,
        help="Flatness KPI JSON list (materials_lab.flatness-kpi.v0 items).",
    )
    p_bundle.add_argument(
        "--output", type=str, default="data/exports/quantum-bundle.v0.json"
    )
    p_bundle.set_defaults(func=_cmd_export_quantum_bundle)

    # Chat with local model (GGUF or LiteRT-LM)
    p_chat = lab_sub.add_parser(
        "chat", help="Chat with a local model (GGUF via llama-cpp or LiteRT-LM)."
    )
    p_chat.add_argument(
        "--backend",
        type=str,
        default="gguf",
        choices=["gguf", "litertlm"],
        help="Backend engine: 'gguf' uses llama-cpp-python, 'litertlm' uses LiteRT-LM via FastAPI backend.",
    )
    p_chat.add_argument(
        "--model",
        type=str,
        default="gemma3_tda_model_q4_k_m.gguf",
        help="Path to GGUF model file (used with --backend gguf).",
    )
    p_chat.add_argument(
        "--prompt", type=str, default=None, help="Prompt for single-turn inference."
    )
    p_chat.add_argument("--n-tokens", type=int, default=256, help="Max new tokens.")
    p_chat.add_argument("--temp", type=float, default=0.7, help="Temperature.")
    p_chat.add_argument(
        "--server",
        action="store_true",
        help="Run HTTP server with chat UI (GGUF backend only).",
    )
    p_chat.add_argument("--port", type=int, default=8080, help="Server port.")
    p_chat.set_defaults(func=_cmd_chat)

    p_serve = lab_sub.add_parser("serve", help="Start the KEM/TDA Chat API server.")
    p_serve.add_argument("--host", type=str, default="0.0.0.0", help="Bind host.")
    p_serve.add_argument("--port", type=int, default=8000, help="Bind port.")
    p_serve.set_defaults(func=_cmd_serve)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
