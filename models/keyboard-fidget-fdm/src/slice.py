from pathlib import Path
from tools.slicing import audit_files, model_directory
from tools.fidget.slicing import run


def main():
    run(Path(__file__).resolve().parents[1], model_directory, audit_files)


if __name__ == "__main__":
    main()
