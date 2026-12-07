"""Match a concert program against a local score catalog in JSON."""

import argparse
import json
from pathlib import Path

from matching import reconcile


def main() -> None:
    """Read the input and print the catalog matches and review candidates."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON file containing catalog and program lists")
    args = parser.parse_args()
    try:
        results = reconcile(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(results))


if __name__ == "__main__":
    main()
