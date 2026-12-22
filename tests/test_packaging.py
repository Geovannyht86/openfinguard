"""Build the sdist and wheel, install the wheel in a fresh virtualenv and run it."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

import pytest

from openfinguard import __version__

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.packaging


@pytest.fixture(scope="module")
def dist(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    subprocess.run(
        [sys.executable, "-m", "build", "--outdir", str(out), str(ROOT)],
        check=True,
        capture_output=True,
        text=True,
    )
    return out


def test_artifacts_are_built(dist):
    names = sorted(p.name for p in dist.iterdir())
    assert names == [
        f"openfinguard-{__version__}-py3-none-any.whl",
        f"openfinguard-{__version__}.tar.gz",
    ]


def test_wheel_contents(dist):
    wheel = next(dist.glob("*.whl"))
    with zipfile.ZipFile(wheel) as zf:
        names = set(zf.namelist())
        metadata = zf.read(f"openfinguard-{__version__}.dist-info/METADATA").decode()
    assert "openfinguard/py.typed" in names
    assert "openfinguard/adapters/postgres.py" in names
    assert not any(n.startswith(("tests/", "examples/")) for n in names)
    assert "License-Expression: Apache-2.0" in metadata
    assert "Requires-Dist: psycopg" in metadata and "extra == 'postgres'" in metadata
    # The core must stay dependency-free.
    assert [
        line
        for line in metadata.splitlines()
        if line.startswith("Requires-Dist") and "extra ==" not in line
    ] == []


def test_wheel_installs_and_runs_in_clean_venv(dist, tmp_path):
    env_dir = tmp_path / "venv"
    venv.EnvBuilder(with_pip=True).create(env_dir)
    bindir = env_dir / ("Scripts" if os.name == "nt" else "bin")
    python = bindir / "python"
    wheel = next(dist.glob("*.whl"))
    subprocess.run(
        [str(python), "-m", "pip", "install", "--no-deps", "--quiet", str(wheel)],
        check=True,
        capture_output=True,
    )
    exe = shutil.which("openfinguard", path=str(bindir))
    assert exe is not None
    clean_env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    version = subprocess.run(
        [exe, "--version"], check=True, capture_output=True, text=True, env=clean_env, cwd=tmp_path
    )
    assert version.stdout.strip() == f"openfinguard {__version__}"
    demo = subprocess.run(
        [exe, "demo", "--format", "json"],
        capture_output=True,
        text=True,
        env=clean_env,
        cwd=tmp_path,
    )
    assert demo.returncode == 0, demo.stderr
    assert "PASSED" in demo.stderr
    # psycopg is not installed: the core works, the adapter explains how to get it.
    mapping = tmp_path / "m.toml"
    mapping.write_text('[collections.postings]\ntable="t"\ncolumns={id="id"}\n')
    pg = subprocess.run(
        [exe, "audit", "--postgres", str(mapping)],
        capture_output=True,
        text=True,
        env={**clean_env, "OPENFINGUARD_DSN": "dbname=x"},
        cwd=tmp_path,
    )
    assert pg.returncode == 3
    assert "pip install 'openfinguard[postgres]'" in pg.stderr
