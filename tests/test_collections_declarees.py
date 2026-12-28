"""Toute collection Ansible employée doit être déclarée dans `requirements.yml`.

Le catalogue Linux jumeau a payé ce contrôle au prix fort : trois collections y
étaient utilisées, aucune déclarée. Deux se trouvaient installées par hasard sur
la machine de développement, la troisième non, et un capstone échouait sur un
« rc=4, Stats : {} », le code « unreachable » d'Ansible, qui envoie chercher un
problème de réseau pendant que la cause est une dépendance absente.

Le même piège guettait ici : `shared/kubeadm-cluster.yml` appelle
`community.general.modprobe`, et le premier lab est passé sans que rien ne dise
que cette collection était requise.

Le contrôle porte sur ce que les fichiers **emploient**, pas sur ce que la
machine a d'installé : une suite qui passe parce que la machine est bien garnie
ne dit rien de celle du prochain qui clone.

Périmètre : `labs/` **et** `shared/`. Le socle est la particularité de ce
dépôt : il n'appartient à aucun lab, il est inclus par tous, et l'oublier
reviendrait à ne contrôler que la moitié du catalogue.

    pytest tests/test_collections_declarees.py -v
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent
REQUIREMENTS = RACINE / "requirements.yml"
SOURCES = ["labs", "shared"]

#: Un module en **position de clé** dans une tâche YAML :
#:
#:     - name: …
#:       community.general.modprobe:
#:
#: Chercher le motif n'importe où dans le texte ne marche pas : il remonterait
#: `net.ipv4.ip_forward`, `kubernetes.io/hostname` ou `lab.dsoxlab/cree-le`, qui
#: sont des sysctl, des labels et des annotations. Un garde-fou qui crie au loup
#: se fait désactiver, donc il ne regarde que là où un module peut se trouver.
QUALIFIE = re.compile(
    r"^\s*(?:-\s+)?([a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)\.[a-z][a-z0-9_]*\s*:",
    re.MULTILINE,
)

#: Fournie avec ansible-core, jamais à déclarer.
INTEGREE = {"ansible.builtin"}


def _declarees() -> set[str]:
    if not REQUIREMENTS.is_file():
        pytest.fail(
            "requirements.yml est absent : les collections employées ne sont "
            "déclarées nulle part, et leur absence se manifestera par un rc=4 "
            "qui ressemble à un problème de réseau."
        )
    return {_nom(entree) for entree in _entrees()}


def _entrees() -> list[object]:
    contenu = yaml.safe_load(REQUIREMENTS.read_text(encoding="utf-8")) or {}
    return list(contenu.get("collections") or [])


#: `https://github.com/<organisation>/<espace>.<collection>.git` : le nom de la
#: collection se lit au bout de l'URL de son dépôt.
NOM_DANS_URL = re.compile(r"/([a-z0-9_]+\.[a-z0-9_]+?)(?:\.git)?/?$")


def _nom(entree: object) -> str:
    source = entree["name"] if isinstance(entree, dict) else str(entree)
    trouve = NOM_DANS_URL.search(source)
    return trouve.group(1) if trouve else source


def _playbooks() -> list[Path]:
    trouves: list[Path] = []
    for source in SOURCES:
        racine = RACINE / source
        if racine.is_dir():
            trouves += list(racine.rglob("*.yaml")) + list(racine.rglob("*.yml"))
    return sorted(trouves)


def _employees() -> dict[str, set[str]]:
    """Rend {collection: {fichiers qui l'emploient}}."""
    trouvees: dict[str, set[str]] = {}
    for fichier in _playbooks():
        texte = fichier.read_text(encoding="utf-8", errors="replace")
        for nom in QUALIFIE.findall(texte):
            if nom in INTEGREE:
                continue
            trouvees.setdefault(nom, set()).add(str(fichier.relative_to(RACINE)))
    return trouvees


def test_il_y_a_des_playbooks_a_lire() -> None:
    """Garde-fou : sans lui, un parcours cassé rendrait la suite verte à vide."""
    assert _playbooks(), (
        f"aucun YAML trouvé sous {SOURCES} : la découverte est cassée, pas le catalogue"
    )


def test_le_socle_est_dans_le_perimetre() -> None:
    """Le socle est inclus par tous les labs : l'oublier ne contrôlerait rien.

    Il porte aujourd'hui le seul appel à une collection externe du dépôt. Si ce
    fichier sortait du parcours, le test principal passerait au vert sans avoir
    rien regardé, ce qui est la panne du harnais déguisée en succès.
    """
    socle = RACINE / "shared" / "kubeadm-cluster.yml"
    assert socle.is_file(), "shared/kubeadm-cluster.yml est introuvable : le socle a bougé."
    assert socle in _playbooks(), "le socle n'est pas dans le parcours du contrôle."


def test_toute_collection_employee_est_declaree() -> None:
    employees = _employees()
    declarees = _declarees()
    manquantes = {nom: f for nom, f in employees.items() if nom not in declarees}

    if manquantes:
        detail = "\n".join(
            f"  {nom} : employée par {min(fichiers)}"
            + (f" et {len(fichiers) - 1} autre(s)" if len(fichiers) > 1 else "")
            for nom, fichiers in sorted(manquantes.items())
        )
        pytest.fail(
            "Ces collections sont employées mais absentes de requirements.yml :\n"
            f"{detail}\n"
            "Sur une machine qui ne les a pas, l'échec se présentera comme un "
            "rc=4 « unreachable », pas comme une dépendance manquante."
        )


def test_aucune_collection_declaree_inutile() -> None:
    """Une déclaration qui ne sert plus fait installer pour rien, et ment sur
    ce dont le catalogue a besoin."""
    employees = set(_employees())
    inutiles = sorted(nom for nom in _declarees() if nom not in employees)

    assert not inutiles, (
        f"Ces collections sont déclarées mais employées nulle part : {inutiles}.\n"
        "Soit un lab qui les utilisait a été retiré, soit la déclaration a été "
        "faite par précaution : dans les deux cas elle se retire."
    )


#: Un commit Git complet : 40 caractères hexadécimaux.
COMMIT = re.compile(r"^[0-9a-f]{40}$")


def test_aucune_collection_ne_vient_de_galaxy() -> None:
    """Galaxy a été compromis en décembre 2026 : sources Git seulement.

    Chaque entrée nomme le dépôt Git de la collection (`type: git`) et
    l'épingle sur un commit complet. Une étiquette peut être déplacée, un
    commit non. Une entrée au nom seul (`- name: community.general`) partirait
    sur Galaxy, avec ou sans borne de version.
    """
    fautives = []
    for entree in _entrees():
        if not isinstance(entree, dict):
            fautives.append(f"{entree} : nom seul, installé depuis Galaxy")
            continue
        if entree.get("type") != "git":
            fautives.append(f"{entree.get('name')} : `type: git` absent")
        if not COMMIT.match(str(entree.get("version", ""))):
            fautives.append(f"{entree.get('name')} : version non épinglée sur un commit")
    assert _entrees(), "requirements.yml ne déclare aucune collection"
    assert not fautives, (
        "Collections qui ne viennent pas d'un dépôt Git épinglé :\n  "
        + "\n  ".join(fautives)
        + "\nInstaller avec `ansible-galaxy collection install -r "
        "requirements.yml --no-deps`, dépendances écrites dans le fichier."
    )
