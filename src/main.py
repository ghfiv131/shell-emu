"""Stage 2: read direct Maven dependencies."""
import argparse
import sys
import xml.etree.ElementTree as ET
from src.config import load_config
from src.maven import MavenRepository


def main():
    """Load exact version and print direct dependencies."""
    parser = argparse.ArgumentParser()
    parser.add_argument("-c", "--config", default="configs/junit.toml")
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        root = f"{config.package}:{config.version}"
        print("\n".join(MavenRepository(config.repository).neighbors(root)))
    except (OSError, ValueError, ET.ParseError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
