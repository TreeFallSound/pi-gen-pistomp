#!/usr/bin/env python3
"""Record the installed versions of the image's selected custom packages."""

import json
from pathlib import Path
import subprocess
import sys


def main(names_path, versions_path):
    names_path = Path(names_path)
    packages = {}
    for name in names_path.read_text().splitlines():
        if not name or name in packages:
            continue
        result = subprocess.run(
            ["dpkg-query", "-W", "-f=${db:Status-Status}\t${Version}", name],
            capture_output=True, text=True, check=False,
        )
        status, separator, version = result.stdout.partition("\t")
        if result.returncode or status != "installed" or not separator or not version:
            print(f"WARNING: factory package {name} is not installed; omitting it", file=sys.stderr)
            continue
        packages[name] = version

    Path(versions_path).write_text(json.dumps(packages, indent=2) + "\n")
    names_path.write_text("".join(f"{name}\n" for name in packages))


if __name__ == "__main__":
    main(*sys.argv[1:])
