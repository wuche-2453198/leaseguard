"""Prove each team can start and test with the other two source trees absent."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PHOTO = Path("DESIGN/ui/leaseline/png/ll-demo-movein-floor.jpg")
SOURCES = {
    "frontend": ["web"],
    "backend": [
        "leaseguard",
        "tests/conftest.py",
        "tests/backend",
        "tests/ledger",
        "tests/materials",
    ],
    "agent": ["agent"],
}


def verify(layer):
    with TemporaryDirectory(prefix="leaseguard-" + layer + "-") as temp:
        target = Path(temp) / "IMPLEMENTATION"
        target.mkdir()
        for name in ["contracts", "pyproject.toml", "dev.py", *SOURCES[layer]]:
            src = ROOT / name
            if src.is_dir():
                shutil.copytree(
                    src,
                    target / name,
                    ignore=shutil.ignore_patterns(
                        "node_modules",
                        "dist",
                        "test-results",
                        "__pycache__",
                        ".pytest_cache",
                        ".ruff_cache",
                    ),
                )
            else:
                (target / name).parent.mkdir(exist_ok=True)
                shutil.copyfile(src, target / name)
        if layer != "agent":
            dest = target.parent / PHOTO
            dest.parent.mkdir(parents=True)
            shutil.copyfile(ROOT.parent / PHOTO, dest)

        def run(*command):
            print(layer, *command, flush=True)
            subprocess.run(command, cwd=target, check=True)

        if layer == "frontend":
            npm = shutil.which("npm")
            if not npm:
                sys.exit("Node.js and npm required")
            run(npm, "--prefix", "web", "ci", "--ignore-scripts", "--no-fund", "--no-audit")
            run(npm, "--prefix", "web", "run", "test:frontend")
        else:
            if layer == "agent":
                run(sys.executable, "-E", "-m", "agent", "--sample", "negative")
            run(
                sys.executable,
                "-I",
                "-m",
                "pytest",
                "-q",
                "agent/tests" if layer == "agent" else "tests",
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("layer", choices=[*SOURCES, "all"], default="all", nargs="?")
    selected = parser.parse_args().layer
    for layer in SOURCES if selected == "all" else [selected]:
        verify(layer)
