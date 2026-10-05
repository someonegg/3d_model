"""Optional P2S slicing audit; no writes to model or published directories."""
import json
from pathlib import Path

from tools.slicing import (
    audit_files,
    configure_slicing,
    model_directory,
    save_report,
    slicing_parser,
    slicing_workspace,
    source_hashes,
)
from tools.slicing_geometry import check_archive_geometry as _check_archive_geometry

HERE = Path(__file__).resolve().parents[1]

def check_archive_geometry(archive, source):
    _check_archive_geometry(archive, source, tolerance=3e-5)

SLICING = json.loads((Path(__file__).resolve().parents[1] / 'slicing.json').read_text())


def main():
    parser = slicing_parser(HERE, 'star-chain-slicing')
    args = parser.parse_args()
    root, source = slicing_workspace(HERE, args.output_dir), model_directory(HERE)
    files = ('all-parts.stl', 'cap.stl')
    inputs = source_hashes(source, (*files, 'geometry.json'))
    if configure_slicing(args, root, source, files, inputs, SLICING):
        return


    def check(archive, config, gcode, plate, path):
        check_archive_geometry(archive, path)
        return {}

    common = audit_files(args.studio, root, source, files, inputs, arrange=SLICING['arrange'],
        expected=SLICING['expected'],
        callback=check, collect_only=args.collect_only)
    report = save_report(root, dict(status='complete', printer='Bambu Lab P2S', nozzle_mm=.4,
        layer_mm=.2, wall_loops=4, infill_percent=20, supports=False,
        diagnostic_note='The local vendor end G-code contains T65535 in its AMS unload block; CLI reports it as invalid. Vendor G-code is preserved; all plates return success.',
        **common), source, inputs)
    print(json.dumps(dict(status=report['status'], report=str(root / 'slicing-validation.json'),
        plates=[dict(file=row['file'], minutes=round(row['seconds'] / 60, 1),
                     grams=round(sum(f['total_used_g'] for f in row['filaments']), 1),
                     support=row['support']) for row in report['plates']]), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
