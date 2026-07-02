"""CLI script to validate the knowledge base index."""

import argparse
import json
import sys

from shinobirag.core.config import get_settings
from shinobirag.core.logging import setup_logging
from shinobirag.pipeline.validation.kb_validator import KBValidator


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate ShinobiRAG knowledge base")
    parser.add_argument("--json", action="store_true", help="Print full JSON report")
    args = parser.parse_args()

    settings = get_settings()
    setup_logging(settings)

    validator = KBValidator(settings)
    report = validator.validate_and_save()

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if not report.get("index_ready"):
            print(f"Validation failed: {report.get('error', 'unknown error')}")
            return 1

        print("Knowledge Base Validation Report")
        print("=" * 40)
        print(f"Total chunks: {report.get('total_chunks', 0)}")
        print(f"Characters indexed: {report.get('characters_indexed', 0)}")
        print(f"Jutsu indexed: {report.get('jutsu_indexed', 0)}")
        print(f"Villages indexed: {report.get('villages_indexed', 0)}")
        print(f"Organizations indexed: {report.get('organizations_indexed', 0)}")
        print(f"Timeline events indexed: {report.get('timeline_events_indexed', 0)}")
        print(f"Coverage: {report.get('coverage', 0)}%")
        missing = report.get("missing_important_entities", [])
        if missing:
            print(f"\nMissing important entities ({report.get('missing_count', 0)}):")
            for item in missing[:20]:
                print(f"  - {item['entity']} ({item['category']})")
            if len(missing) > 20:
                print(f"  ... and {len(missing) - 20} more")

    return 0 if report.get("index_ready") else 1


if __name__ == "__main__":
    sys.exit(main())
