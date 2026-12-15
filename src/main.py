"""Stage 1: configuration."""
import argparse
from dataclasses import asdict
import sys
from src.config import load_config


def main():
    """Read and print settings."""
    parser = argparse.ArgumentParser()
    parser.add_argument("-c", "--config", default="configs/junit.toml")
    args = parser.parse_args()
    try:
        for key, value in asdict(load_config(args.config)).items():
            print(f"{key}={value}")
    except (OSError, ValueError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
