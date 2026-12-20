import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def run_env_step(tmp_path, env_text=None):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "dev-up.sh").write_text((ROOT / "scripts" / "dev-up.sh").read_text())
    (tmp_path / ".env.example").write_text((ROOT / ".env.example").read_text())
    if env_text is not None:
        (tmp_path / ".env").write_text(env_text)
    result = subprocess.run(
        ["bash", str(tmp_path / "scripts" / "dev-up.sh")], capture_output=True, text=True,
        env={**os.environ, "DEV_UP_ENV_ONLY": "1"}, cwd=tmp_path,
    )
    values = {}
    for line in (tmp_path / ".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            key, _, value = line.partition("=")
            values[key] = value
    return result, values


@pytest.mark.skipif(os.name == "nt", reason="bash script")
def test_fresh_env_gets_working_defaults_and_a_secret(tmp_path):
    result, values = run_env_step(tmp_path)

    assert result.returncode == 0
    assert values["DATABASE_URL"].startswith("postgresql+psycopg://") and "@postgres:" in values["DATABASE_URL"]
    assert values["OLLAMA_URL"] == "http://host.docker.internal:11434"
    assert values["APP_ENV"] == "local" and len(values["AUTH_SECRET"]) >= 32
    assert values["AUTH_SECRET"] not in result.stdout + result.stderr


@pytest.mark.skipif(os.name == "nt", reason="bash script")
def test_existing_values_are_never_overwritten(tmp_path):
    existing = "APP_ENV=local\nDATABASE_URL=postgresql://mine\nOLLAMA_URL=http://my-ollama:1\nAUTH_SECRET=" + "k" * 40 + "\nANTHROPIC_API_KEY=sk-ant-keep\n"

    result, values = run_env_step(tmp_path, existing)

    assert result.returncode == 0
    assert values["DATABASE_URL"] == "postgresql://mine" and values["OLLAMA_URL"] == "http://my-ollama:1"
    assert values["AUTH_SECRET"] == "k" * 40 and values["ANTHROPIC_API_KEY"] == "sk-ant-keep"
