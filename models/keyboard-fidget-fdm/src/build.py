import json
from pathlib import Path
from tools.fidget.build import main

if __name__ == "__main__":
    main(
        json.loads(
            (Path(__file__).resolve().parents[1] / "parameters.json").read_text()
        )
    )
