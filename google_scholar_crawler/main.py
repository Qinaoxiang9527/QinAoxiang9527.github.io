"""Refresh the public citation snapshot without touching the website source."""

import argparse
import json
from pathlib import Path

from collector import refresh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/gs_data.json"))
    args = parser.parse_args()
    config_path = Path(__file__).resolve().parents[1] / "_data/scholar.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    snapshot = refresh(config["profile_id"], args.output)
    print(f"Saved {len(snapshot['publications'])} publications; "
          f"total citations: {snapshot['citedby']}; updated: {snapshot['updated']}")


if __name__ == "__main__":
    main()
