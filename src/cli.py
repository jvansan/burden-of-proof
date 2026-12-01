import json
import sys
import time

from claim_checker.service import check_claim


def main() -> None:
    claim = " ".join(sys.argv[1:]) or "creatine improves memory"
    start = time.time()
    verdict = check_claim(claim)
    print(json.dumps(verdict.model_dump(), indent=2))
    print(f"\n{time.time() - start:.1f}s", file=sys.stderr)


if __name__ == "__main__":
    main()
