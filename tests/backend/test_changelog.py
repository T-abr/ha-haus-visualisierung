"""CHANGELOG-Einträge aus changelog.d/: Prüfen, Zusammenfassen und Einfügen beim Versionssprung."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
COMP = "custom_components/haus_visualisierung"

CHANGELOG = """# Changelog – Haus Visualisierung

Einleitung.

## Unveröffentlicht

### Behoben
- Alter Eintrag aus dem CHANGELOG.

## 1.0.0 – 2026-01-01

### Neu
- Erste Version.
"""


def _kopie(tmp_path: Path, changelog: str = CHANGELOG) -> Path:
    """Minimales Repo mit den Skripten und allen Dateien, die die Version tragen."""
    shutil.copytree(ROOT / "scripts", tmp_path / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / COMP / "frontend/modules").mkdir(parents=True)
    (tmp_path / COMP / "manifest.json").write_text(json.dumps({"version": "1.0.0"}), encoding="utf-8")
    (tmp_path / COMP / "const.py").write_text('VERSION = "1.0.0"\n', encoding="utf-8")
    (tmp_path / COMP / "frontend/modules/version.js").write_text('const VERSION = "1.0.0";\n', encoding="utf-8")
    (tmp_path / "README.md").write_text("# Haus Visualisierung 1.0.0\n", encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    (tmp_path / "changelog.d").mkdir()
    (tmp_path / "changelog.d/README.md").write_text("# Erklärung, wird nicht übernommen\n", encoding="utf-8")
    return tmp_path


def _run(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=repo, capture_output=True, text=True)


def test_bump_fasst_dateien_zusammen(tmp_path):
    repo = _kopie(tmp_path)
    (repo / "changelog.d/b-thema.md").write_text("### Tests\n- Test B.\n\n### Neu\n- Neu B.\n", encoding="utf-8")
    (repo / "changelog.d/a-thema.md").write_text("### Neu\n- Neu A.\n  - Unterpunkt A.\n", encoding="utf-8")
    (repo / "changelog.d/performance.md").write_text("### Performance\n| a | b |\n|---|---|\n", encoding="utf-8")
    r = _run(repo, "scripts/bump_version.py", "minor")
    assert r.returncode == 0, r.stdout + r.stderr
    text = (repo / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## Unveröffentlicht" not in text
    neu = text.split("## 1.1.0 – ", 1)[1].split("\n## 1.0.0", 1)[0]
    assert neu.index("### Neu") < neu.index("### Behoben") < neu.index("### Performance") < neu.index("### Tests")
    assert "- Neu A.\n  - Unterpunkt A.\n- Neu B." in neu
    assert "- Alter Eintrag aus dem CHANGELOG." in neu
    assert "Erklärung" not in text
    assert text.startswith("# Changelog – Haus Visualisierung\n\nEinleitung.\n\n## 1.1.0 – ")
    assert "## 1.0.0 – 2026-01-01\n\n### Neu\n- Erste Version.\n" in text
    assert sorted(p.name for p in (repo / "changelog.d").iterdir()) == ["README.md"]
    assert json.loads((repo / COMP / "manifest.json").read_text())["version"] == "1.1.0"
    # Release-Beschreibung findet den neuen Abschnitt
    r = _run(repo, "scripts/release_notes.py", "1.1.0")
    assert r.returncode == 0 and "- Neu B." in r.stdout


def test_bump_ohne_unveroeffentlicht(tmp_path):
    repo = _kopie(tmp_path, CHANGELOG.replace("## Unveröffentlicht\n\n### Behoben\n- Alter Eintrag aus dem CHANGELOG.\n\n", ""))
    (repo / "changelog.d/x.md").write_text("### Behoben\n- Fehler X.\n", encoding="utf-8")
    r = _run(repo, "scripts/bump_version.py", "patch", "--immer")
    assert r.returncode == 0, r.stdout
    assert "::warning::" in r.stdout  # Performance fehlt
    text = (repo / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Einleitung.\n\n## 1.0.1 – " in text and "### Behoben\n- Fehler X.\n\n## 1.0.0" in text


def test_bump_ohne_performance_bricht_ab(tmp_path):
    repo = _kopie(tmp_path)
    (repo / "changelog.d/x.md").write_text("### Neu\n- X.\n", encoding="utf-8")
    r = _run(repo, "scripts/bump_version.py", "patch")
    assert r.returncode == 1 and "Performance" in r.stdout
    assert (repo / "changelog.d/x.md").exists()
    assert (repo / "CHANGELOG.md").read_text(encoding="utf-8") == CHANGELOG


def test_fehlerhafte_datei(tmp_path):
    repo = _kopie(tmp_path)
    (repo / "changelog.d/kaputt.md").write_text("Text ohne Überschrift\n## Version\n### Sonstiges\n- x\n### Neu\n", encoding="utf-8")
    r = _run(repo, "scripts/changelog.py", "--pruefen")
    assert r.returncode == 1
    for teil in ("vor der ersten Überschrift", "nicht „##“", "„### Sonstiges“", "„### Neu“ ist leer"):
        assert teil in r.stdout
    assert _run(repo, "scripts/check_version.py").returncode == 1
    r = _run(repo, "scripts/bump_version.py", "patch", "--immer")
    assert r.returncode == 1
    assert (repo / "changelog.d/kaputt.md").exists()


def test_beta_zaehlt_nach_tags(tmp_path):
    repo = _kopie(tmp_path)
    (repo / "changelog.d/x.md").write_text("### Neu\n- X.\n", encoding="utf-8")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "Start"]):
        subprocess.run([*git, *args], cwd=repo, check=True)
    # Betas anderer Zielversionen zählen nicht mit, 10 kommt nach 9
    for tag in ("v1.0.0", "v1.0.1-beta.4", "v1.1.0-beta.9", "v1.1.0-beta.10"):
        subprocess.run([*git, "tag", tag], cwd=repo, check=True)
    r = _run(repo, "scripts/bump_version.py", "minor", "--beta", "--immer")
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads((repo / COMP / "manifest.json").read_text())["version"] == "1.1.0-beta.11"
    assert _run(repo, "scripts/check_version.py").returncode == 0
    r = _run(repo, "scripts/release_notes.py")
    assert r.returncode == 0 and "- X." in r.stdout
    # main unverändert: eine andere Zielversion beginnt bei 1, eine veröffentlichte bekommt keine Beta mehr
    subprocess.run([*git, "checkout", "-q", "."], cwd=repo, check=True)
    assert "→ 2.0.0-beta.1" in _run(repo, "scripts/bump_version.py", "major", "--beta", "--immer").stdout
    subprocess.run([*git, "checkout", "-q", "."], cwd=repo, check=True)
    subprocess.run([*git, "tag", "v1.1.0"], cwd=repo, check=True)
    r = _run(repo, "scripts/bump_version.py", "minor", "--beta", "--immer")
    assert r.returncode == 1 and "schon veröffentlicht" in r.stderr


def test_repo_eintraege_gueltig():
    r = _run(ROOT, "scripts/changelog.py", "--pruefen")
    assert r.returncode == 0, r.stdout
