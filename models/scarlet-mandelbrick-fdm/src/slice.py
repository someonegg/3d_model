"""Slice the actual multipart color project on its original plate."""
import json
from pathlib import Path

from tools.slicing import (audit_files, configure_slicing, model_directory, save_report,
                           slicing_parser, slicing_workspace, source_hashes)

HERE = Path(__file__).resolve().parents[1]


def main():
    args = slicing_parser(HERE, 'scarlet-mandelbrick-slicing').parse_args()
    config = json.loads((HERE/'slicing.json').read_text())
    root = slicing_workspace(HERE, args.output_dir)
    source = model_directory(HERE)
    files = ['scarlet-mandelbrick.3mf']
    inputs = source_hashes(source, files)
    if configure_slicing(args, root, source, files, inputs, config):
        return
    expected = dict(config['overrides'], filament_colour=config['colors'],
                    filament_type=['PLA']*4)
    report = audit_files(args.studio, root, source, files, inputs, arrange=config['arrange'],
                         expected=expected, collect_only=args.collect_only)
    save_report(root, dict(status='complete', **report), source, inputs)
    print(json.dumps(report['plates'], ensure_ascii=False))


if __name__ == '__main__':
    main()
