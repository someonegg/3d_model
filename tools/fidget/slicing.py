"""BambuStudio checks for both twist-lock buttons."""

from tools.slicing import (
    slicing_parser,
    configure_slicing,
    save_report,
    slicing_workspace,
    source_hashes,
)
from tools.slicing_geometry import check_archive_geometry
import json


def run(HERE, model_directory, audit_files):
    SLICING = json.loads((HERE / "slicing.json").read_text())
    parser = slicing_parser(HERE, HERE.name.removesuffix("-fdm") + "-slicing")
    args = parser.parse_args()
    root = slicing_workspace(HERE, args.output_dir)
    source = model_directory(HERE)
    files = ["all-parts.stl"]
    inputs = source_hashes(source, [*files, "assembly.json"])
    if configure_slicing(args, root, source, files, inputs, SLICING):
        return

    def check(archive, config, gcode, plate, path):
        check_archive_geometry(archive, path)
        return {}

    try:
        report = audit_files(
            args.studio,
            root,
            source,
            files,
            inputs,
            arrange=SLICING["arrange"],
            expected=SLICING["expected"],
            callback=check,
            collect_only=args.collect_only,
        )
        report.update(
            status="complete",
            printer="Bambu Lab P2S",
            material="PLA Tough+",
            nozzle_mm=0.4,
            layer_mm=float(SLICING["expected"]["layer_height"]),
            first_layer_mm=float(SLICING["expected"]["initial_layer_print_height"]),
            supports=False,
        )
        if any(
            "Invalid T command (T65535)" not in row for row in report["cli_diagnostics"]
        ):
            raise RuntimeError(
                "Unexpected Studio diagnostic: " + str(report["cli_diagnostics"])
            )
        if report["cli_diagnostics"]:
            report["status"] = "toolpaths-complete-with-cli-diagnostic"
            report["diagnostic_note"] = (
                "Stock P2S end macro T65535 is logged as invalid by Studio CLI despite exit code 0. Machine end G-code is unchanged."
            )
    except (RuntimeError, AssertionError, ValueError, OSError) as error:
        save_report(
            root,
            dict(
                status="failed",
                error=str(error),
            ),
            source,
            inputs,
        )
        raise
    save_report(root, report, source, inputs)
    print(
        json.dumps(
            {key: value for key, value in report.items() if key != "plates"},
            ensure_ascii=False,
        )
    )
