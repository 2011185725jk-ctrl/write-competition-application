"""Rebuild the public search from original pinned PDF files, excluding private data."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.awards.build import build
from tools.brand import MARK
from tools.build_trial import cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", required=True, type=Path, help="Directory containing rosters/")
    options = parser.parse_args()
    build(list(cases()), MARK, options.library)


if __name__ == "__main__":
    main()
