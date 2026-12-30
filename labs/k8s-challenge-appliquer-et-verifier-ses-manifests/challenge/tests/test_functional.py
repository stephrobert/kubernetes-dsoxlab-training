"""test_functional.py : k8s-challenge-appliquer-et-verifier-ses-manifests

Ces tests lisent les fichiers de ~/annuaire et l'état du cluster kind « lab »,
et JOUENT le script de livraison. Ils ne lisent jamais les commandes tapées.

Le délai avant qu'un exemplaire neuf soit compté disponible est tiré au sort à
la préparation et écrit dans le cahier des charges : le champ d'API qui le
porte, l'apprenant le trouve lui-même. Ce délai rend aussi le dernier test
discriminant : un script qui applique sans attendre rend la main alors que la
production n'a encore aucun exemplaire disponible.

Deux exigences sont bloquantes, parce qu'elles portent le cœur du geste : deux
variantes construites depuis une même base, et une livraison qui attend la
disponibilité avant de rendre la main.

Tous échouent avant le travail : ~/annuaire ne contient que le cahier des
charges.
"""

from __future__ import annotations

import json
import shlex

import pytest

from conftest import lab_host, lab_target_host, message

ADMIN = "sudo kubectl --kubeconfig /etc/kind/lab.kubeconfig"
MEMOIRE = "/var/lib/dsoxlab/challenge-appliquer-et-verifier-ses-manifests.json"
ANCIENNE = "nginx:1.30.5@sha256:9bf97bd7714f5e24c1ccd545ecb9eb5435cb6d109c97cebb15e7e455e0239edb"
NOUVELLE = "nginx:1.31.2@sha256:b5a9a3cfc86b81dd6f1458d53f2ad2b559cc255653d2efd6cacee5636bf2066f"
VARIANTES = {"recette": ("annuaire-recette", 1), "production": ("annuaire-production", 3)}


@pytest.fixture(scope="module")
def host():
    return lab_host(lab_target_host("k8s-kind.lab"))


@pytest.fixture(scope="module")
def dossier(host) -> str:
    maison = host.check_output('getent passwd "${SUDO_USER:-ansible}" | cut -d: -f6').strip()
    return f"{maison}/annuaire"


@pytest.fixture(scope="module")
def memoire(host) -> dict:
    res = host.run(f"sudo cat {MEMOIRE}")
    if res.rc != 0:
        pytest.fail(message(
            en="The memory of the preparation is missing: `dsoxlab reset` sets the situation back.",
            fr="La mémoire de la préparation manque : `dsoxlab reset` repose la situation.",
        ))
    return json.loads(res.stdout)


def _objets(host, ns: str, sorte: str) -> list[dict]:
    # Sans --show-managed-fields, kubectl retire les managedFields de sa sortie,
    # et l'exigence 4 ne verrait jamais un apply côté serveur.
    res = host.run(f"{ADMIN} -n {ns} get {sorte} -o json --show-managed-fields")
    return json.loads(res.stdout).get("items", []) if res.rc == 0 and res.stdout.strip() else []


def _deploiement(host, ns: str) -> dict:
    """Le Deployment dont les Pods servent le Service annuaire de `ns`."""
    services = [s for s in _objets(host, ns, "service") if s["metadata"]["name"] == "annuaire"]
    if not services:
        return {}
    selecteur = (services[0].get("spec") or {}).get("selector") or {}
    for d in _objets(host, ns, "deployment"):
        etiquettes = (((d.get("spec") or {}).get("template") or {}).get("metadata") or {}).get("labels") or {}
        if selecteur and all(etiquettes.get(k) == v for k, v in selecteur.items()):
            return d
    return {}


def _image(d: dict) -> str:
    conteneurs = ((d.get("spec") or {}).get("template") or {}).get("spec", {}).get("containers") or [{}]
    return conteneurs[0].get("image", "")


# ----------------------------------------------------------------------
# 1. Deux variantes construites depuis une même base. BLOQUANT.
# ----------------------------------------------------------------------
def test_les_deux_variantes_se_construisent_depuis_une_base(host, dossier):
    ecarts = []
    for variante, (ns, replicas) in VARIANTES.items():
        rendu = host.run(f"kubectl kustomize {dossier}/{variante}")
        kustom = host.run(f"cat {dossier}/{variante}/kustomization.yaml").stdout
        if rendu.rc != 0:
            ecarts.append(f"{variante} : kubectl kustomize échoue ({rendu.stderr.strip()[:120]})")
            continue
        documents = [d for d in rendu.stdout.split("\n---\n") if d.strip()]
        sortes = [ligne.split(":", 1)[1].strip() for doc in documents for ligne in doc.splitlines()
                  if ligne.startswith("kind:")]
        if "../base" not in kustom:
            ecarts.append(f"{variante} ne part pas de ../base")
        if "Namespace" not in sortes or f"namespace: {ns}" not in rendu.stdout:
            ecarts.append(f"{variante} ne crée pas ou ne vise pas le namespace {ns}")
        if f"replicas: {replicas}" not in rendu.stdout:
            ecarts.append(f"{variante} ne demande pas {replicas} exemplaire(s)")
    assert not ecarts, message(
        en="The two variants are not built from one base: " + "; ".join(ecarts)
        + ". Expected ~/annuaire/base, and ~/annuaire/recette and ~/annuaire/production that start from it.",
        fr="Les deux variantes ne se construisent pas depuis une même base : " + "; ".join(ecarts)
        + ". Attendu ~/annuaire/base, et ~/annuaire/recette et ~/annuaire/production qui en partent.",
    )


# ----------------------------------------------------------------------
# 2. L'annuaire tourne dans les deux namespaces, joignable sur 8080.
# ----------------------------------------------------------------------
def test_l_annuaire_tourne_dans_les_deux_variantes(host):
    ecarts = []
    for ns, replicas in VARIANTES.values():
        services = [s for s in _objets(host, ns, "service") if s["metadata"]["name"] == "annuaire"]
        ports = [(p.get("port"), p.get("targetPort")) for s in services for p in s["spec"].get("ports", [])]
        d = _deploiement(host, ns)
        dispo = (d.get("status") or {}).get("availableReplicas", 0)
        if (8080, 80) not in ports:
            ecarts.append(f"{ns} : pas de Service annuaire 8080 vers 80 (vu {ports or 'rien'})")
        if dispo != replicas:
            ecarts.append(f"{ns} : {dispo} exemplaire(s) disponible(s), attendu {replicas}")
    assert not ecarts, message(
        en="The annuaire application does not run as specified: " + "; ".join(ecarts) + ".",
        fr="L'application annuaire ne tourne pas comme le cahier le demande : " + "; ".join(ecarts) + ".",
    )


# ----------------------------------------------------------------------
# 3. Le délai de disponibilité vient du cahier des charges.
# ----------------------------------------------------------------------
def test_le_delai_de_disponibilite_vient_du_cahier(host, memoire):
    vus = {ns: (_deploiement(host, ns).get("spec") or {}).get("minReadySeconds") for ns, _ in VARIANTES.values()}
    assert all(v == memoire["delai"] for v in vus.values()), message(
        en=f"The delay before a new copy counts as available is {vus}. Expected the delay of the specification, "
        "on both variants: kubectl explain finds the Deployment field that carries it.",
        fr=f"Le délai avant qu'un exemplaire neuf compte comme disponible vaut {vus}. Attendu le délai du "
        "cahier des charges, dans les deux variantes : kubectl explain trouve le champ du Deployment qui le porte.",
    )


# ----------------------------------------------------------------------
# 4. Les objets de production sont appliqués de façon déclarative.
# ----------------------------------------------------------------------
def test_les_objets_sont_appliques_de_facon_declarative(host):
    ns = VARIANTES["production"][0]
    d = _deploiement(host, ns)
    services = [s for s in _objets(host, ns, "service") if s["metadata"]["name"] == "annuaire"]

    def declaratif(o: dict) -> bool:
        meta = o.get("metadata") or {}
        if "kubectl.kubernetes.io/last-applied-configuration" in (meta.get("annotations") or {}):
            return True
        return any(m.get("operation") == "Apply" for m in meta.get("managedFields") or [])

    assert d and services and declaratif(d) and declaratif(services[0]), message(
        en="The production Deployment and Service were not applied declaratively: they carry neither the "
        "last-applied annotation of kubectl apply nor a server-side Apply operation. kubectl create builds "
        "an object, kubectl apply keeps it in line with its file.",
        fr="Le Deployment et le Service de production n'ont pas été appliqués de façon déclarative : ils ne "
        "portent ni l'annotation last-applied de kubectl apply, ni d'opération Apply côté serveur. kubectl "
        "create fabrique un objet, kubectl apply le garde aligné sur son fichier.",
    )


# ----------------------------------------------------------------------
# 5. La production est montée de version, et le diff l'a montré avant.
# ----------------------------------------------------------------------
def test_la_production_est_montee_et_le_diff_l_a_montre(host, dossier):
    prod = _image(_deploiement(host, VARIANTES["production"][0]))
    recette = _image(_deploiement(host, VARIANTES["recette"][0]))
    # La version se lit aussi dans les fichiers : une image montée à la main
    # (kubectl set image) passerait ce check, puis disparaîtrait au suivant,
    # quand livrer.sh reconstruit la production depuis ~/annuaire/production.
    fichiers_prod = host.run(f"kubectl kustomize {dossier}/production").stdout
    fichiers_recette = host.run(f"kubectl kustomize {dossier}/recette").stdout
    dans_fichiers = NOUVELLE in fichiers_prod and ANCIENNE in fichiers_recette
    diff = host.run(f"cat {dossier}/diff-production.txt").stdout
    lignes = diff.splitlines()
    # kubectl diff compare deux dossiers, LIVE et MERGED, et nomme l'objet dans
    # ses en-têtes : deux lignes d'image recopiées à la main ne suffisent pas.
    sortie_de_kubectl = any("/LIVE-" in ligne and "Deployment.annuaire-production." in ligne for ligne in lignes) \
        and any("/MERGED-" in ligne for ligne in lignes)
    montre = sortie_de_kubectl and \
        any(ligne.startswith("-") and "1.30.5" in ligne for ligne in lignes) and \
        any(ligne.startswith("+") and "1.31.2" in ligne for ligne in lignes)
    assert prod == NOUVELLE and recette == ANCIENNE and dans_fichiers and montre, message(
        en=f"Production runs {prod or '?'}, acceptance {recette or '?'}, the files of ~/annuaire "
        f"{'carry' if dans_fichiers else 'do not carry'} these versions, and ~/annuaire/diff-production.txt "
        f"{'shows' if montre else 'does not show'} the image change. Expected production on {NOUVELLE}, "
        "acceptance still on 1.30.5, both written in their variant, and the output of kubectl diff saved "
        "BEFORE the change was applied.",
        fr=f"La production tourne en {prod or '?'}, la recette en {recette or '?'}, les fichiers de ~/annuaire "
        f"{'portent' if dans_fichiers else 'ne portent pas'} ces versions, et ~/annuaire/diff-production.txt "
        f"{'montre' if montre else 'ne montre pas'} le changement d'image. Attendu la production en {NOUVELLE}, "
        "la recette toujours en 1.30.5, chacune écrite dans sa variante, et la sortie de kubectl diff "
        "enregistrée AVANT d'appliquer le changement.",
    )


# ----------------------------------------------------------------------
# 6. La livraison attend la disponibilité avant de rendre la main. BLOQUANT.
# ----------------------------------------------------------------------
def _remettre(host, d: dict) -> None:
    """Recrée le Deployment `d` tel qu'il était, si le script ne l'a pas fait.

    Sans cela, un script en échec laisse la production sans Deployment, et le
    check suivant compte cinq exigences non satisfaites pour une seule cause.
    L'exigence 4 doit voir au check suivant ce qu'elle voyait avant celui-ci :
    les annotations (donc last-applied) sont gardées, et un objet posé par un
    apply côté serveur est remis de la même façon, sous le même gestionnaire,
    puisque le serveur réécrit les managedFields d'une création.
    """
    meta = {k: v for k, v in (d.get("metadata") or {}).items()
            if k in ("name", "namespace", "labels", "annotations")}
    objet = {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": meta, "spec": d.get("spec") or {}}
    appliques = [m.get("manager") for m in (d.get("metadata") or {}).get("managedFields") or []
                 if m.get("operation") == "Apply" and m.get("manager")]
    geste = f"apply --server-side --field-manager={shlex.quote(appliques[0])}" if appliques else "create"
    host.run(f"echo {shlex.quote(json.dumps(objet))} | {ADMIN} {geste} -f -")
    host.run(f"{ADMIN} -n {meta['namespace']} rollout status deployment/{meta['name']} --timeout=180s")


def test_la_livraison_attend_la_disponibilite(host, dossier):
    script = f"{dossier}/livrer.sh"
    assert host.file(script).exists, message(
        en=f"No delivery script at {script}.",
        fr=f"Aucun script de livraison en {script}.",
    )
    ns, replicas = VARIANTES["production"]
    avant = _deploiement(host, ns)
    if avant:
        nom = avant["metadata"]["name"]
        host.run(f"{ADMIN} -n {ns} delete deployment {nom} --wait=true --timeout=180s")
    res = host.run(f"cd {dossier} && timeout 300 bash {script} production < /dev/null")
    d = _deploiement(host, ns)
    if avant and not d:
        _remettre(host, avant)
    dispo = (d.get("status") or {}).get("availableReplicas", 0)
    assert res.rc == 0 and dispo == replicas, message(
        en=f"After the production Deployment is deleted, `livrer.sh production` exits with {res.rc} and "
        f"production has {dispo} available copy(ies) out of {replicas}. The script must not hand back before "
        f"production is available. Its output: {(res.stdout + res.stderr).strip()[-200:]}",
        fr=f"Une fois le Deployment de production supprimé, `livrer.sh production` sort en {res.rc} et la "
        f"production compte {dispo} exemplaire(s) disponible(s) sur {replicas}. Le script ne doit pas rendre "
        f"la main avant que la production soit disponible. Sa sortie : {(res.stdout + res.stderr).strip()[-200:]}",
    )
