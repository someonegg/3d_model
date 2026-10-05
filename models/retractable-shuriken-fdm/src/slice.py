"""Optional local P2S audit, kept independent of reproducible geometry builds."""
import json
from pathlib import Path
import re

from geometry import HERE
from tools.slicing import (
    audit_files,
    configure_slicing,
    model_directory,
    save_report,
    slicing_parser,
    slicing_workspace,
    source_hashes,
)
from tools.slicing_geometry import check_archive_geometry

SLICING = json.loads((Path(__file__).resolve().parents[1] / 'slicing.json').read_text())


def main():
    parser = slicing_parser(HERE, 'retractable-shuriken-slicing')
    args = parser.parse_args()
    root = slicing_workspace(HERE, args.output_dir)
    source = model_directory(HERE)
    files = ('all-parts.stl',)
    inputs = source_hashes(source, (*files, 'assembly.json'))
    if configure_slicing(args, root, source, files, inputs, SLICING):
        return
    def check(archive, config, gcode, plate, path):
        check_archive_geometry(archive, path)
        version = re.search(r'^;\s*BambuStudio\s+(\d+(?:\.\d+){2,3})\s*$', gcode, re.M)
        return dict(archive_geometry_matches=True,
                    gcode_producer_version=version.group(1) if version else None)

    common = audit_files(args.studio, root, source, files, inputs, arrange=SLICING['arrange'],
                         expected=SLICING['expected'],
                         callback=check, collect_only=args.collect_only)
    versions = {row['gcode_producer_version'] for row in common['plates']}
    if len(versions) == 1 and None not in versions:
        common['software'] = f'Bambu Studio {versions.pop()}'
        common['software_version_source'] = 'Audited G-code header in 3MF archive'
    report = dict(status='complete', printer='Bambu Lab P2S', nozzle_mm=.4, layer_mm=.2,
                  first_layer_mm=.2, supports=False, **common)
    save_report(root, report, source, inputs)
    print(json.dumps({key: report[key] for key in ('status', 'printer', 'software')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
