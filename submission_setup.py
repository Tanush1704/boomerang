"""Stage A launcher. Review requires only the standard library. Linux x86-64 for uv."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import time
import urllib.request
import zipfile

BASE = Path(__file__).resolve().parent
PYTHON = "3.12.14"
WHEEL = ("https://files.pythonhosted.org/packages/3d/aa/"
         "26d64642d808de4a652579ef950d7cd2d37f080a8babf9c67c6b75fc4c3f/"
         "uv-0.13.9-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl")
UV_SHA = "d7f459fe4fd247d830351c75686d3996ace3c6f3f728eb0e85a30b7ada0cef19"
PINS = {
    "FINAL_RESULTS.json": "ef4a47ddca93d87940850adabb3f8d3698660e3ef39d8d9e52a2e3926b5f6400",
    "FROZEN.sha256": "ef89c70f08419337689222df7dbdde64abb7232f76e39edb9082c3d02df05cfe",
    "submission.py": "08d658f087da0f9b51bf510514ecb5b7d5e965b8e1380b2d3e5db66a63fdcdba",
    "eda.py": "13176bf44ce2b5172445fd98567b687102be286d25194de1ad7ec653677a6348",
    "requirements-submission.lock": "4985a9f4e5e6b7d6348615508b3a71630b5b188cd30fb910dd628a1bd97fd18d",
}


def check(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"SHA-256 mismatch: {path}")


def review():
    path = BASE / "FINAL_RESULTS.json"
    check(path, PINS[path.name])
    print("Previously verified research outputs | no new evaluation")
    tables = json.loads(path.read_text())["tables"]
    for name, raw in tables.items():
        print(name, len(list(csv.DictReader(io.StringIO(raw)))), "rows")
    print(tables["performance"].splitlines()[0])
    for row in tables["performance"].splitlines():
        if row.startswith("Household,"):
            print(row)


def stage(work, archive=None):
    # Only copy authenticated inputs. Never copy an existing model, lock or results directory.
    check(BASE / "FROZEN.sha256", PINS["FROZEN.sha256"])
    manifest = {name: digest for digest, name in
                (line.split("  ") for line in (BASE / "FROZEN.sha256").read_text().splitlines())}
    for name, digest in {**PINS, **manifest}.items():
        if not name.startswith("data/"):
            check(shutil.copyfile(BASE / name, work / name), digest)
    if archive is not None:
        name = "data/raw/archive.zip"
        target = work / name
        target.parent.mkdir(parents=True)
        check(shutil.copyfile(archive, target), manifest[name])


def bootstrap(work, run):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("Run this pinned build on Linux x86-64 (Colab CPU).")
    wheel = work / "uv.whl"
    with urllib.request.urlopen(WHEEL, timeout=90) as response, wheel.open("wb") as out:
        shutil.copyfileobj(response, out)
    check(wheel, UV_SHA)
    uv = work / "uv"
    with zipfile.ZipFile(wheel) as z:
        uv.write_bytes(z.read("uv-0.13.9.data/scripts/uv"))
    uv.chmod(0o700)
    run(uv, "--version")
    run(uv, "venv", "--managed-python", "--python", PYTHON, ".runtime")
    python = work / ".runtime/bin/python"
    run(uv, "pip", "sync", "--python", python, "--only-binary", ":all:",
        "requirements-submission.lock")
    run(uv, "pip", "check", "--python", python)
    run(python, "-c", f"""
import platform, importlib.metadata as md
from pathlib import Path
assert platform.python_version() == '{PYTHON}'
for line in Path('requirements-submission.lock').read_text().splitlines():
    package, version = line.split('==')
    assert md.version(package) == version, package
import submission, matplotlib.pyplot, kagglehub, duckdb
assert duckdb.sql('select 1').fetchall() == [(1,)]
print('SETUP OK | Python', platform.python_version(), '| locked dependencies verified')
""")
    return python


def isolated(archive):
    import resource
    start = time.monotonic()
    work = Path(tempfile.mkdtemp(prefix="boomerang-")).resolve()
    print("Host Python", platform.python_version(), "| fresh workspace", work, flush=True)
    stage(work, archive)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("PYTHON", "UV_", "VIRTUAL_ENV"))}
    env.update(UV_PYTHON_INSTALL_DIR=str(work / "interpreters"), UV_NO_CONFIG="1",
               UV_CACHE_DIR=str(work / "cache"), MPLCONFIGDIR=str(work / "mpl"),
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="2", MPLBACKEND="Agg",
               TMPDIR=str(work))

    def run(*cmd):
        subprocess.run(cmd, cwd=work, env=env, check=True)

    python = bootstrap(work, run)
    print("Setup seconds", round(time.monotonic()-start, 1), flush=True)
    if archive is not None:
        run(python, "-c", """
import submission
tables = submission.execute()
assert len(tables) == 7
print('REPRODUCTION OK | seven tables within Phase 12 verification tolerances')
""")
    print("Elapsed seconds", round(time.monotonic()-start, 1),
          "| peak child RSS KiB", resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    print("Temporary files retained for inspection. Discard this workspace after review:", work)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--check", action="store_true", help="test setup only, no data")
    options.add_argument("--reproduce", type=Path, metavar="ORIGINAL_ZIP",
                         help="explicitly rebuild and evaluate the fixed pipeline in a new workspace")
    args = parser.parse_args()
    if args.check or args.reproduce is not None:
        isolated(args.reproduce)
    else:
        review()


if __name__ == "__main__":
    main()
