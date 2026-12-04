"""Conservative 20-character preflight for WeChat image-post titles.

Counts Unicode code points, including letters, punctuation, digits and spaces.
Complex emoji and platform-specific grapheme handling may differ; avoid them
or leave additional headroom when preparing publication titles.
"""

import argparse
import sys
from pathlib import Path

if __package__ in ("", None):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from router.content import MAX_TITLE_CHARS, count_title_characters, is_publishable_title


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("titles", nargs="+", help="One or more quoted candidate titles")
    args = parser.parse_args()

    all_pass = True
    for title in args.titles:
        passed = is_publishable_title(title)
        all_pass = all_pass and passed
        status = "PASS" if passed else "FAIL"
        print(f"{status} {count_title_characters(title)}/{MAX_TITLE_CHARS} {title}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
