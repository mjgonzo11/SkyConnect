"""Initialize storage and optionally load the Miami fixtures."""

import argparse

from skyconnect.config import Settings
from skyconnect.data.database import initialize
from skyconnect.data.seed import seed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", action="store_true", help="Load fictional Miami fixtures.")
    options = parser.parse_args()
    settings = Settings.from_environment()
    initialize(settings)
    if options.seed:
        seed(settings)
    print(f"Operational database: {settings.operational_db}")
    print(f"Historical database: {settings.historical_db}")


if __name__ == "__main__":
    main()
