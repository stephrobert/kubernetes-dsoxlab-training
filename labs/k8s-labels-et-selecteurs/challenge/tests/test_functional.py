"""test_functional.py : k8s-labels-et-selecteurs

Ces tests lisent l'état du cluster et le relevé ~/etiquettes/releve.txt. Un
test vérifie un seul état demandé par l'énoncé.

Le label est jugé dans le MODÈLE de Pod du Deployment vitrine : c'est ce qui
le fait survivre au remplacement des Pods. Un label posé à la main sur les
Pods ne compte pas. L'annotation contact est cherchée parmi les annotations du
Deployment, pas parmi ses labels. Le sélecteur consigné est rejoué tel quel
par kubectl get pods -l, et doit rendre exactement les Pods de facturation,
avec une négation (!= ou !clé) : `app=facturation` les rend aussi, mais n'est
pas ce qui est demandé. Le Deployment outils porte palier=interne : il fait
échouer palier!=front, qui le rend avec facturation.
"""

from __future__ import annotations

import json
import re
import time

import pytest

from conftest import lab_host, lab_target_host, message

ADMIN = "sudo kubectl --kubeconfig /etc/kind/boutique.kubeconfig"
NS = "etiquettes"
RELEVE = f"~/{NS}/releve.txt"
#: Ce qu'un sélecteur de labels peut contenir, rien de plus : il est passé au
#: shell de la cible entre apostrophes.
SELECTEUR_LICITE = re.compile(r"^[A-Za-z0-9=!,()._/ -]+$")
ATTENTE = 60
PAS = 3


@pytest.fixture(scope="module")
def host():
    return lab_host(lab_target_host("k8s-kind.lab"))


def _maison(host) -> str:
    """Le répertoire de l'utilisateur du lab : testinfra agit en root par sudo."""
    return host.check_output('getent passwd "${SUDO_USER:-ansible}" | cut -d: -f6').strip()


@pytest.fixture(scope="module")
def releve(host) -> dict[str, str]:
    fichier = host.file(f"{_maison(host)}/{NS}/releve.txt")
    if not fichier.exists:
        return {}
    valeurs: dict[str, str] = {}
    for brute in fichier.content_string.splitlines():
        ligne = brute.strip()
        if ligne and not ligne.startswith("#") and ":" in ligne:
            cle, _, valeur = ligne.partition(":")
            valeurs[cle.strip().lower()] = valeur.strip()
    return valeurs


def _json(host, args: str) -> dict | None:
    res = host.run(f"{ADMIN} -n {NS} {args} -o json")
    return json.loads(res.stdout) if res.rc == 0 else None


def _vitrine(host) -> dict:
    dep = _json(host, "get deployment vitrine")
    assert dep is not None, message(
        en=f"No Deployment vitrine in {NS}: run dsoxlab reset k8s-labels-et-selecteurs.",
        fr=f"Aucun Deployment vitrine dans {NS} : lancez dsoxlab reset k8s-labels-et-selecteurs.",
    )
    return dep


def _pods_vivants(host, selecteur: str) -> set[str]:
    """Les Pods que rend un sélecteur, hors Pods en cours de suppression : un
    rollout laisse quelques instants des Pods de l'ancien modèle."""
    pods = (_json(host, f"get pods -l '{selecteur}'") or {}).get("items") or []
    return {p["metadata"]["name"] for p in pods if not p["metadata"].get("deletionTimestamp")}


# ----------------------------------------------------------------------
# 1. palier=front dans le modèle de Pod de vitrine.
# ----------------------------------------------------------------------
def test_palier_front_est_dans_le_modele_de_pod_de_vitrine(host):
    dep = _vitrine(host)
    modele = (dep["spec"]["template"]["metadata"].get("labels") or {})
    assert modele.get("palier") == "front", message(
        en=f"The Pod template of vitrine carries the labels {modele}, without palier=front. A label "
        "put on the Pods by hand disappears with them when they are replaced: a lasting label "
        "is written in spec.template.metadata.labels. Reread the section of the lesson on a "
        "manual label that does not last.",
        fr=f"Le modèle de Pod de vitrine porte les labels {modele}, sans palier=front. Un label posé à "
        "la main sur les Pods disparaît avec eux quand ils sont remplacés : un label durable "
        "s'écrit dans spec.template.metadata.labels. Relisez la section de la leçon sur le "
        "label manuel qui ne dure pas.",
    )


# ----------------------------------------------------------------------
# 2. Tous les Pods de vitrine viennent d'un modèle qui porte palier=front.
# ----------------------------------------------------------------------
def _hashes_des_modeles_front(host, dep: dict) -> set[str]:
    """Les pod-template-hash des ReplicaSets de vitrine dont le modèle porte
    palier=front. Un Pod étiqueté à la main garde le hash de l'ancien modèle."""
    uid = dep["metadata"]["uid"]
    rss = (_json(host, "get replicasets") or {}).get("items") or []
    return {
        rs["metadata"]["labels"].get("pod-template-hash", "")
        for rs in rss
        if any(o.get("uid") == uid for o in rs["metadata"].get("ownerReferences") or [])
        and (rs["spec"]["template"]["metadata"].get("labels") or {}).get("palier") == "front"
    } - {""}


def test_tous_les_pods_de_vitrine_viennent_du_modele_avec_palier_front(host):
    dep = _vitrine(host)
    selecteur = ",".join(f"{k}={v}" for k, v in sorted(
        (dep["spec"]["selector"].get("matchLabels") or {}).items()))
    fin = time.monotonic() + ATTENTE
    while True:
        dep = _vitrine(host)
        bons = _hashes_des_modeles_front(host, dep)
        pods = (_json(host, f"get pods -l '{selecteur}'") or {}).get("items") or []
        vivants = [p for p in pods if not p["metadata"].get("deletionTimestamp")]
        anciens = sorted(
            p["metadata"]["name"] for p in vivants
            if p["metadata"].get("labels", {}).get("pod-template-hash") not in bons
        )
        fini = (dep.get("status") or {}).get("updatedReplicas") == dep["spec"].get("replicas")
        if (bons and vivants and fini and not anciens) or time.monotonic() >= fin:
            break
        time.sleep(PAS)
    assert bons, message(
        en="No ReplicaSet of vitrine has palier=front in its Pod template: its Pods were never "
        "replaced by Pods that carry the label for good. A label put on the Pods by hand does "
        "not count.",
        fr="Aucun ReplicaSet de vitrine n'a palier=front dans son modèle de Pod : ses Pods n'ont "
        "jamais été remplacés par des Pods qui portent le label pour de bon. Un label posé à la "
        "main sur les Pods ne compte pas.",
    )
    assert vivants and not anciens, message(
        en=f"After {ATTENTE}s, Pods of vitrine still come from a template without palier=front: "
        f"{anciens}.",
        fr=f"Après {ATTENTE}s, des Pods de vitrine viennent encore d'un modèle sans palier=front : "
        f"{anciens}.",
    )


# ----------------------------------------------------------------------
# 3. Une annotation contact sur vitrine.
# ----------------------------------------------------------------------
def test_une_annotation_contact_est_posee_sur_vitrine(host):
    dep = _vitrine(host)
    annotations = dep["metadata"].get("annotations") or {}
    contact = annotations.get("contact", "").strip()
    assert contact, message(
        en="The Deployment vitrine has no annotation contact. A contact sentence is not used to "
        "select: it is an annotation, not a label, put on the Deployment itself. Reread the "
        "section of the lesson on annotations.",
        fr="Le Deployment vitrine n'a pas d'annotation contact. Une phrase de contact ne sert pas à "
        "sélectionner : c'est une annotation, pas un label, posée sur le Deployment lui-même. "
        "Relisez la section de la leçon sur les annotations.",
    )


# ----------------------------------------------------------------------
# 4. Un sélecteur à négation qui rend exactement les Pods de facturation.
# ----------------------------------------------------------------------
def test_le_selecteur_consigne_rend_exactement_les_pods_de_facturation(host, releve):
    brut = releve.get("selecteur", "").strip().strip("'\"")
    assert brut, message(
        en=f"The key 'selecteur' of {RELEVE} has no value.",
        fr=f"La clé 'selecteur' de {RELEVE} n'a pas de valeur.",
    )
    assert SELECTEUR_LICITE.match(brut), message(
        en=f"selecteur is {brut!r}: write only the selector, as passed after -l.",
        fr=f"selecteur vaut {brut!r} : écrivez seulement le sélecteur, tel qu'il suit -l.",
    )
    assert "!" in brut, message(
        en=f"selecteur is {brut!r}, without a negation. The request is to select by what the "
        "Pods do NOT carry: != or !key. Reread the section of the lesson on selectors.",
        fr=f"selecteur vaut {brut!r}, sans négation. La demande est de sélectionner par ce que "
        "les Pods ne portent PAS : != ou !clé. Relisez la section de la leçon sur les "
        "sélecteurs.",
    )
    rendus = _pods_vivants(host, brut)
    attendus = _pods_vivants(host, "app=facturation")
    assert attendus and rendus == attendus, message(
        en=f"kubectl get pods -l '{brut}' returns {sorted(rendus)}, expected exactly the Pods "
        f"of facturation {sorted(attendus)}. A != also keeps the objects that do not have the key at "
        "all: check what your selector returns before writing it down.",
        fr=f"kubectl get pods -l '{brut}' rend {sorted(rendus)}, attendu exactement les Pods "
        f"de facturation {sorted(attendus)}. Un != retient aussi les objets qui n'ont pas du tout la "
        "clé : vérifiez ce que rend votre sélecteur avant de le consigner.",
    )
