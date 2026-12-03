"""Build the paper and certificates from source in an empty directory."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODES = ("open-cf", "closed-um")


def copy_sources(output):
    # The controls are fixed inputs, including their five-color comparison table.
    # The three result tables, Lean input, paper PDF and root inventory are outputs.
    excluded = {"checks/tables", "checks/candidate.json", "paper/paper.pdf", "MANIFEST.json"}
    def ignore(directory, names):
        base = Path(directory).relative_to(ROOT)
        return [name for name in names if name in {".git", ".lake", "__pycache__"}
                or (base / name).as_posix() in excluded]
    shutil.copytree(ROOT, output, dirs_exist_ok=True, ignore=ignore)


def rebuild(output):
    if output == ROOT or ROOT in output.parents:
        raise ValueError("choose an output directory outside the distribution")
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("output directory must be empty")
    copy_sources(output)
    paper = output / "paper"
    with tempfile.TemporaryDirectory() as temporary:
        env = dict(os.environ, SOURCE_DATE_EPOCH="1795910400")
        for _ in range(2):
            subprocess.run(["pdflatex", "-no-shell-escape", "-halt-on-error", "-interaction=nonstopmode",
                            f"-output-directory={temporary}", "paper.tex"], cwd=paper, env=env, check=True)
        shutil.copyfile(Path(temporary) / "paper.pdf", paper / "paper.pdf")
    checks = output / "checks"
    def run(*args):
        subprocess.run([sys.executable, "-B", *args], cwd=checks, check=True)
    run("generate.py", "tables/open-um4")
    for mode in MODES:
        run("generate_outer.py", mode, "3", "outer", f"tables/{mode}3")
    run("convert.py", "tables/open-um4/closure.json.gz", "tables/open-um4/closure-dag.txt", "candidate.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    rebuild(cli.parse_args().output.resolve())
