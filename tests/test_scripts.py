import subprocess
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "setup_bq_sandbox.sh"


def test_sandbox_script_has_valid_bash_syntax():
    result = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True)

    assert result.returncode == 0, result.stderr


def test_sandbox_script_fails_without_gcp_project():
    result = subprocess.run(["bash", str(SCRIPT)], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})

    assert result.returncode != 0
    assert "Define GCP_PROJECT en .env" in result.stderr


def test_sandbox_script_uses_expiration_below_sandbox_limit():
    # El sandbox borra tablas a los 60 días; la expiración explícita debe ser menor.
    assert "55 * 24 * 3600" in SCRIPT.read_text()


def test_sandbox_script_avoids_commands_denied_by_project_policy():
    # .claude/settings.json prohíbe gcloud billing y gcloud services enable; el script no debe saltarse esa política.
    text = SCRIPT.read_text()

    assert "gcloud billing" not in text
    assert "gcloud services enable" not in text
