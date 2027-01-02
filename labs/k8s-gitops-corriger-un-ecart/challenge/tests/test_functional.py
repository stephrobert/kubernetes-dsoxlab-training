"""test_functional.py : k8s-gitops-corriger-un-ecart

Ces tests lisent le dépôt Git nu que suit Argo CD, l'Application ciel et ce
qui tourne dans le namespace ciel. Ils ne lisent jamais les commandes tapées.

La préparation laisse ciel avec trois écarts : sa synchronisation automatique
est retirée, elle tourne en 6 exemplaires posés à la main quand Git en dit 2,
et un commit qui retire l'annonce de l'éclipse n'a jamais été appliqué. Les
cinq tests échouent donc tous avant le travail.
"""

from __future__ import annotations

import json

import pytest
import yaml

from conftest import lab_host, lab_target_host, message

K = "sudo kubectl --kubeconfig /etc/kind/lab.kubeconfig"
DEPOT = "/srv/git/planetarium.git"
NS = "ciel"


@pytest.fixture(scope="module")
def host():
    return lab_host(lab_target_host("k8s-kind.lab"))


def _json(host, commande: str) -> dict:
    res = host.run(commande)
    if res.rc != 0 or not res.stdout.strip():
        return {}
    return json.loads(res.stdout)


def _application(host) -> dict:
    return _json(host, f"{K} -n argocd get applications.argoproj.io ciel -o json")


def _tete_du_depot(host) -> str:
    return host.run(f"sudo git --git-dir={DEPOT} rev-parse main").stdout.strip()


def _exemplaires_dans_git(host):
    res = host.run(f"sudo git --git-dir={DEPOT} show main:ciel/deployment.yaml")
    if res.rc != 0:
        return None
    try:
        return (yaml.safe_load(res.stdout) or {}).get("spec", {}).get("replicas")
    except yaml.YAMLError:
        return None


# ----------------------------------------------------------------------
# 1. Le nombre voulu est écrit dans Git, sur la branche que suit Argo CD.
# ----------------------------------------------------------------------
def test_le_depot_demande_quatre_exemplaires(host):
    vu = _exemplaires_dans_git(host)
    assert vu == 4, message(
        en=f"On the main branch of the repository, ciel/deployment.yaml asks for {vu} copies. Expected 4, "
        "written in the file, committed and pushed: a commit that stays in your clone is not read by Argo CD.",
        fr=f"Sur la branche main du dépôt, ciel/deployment.yaml demande {vu} exemplaires. Attendu 4, écrit "
        "dans le fichier, commité et poussé : un commit resté dans votre clone, Argo CD ne le lit pas.",
    )


# ----------------------------------------------------------------------
# 2. La production est conforme à Git.
# ----------------------------------------------------------------------
def test_la_production_est_conforme_au_depot(host):
    deploiement = _json(host, f"{K} -n {NS} get deployment ciel -o json")
    voulu = deploiement.get("spec", {}).get("replicas")
    prets = deploiement.get("status", {}).get("readyReplicas", 0)
    synchro = _application(host).get("status", {}).get("sync", {}).get("status", "absente")
    assert voulu == 4 and prets == 4 and synchro == "Synced", message(
        en=f"In the ciel namespace, the Deployment asks for {voulu} copies and {prets} are ready; Argo CD "
        f"reports the application {synchro}. Expected 4 ready copies and Synced. Argo CD reads the repository "
        "every two minutes or so: if you have just pushed, wait and check again.",
        fr=f"Dans le namespace ciel, le Deployment demande {voulu} exemplaires et {prets} sont prêts ; Argo CD "
        f"dit l'application {synchro}. Attendu 4 exemplaires prêts et Synced. Argo CD relit le dépôt environ "
        "toutes les deux minutes : si vous venez de pousser, attendez et relancez la vérification.",
    )


# ----------------------------------------------------------------------
# 3. L'agent applique les commits et corrige seul les écarts.
# ----------------------------------------------------------------------
def test_la_correction_des_ecarts_est_active(host):
    auto = _application(host).get("spec", {}).get("syncPolicy", {}).get("automated")
    actif = isinstance(auto, dict) and auto.get("enabled", True) is not False
    corrige = actif and auto.get("selfHeal") is True
    assert corrige, message(
        en="The ciel Application "
        + ("does not sync automatically" if not actif else "syncs automatically, but does not correct manual changes")
        + ". Expected both, set in its syncPolicy. The manifest is in ~/argocd/ciel.yaml.",
        fr="L'Application ciel "
        + ("ne se synchronise pas toute seule" if not actif else "se synchronise toute seule, mais ne corrige pas les modifications faites à la main")
        + ". Attendu les deux, réglés dans sa syncPolicy. Le manifeste est dans ~/argocd/ciel.yaml.",
    )


# ----------------------------------------------------------------------
# 4. Ce que le dépôt ne porte plus a quitté le cluster.
# ----------------------------------------------------------------------
def test_l_annonce_retiree_du_depot_a_disparu(host):
    dans_git = host.run(f"sudo git --git-dir={DEPOT} cat-file -e main:ciel/annonce-eclipse.yaml").rc == 0
    dans_cluster = host.run(f"{K} -n {NS} get configmap annonce-eclipse").rc == 0
    assert not dans_git and not dans_cluster, message(
        en="The eclipse announcement is "
        + ("still in the repository" if dans_git else "no longer in the repository")
        + (", and still in the cluster" if dans_cluster else ", and gone from the cluster")
        + ". Expected it in neither. An object removed from Git stays until Argo CD is allowed to delete it.",
        fr="L'annonce de l'éclipse est "
        + ("encore dans le dépôt" if dans_git else "sortie du dépôt")
        + (", et toujours dans le cluster" if dans_cluster else ", et partie du cluster")
        + ". Attendu ni l'un ni l'autre. Un objet retiré de Git reste tant qu'Argo CD n'a pas le droit de le supprimer.",
    )


# ----------------------------------------------------------------------
# 5. Le dépôt et l'agent sont sur le même commit.
# ----------------------------------------------------------------------
def test_argo_cd_a_applique_le_dernier_commit(host):
    tete = _tete_du_depot(host)
    operation = _application(host).get("status", {}).get("operationState", {})
    applique = operation.get("syncResult", {}).get("revision", "")
    phase = operation.get("phase", "aucune")
    assert tete and applique == tete and phase == "Succeeded", message(
        en=f"The head of main is {tete[:7] or 'unreadable'}; the last sync of ciel applied "
        f"{applique[:7] or 'nothing'} and ended {phase}. Expected the head commit, applied with success.",
        fr=f"La tête de main est {tete[:7] or 'illisible'} ; la dernière synchronisation de ciel a appliqué "
        f"{applique[:7] or 'rien'} et s'est terminée en {phase}. Attendu le commit de tête, appliqué avec succès.",
    )
