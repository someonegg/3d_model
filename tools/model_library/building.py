import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .gltf import normalize
from .resources import (
    build_order,
    builder_path,
    discover,
    input_hashes,
    output_directory,
    source_files,
    check_copies,
    resource,
)
from .validation import current_report, finish_validation, inspect_models
from .workspace import publish_workspace, replace_directory


def verifier_path(directory, model):
    if not model.get("verify"):
        return None
    if not model.get("build") or model["verify"] not in model.get("inputs", []):
        raise ValueError("verify 需要 build 且必须声明为 inputs")
    return resource(directory, model["verify"])


def run_model(script, directory, output):
    runner = Path(__file__).resolve().parents[1] / "run_model.py"
    subprocess.run(
        [sys.executable, str(runner), str(script)],
        cwd=directory,
        env=dict(
            os.environ,
            MODEL_OUTPUT_DIR=str(output.resolve()),
            PYTHONDONTWRITEBYTECODE="1",
        ),
        check=True,
    )


def accept(output, directory, model, initial_inputs):
    verifier = verifier_path(directory, model)
    reports = inspect_models(output, model)
    if verifier:
        run_model(verifier, directory, output)
    return finish_validation(output, model, reports, initial_inputs)


def build(directory, model, force=False):
    directory = directory.resolve()
    builder = builder_path(directory, model)
    for dependency in model.get("depends_on", []):
        source = directory.parent / dependency
        current_report(
            source, json.loads((source / "model.json").read_text(encoding="utf-8"))
        )
    copies = source_files(directory, model)
    initial_inputs = input_hashes(directory, model)
    target = output_directory(directory)
    report = None
    if not force:
        try:
            report = current_report(directory, model, inputs=initial_inputs)
            if report.get("copies") == copies:
                check_copies(directory, target, copies)
                return False
        except (ValueError, KeyError, TypeError, OSError):
            pass

    target.parent.mkdir(parents=True, exist_ok=True)
    with publish_workspace(target, ".model-build-") as work:
        output = work / "output"
        if report is None:
            output.mkdir()
            run_model(builder, directory, output)
            model = normalize(output, model)
            report = accept(output, directory, model, initial_inputs)
        else:
            shutil.copytree(target, output)
            for name in set(report["copies"]) - set(copies):
                if name not in report["outputs"]:
                    path = (output / name).resolve()
                    if path.is_relative_to(output) and path.is_file():
                        path.unlink()
        for name in copies:
            dest = output / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(resource(directory, name), dest)
        check_copies(directory, output, copies)
        if report.get("copies") != copies:
            report["copies"] = copies
            (output / "validation.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        if input_hashes(directory, model) != initial_inputs:
            raise ValueError("构建期间输入已改变")
        replace_directory(output, target, work / "backup")
    return True


def build_library(root, force=False):
    for directory, model in build_order(discover(root)):
        changed = build(directory, model, force=force)
        print(f"build: {model['id']} {'完成' if changed else '跳过'}", flush=True)
