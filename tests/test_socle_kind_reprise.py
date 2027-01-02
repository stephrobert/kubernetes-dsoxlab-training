"""Le socle kind reprend un cluster dont les nœuds sont arrêtés, et ne livre jamais un kubeconfig vide.

Mesuré le 2027-01-02 sur l'hôte kind : le conteneur `boutique-control-plane`
était arrêté (code 137, tué). `kind get clusters` le listait toujours, donc
`shared/kind-cluster.yml` sautait la création. L'export du kubeconfig
échouait, mais sa tâche rendait 0 : `set -o pipefail` sans `set -e`, et le
`chmod` qui suit réussissait. Le fichier `/etc/kind/boutique.kubeconfig`
restait vide, kubectl retombait sur `localhost:8080`, et deux labs de la
campagne sortaient NON MESURABLE. Un apprenant dont l'hôte a manqué de mémoire
tombait sur la même impasse, sans message qui la nomme.

Ce module joue les fragments shell du socle pour de vrai, avec des `kind` et
`docker` factices sur le PATH :

- l'export rend une erreur quand `kind get kubeconfig` échoue, et quand il rend
  une sortie vide ;
- l'export réussit et écrit le fichier dans le cas nominal (sans ce témoin, un
  export qui échouerait toujours passerait les deux premiers tests) ;
- la reprise démarre les nœuds arrêtés du cluster nommé, et eux seuls ;
- la reprise est placée après la liste des clusters et avant l'export.

    pytest tests/test_socle_kind_reprise.py -v
"""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent
SOCLE = RACINE / "shared" / "kind-cluster.yml"
NOM = "boutique"


def _taches() -> list[dict]:
    return yaml.safe_load(SOCLE.read_text(encoding="utf-8"))


def _tache(debut_du_nom: str) -> dict:
    for t in _taches():
        if str(t.get("name", "")).startswith(debut_du_nom):
            return t
    raise AssertionError(f"tâche absente de {SOCLE.name} : {debut_du_nom!r}")


def _rang(debut_du_nom: str) -> int:
    for i, t in enumerate(_taches()):
        if str(t.get("name", "")).startswith(debut_du_nom):
            return i
    raise AssertionError(f"tâche absente de {SOCLE.name} : {debut_du_nom!r}")


def _script(tache: dict, dossier: Path) -> str:
    """Le shell de la tâche, rendu pour le cluster NOM et le dossier de test."""
    corps = tache["ansible.builtin.shell"]
    if isinstance(corps, dict):
        corps = corps["cmd"]
    corps = corps.replace("{{ kind_nom }}", NOM)
    return corps.replace("/etc/kind/", f"{dossier}/")


def _factice(dossier: Path, nom: str, corps: str) -> None:
    f = dossier / "bin" / nom
    f.parent.mkdir(exist_ok=True)
    f.write_text("#!/bin/bash\n" + corps, encoding="utf-8")
    f.chmod(f.stat().st_mode | stat.S_IXUSR)


def _jouer(script: str, dossier: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PATH=f"{dossier / 'bin'}:{os.environ['PATH']}")
    return subprocess.run(["/bin/bash", "-c", script], capture_output=True, text=True, env=env, check=False)


EXPORT = "Exporter le kubeconfig d'administration"
REPRISE = "Démarrer les nœuds arrêtés"


def test_export_echoue_si_kind_echoue(tmp_path: Path) -> None:
    _factice(tmp_path, "kind", 'echo "ERROR: failed to get kubeconfig" >&2; exit 1\n')
    r = _jouer(_script(_tache(EXPORT), tmp_path), tmp_path)
    assert r.returncode != 0, "l'export rend 0 alors que « kind get kubeconfig » a échoué"


def test_export_echoue_si_kubeconfig_vide(tmp_path: Path) -> None:
    _factice(tmp_path, "kind", "exit 0\n")
    r = _jouer(_script(_tache(EXPORT), tmp_path), tmp_path)
    assert r.returncode != 0, "l'export rend 0 en laissant un kubeconfig vide"


def test_export_nominal_ecrit_le_fichier(tmp_path: Path) -> None:
    _factice(tmp_path, "kind", 'echo "apiVersion: v1"\n')
    r = _jouer(_script(_tache(EXPORT), tmp_path), tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / f"{NOM}.kubeconfig").read_text() == "apiVersion: v1\n"


def test_reprise_demarre_les_noeuds_arretes_du_cluster(tmp_path: Path) -> None:
    journal = tmp_path / "docker.log"
    _factice(
        tmp_path,
        "docker",
        f'echo "$*" >> {journal}\n'
        'case "$*" in\n'
        f'  *"ps"*"io.x-k8s.kind.cluster={NOM}"*"status=exited"*) echo aaa111; echo bbb222 ;;\n'
        "  *ps*) : ;;\n"
        "esac\n",
    )
    r = _jouer(_script(_tache(REPRISE), tmp_path), tmp_path)
    assert r.returncode == 0, r.stderr
    appels = journal.read_text()
    assert "start aaa111 bbb222" in appels, appels


def test_reprise_ne_fait_rien_sans_noeud_arrete(tmp_path: Path) -> None:
    journal = tmp_path / "docker.log"
    _factice(tmp_path, "docker", f'echo "$*" >> {journal}\n')
    r = _jouer(_script(_tache(REPRISE), tmp_path), tmp_path)
    assert r.returncode == 0, r.stderr
    assert "start" not in journal.read_text()


def test_reprise_entre_la_liste_et_l_export() -> None:
    assert _rang("Lister les clusters kind existants") < _rang(REPRISE) < _rang(EXPORT)
    assert "kind_existants" in str(_tache(REPRISE).get("when", ""))


@pytest.mark.parametrize("debut", ["Attendre que les nœuds du cluster soient Ready"])
def test_attente_reessaie_le_temps_que_l_api_revienne(debut: str) -> None:
    t = _tache(debut)
    assert int(t.get("retries", 0)) >= 10 and "until" in t, "un nœud redémarré ne répond pas tout de suite"
