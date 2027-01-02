# Kubernetes DevSecOps Training : labs pour les certifications Kubernetes

**Langue :** [English](./README.md) · [Français](./README.fr.md)

[![CI](https://github.com/stephrobert/kubernetes-dsoxlab-training/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/kubernetes-dsoxlab-training/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/kubernetes-dsoxlab-training?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/kubernetes-dsoxlab-training)
[![Conformité Plumber](https://score.getplumber.io/github.com/stephrobert/kubernetes-dsoxlab-training.svg)](https://score.getplumber.io/github.com/stephrobert/kubernetes-dsoxlab-training)
[![SLSA 3](https://slsa.dev/images/gh-badge-level3.svg)](https://slsa.dev)
[![Licence : CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](LICENSE)

Catalogue de **labs et de capstones vérifiables** pour la
[formation Kubernetes](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/)
du blog de Stéphane Robert. Joué par la CLI
[dsoxlab](https://github.com/stephrobert/dsoxlab). Le site les présente, par
certification et par type de lab, sur sa
[page des labs Kubernetes](https://www.stephane-robert.info/labs/kubernetes/).

## Ce que c'est

Un **micro-lab** exerce une compétence nommée par le blueprint, et le dit dans
son titre. Un **capstone** n'en nomme aucune : il remet une situation, le seuil
de réussite de son examen (66 % pour la CKA et la CKAD, 67 % pour la CKS), et
laisse choisir les outils.

**La CKA, la CKAD, la CKS et la CKNE sont des examens pratiques.** Le
candidat répare ou construit sur un vrai cluster : il ne choisit pas la bonne
réponse parmi quatre. Pour ces quatre-là, un quiz ne suffit pas, et ce catalogue donne à
l'apprenant les moyens de **prouver** qu'il sait faire. La **KCNA** et la
**KCSA** sont des examens à choix multiples : le site les prépare avec ses
pages et ses examens blancs, et les labs d'ici aident à comprendre ce dont
parlent les questions.

Chaque lab pose un état initial, énonce un objectif, et valide en lisant
**l'état du système**, jamais les commandes tapées.

## Prérequis

- **Python 3.11+ et [`uv`](https://docs.astral.sh/uv/)**
- **`git`**
- **Un hyperviseur**, puisque tous les labs d'ici sont `runtime: vm` : soit
  **libvirt/KVM** (avec `terraform` et le provider `dmacvicar/libvirt`), soit
  **Incus**. Le provider est déclaré en liste dans [`meta.yml`](meta.yml), et
  **une liste ne se résout pas d'elle-même** : choisissez-en un avec
  `dsoxlab use --provider kvm`.
- **Environ 11 Go de RAM libre et 75 Go de disque** pour les trois machines,
  et la section suivante dit pourquoi il y en a trois. Un module seul en
  demande moins : les labs du module Fondamentaux tournent sur le seul hôte
  kind, soit **4 Go et 30 Go**, et les labs kubeadm sur les deux autres, soit
  **6,5 Go et 45 Go**. Ces tailles sont mesurées, pas estimées, et le
  [`meta.yml`](meta.yml) porte le relevé.
- **Les collections Ansible** de [`requirements.yml`](requirements.yml), dont
  les versions sont **épinglées à dessein** sur le commit de leur dépôt Git :
  celles qui ont validé le catalogue, jamais Galaxy.
- **Un accès réseau sortant** au premier provision, pour récupérer l'image de
  base et les paquets Kubernetes.

`dsoxlab doctor` dit ce dont ce dépôt a besoin et ce dont il n'a pas besoin, et
distingue un contrôle qui a échoué d'un contrôle qu'il n'a pas pu mesurer.

## Installation

`dsoxlab` est publié sur [PyPI](https://pypi.org/project/dsoxlab/).
Installez-le en outil autonome, pour qu'il reste hors de ce dépôt :

```bash
# 1. La CLI dsoxlab (outil externe, hors de ce dépôt)
uv tool install dsoxlab

# 2. Ce catalogue de labs
git clone https://github.com/stephrobert/kubernetes-dsoxlab-training.git
cd kubernetes-dsoxlab-training

# 3. Les collections Ansible, aux versions bornées
ansible-galaxy collection install -r requirements.yml --no-deps

# 4. Vérifier le contrat et la machine
dsoxlab validate-structure
dsoxlab doctor
```

### Votre premier lab, en cinq minutes

Le cluster doit exister d'abord : rien ici ne tourne sur votre propre poste.

```bash
export LAB_HOME=$PWD
dsoxlab use --provider kvm           # une liste de providers ne se résout pas seule
dsoxlab provision                    # crée les trois machines et le cluster

dsoxlab list-labs
dsoxlab run       cks-apparmor-confiner-un-pod
dsoxlab challenge cks-apparmor-confiner-un-pod
dsoxlab check     cks-apparmor-confiner-un-pod

dsoxlab destroy                             # rend les machines
```

`provision` sort en code non nul si un hôte ne répond pas, et nomme les
domaines orphelins qu'il a laissés plutôt que d'annoncer un succès. Un `check`
joué sur un lab jamais démarré ne mesure rien, et le dit au lieu d'enregistrer
un 0.

### Garder à jour

```bash
uv tool upgrade dsoxlab        # le moteur, publié sur PyPI
git -C <ce dépôt> pull         # le catalogue
```

Le moteur et le catalogue avancent indépendamment : un nouveau `dsoxlab` ne
demande jamais de recloner les labs, et de nouveaux labs ne demandent jamais de
mettre l'outil à jour, tant que la version du contrat correspond.

## Comment ça marche

### Le moteur, documenté là où il vit

Ce catalogue se joue avec `dsoxlab`, qui documente lui-même son contrat et ses
commandes. Ce README ne les répète pas, pour ne pas dériver quand le moteur
change (issue dsoxlab #201) :

- le contrat : `meta.yml`, `lab.yaml`, `lab.<langue>.yaml`, les runtimes et
  leurs champs : [contrat](https://github.com/stephrobert/dsoxlab/blob/main/docs/contract-v1.fr.md) ;
- les commandes et la vie d'un lab, de `run` à `check` :
  [commandes](https://github.com/stephrobert/dsoxlab/blob/main/docs/commands.fr.md) et [jouer un lab](https://github.com/stephrobert/dsoxlab/blob/main/docs/learner.fr.md) ;
- écrire un lab, et ce que contrôle `validate-structure` :
  [guide de l'auteur](https://github.com/stephrobert/dsoxlab/blob/main/docs/catalog-author.fr.md).

Ce dépôt ne déclare que son bloc `infra:` dans le `meta.yml` (réseau `lab-k8s`,
`10.10.50.0/24`, et les trois hôtes avec leurs rôles) et sa clé publique dans
`ssh/`. Les gabarits Terraform et cloud-init sont **packagés dans dsoxlab**,
pas ici.

### Les runtimes

| Runtime | Ce que le lab demande |
|---|---|
| `vm` | les machines provisionnées par `dsoxlab provision`. Les tests interrogent le serveur d'API et entrent dans les nœuds. |

Tous les labs sont `vm`, et aucun ne déclare `runtime.services` : le cluster
est le sujet, donc il vit dans les machines et non sur votre poste.

**D'où vient le cluster dépend de l'hôte.** Les labs des deux machines kubeadm
le trouvent déjà debout. Ceux de l'hôte kind le voient créé par leur propre
`setup.yaml`, et chacun crée le sien : aucun `cleanup` ne détruit son cluster,
puisque ce cluster est son socle.

### Le modèle de validation

La validation **prouve l'état, elle ne fait pas confiance à l'apprenant**. Les
tests demandent au serveur d'API et aux nœuds ce qu'ils contiennent vraiment,
et un lab est prouvé **dans les deux sens** : les tests doivent échouer avant
le travail et passer après la solution du formateur. Un test vert avant le
travail n'est pas un test, c'est une hypothèse sur le setup.

`scripts/valider-labs.py` joue ce cycle entier : il photographie le cluster,
joue le lab, contrôle 0 avant et 100 après, nettoie, rejoue, puis compare le
cluster à sa photographie. **Un namespace oublié rend le lab ROUGE**, et c'est
voulu : ce n'est pas ce lab-là qui en paierait le prix, c'est le suivant. Le
résultat de chaque lab, avec sa date et sa version de Kubernetes, est dans
[`validation-labs.json`](validation-labs.json).

### Score, indices, avancement

`check` enregistre un score (tests réussis sur total, moins le coût des indices
révélés). Les indices sont **en base64** dans `challenge/hints.yaml`, pour qu'on
n'y accède pas en ouvrant le fichier, et leur coût croît avec leur précision.
L'historique vit dans une base SQLite **locale à ce dépôt**.

Un capstone déclare le **seuil de son examen** (66 % pour la CKA et la CKAD,
67 % pour la CKS), et `submit` traduit
la note en verdict. Une exécution qui n'a rien mesuré n'est ni une réussite ni
un échec : si tous les tests collectés skippent, `check` n'enregistre aucune
note et dit pourquoi. Un 0 accuserait le lab de ce qui manque au cluster, qui
est ici le plus souvent le cluster non provisionné.

### L'infrastructure : un cluster kubeadm, et un hôte kind

Deux VM Ubuntu 24.04, la distribution que recommande le guide kubeadm publié :
un control plane, `k8s-cp.lab`, et un worker, `k8s-w1.lab`, joignable par `ssh`
depuis le control plane comme à l'examen. Le socle installe un cluster
**Kubernetes 1.37**, la version qu'enseigne la formation, avec Calico comme CNI.

**Et une troisième VM pour kind.** `k8s-kind.lab`, en Debian 13, porte Docker
et kind : c'est là que tournent les labs du module Fondamentaux de la
formation, qui enseigne sur kind. Ils s'y jouent donc avec l'outil que
l'apprenant aura devant lui.

**Pourquoi pas kind partout, alors ?** Parce que certains faits ne se prouvent
pas dans un conteneur. Sur un nœud kind, le kubelet refuse un Pod AppArmor avec
`Cannot enforce AppArmor: AppArmor is not enabled on the host`. Les labs qui
éprouvent ces faits exigent de vraies machines ; ceux qui enseignent les gestes
de base se jouent là où ces gestes s'apprennent.

## Certifications préparées par la formation

La [formation Kubernetes](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/) prépare six certifications de la Linux
Foundation. Format, seuil et version de Kubernetes suivent l'examen : les pages
du site font foi et s'y tiennent à jour, pas ici. Pour choisir, partez de
[quelle certification Kubernetes choisir](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/).

| Certification | Format | Préparation | Labs d'examen de ce dépôt |
| --- | --- | --- | --- |
| KCNA | QCM surveillé, 90 min | [KCNA](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/kcna/) · [examen blanc](https://www.stephane-robert.info/examens/kcna/) · [labs du site](https://www.stephane-robert.info/labs/kcna/) | aucun : examen à choix multiples |
| KCSA | QCM surveillé, sans terminal, 90 min | [KCSA](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/kcsa/) · [examen blanc](https://www.stephane-robert.info/examens/kcsa/) · [labs du site](https://www.stephane-robert.info/labs/kcsa/) | aucun : examen à choix multiples |
| CKAD | pratique, 2 h, 66 % | [CKAD](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/) · [commandes essentielles](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/commandes-essentielles/) · [exercices](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/exercices/) · [quiz](https://www.stephane-robert.info/examens/ckad/) · [labs du site](https://www.stephane-robert.info/labs/ckad/) | `ckad-capstone-boutique`, `ckad-examen-blanc` |
| CKA | pratique, 2 h, 66 % | [CKA](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/) · [commandes essentielles](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/commandes-essentielles/) · [exercices](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/exercices/) · [quiz](https://www.stephane-robert.info/examens/cka/) · [labs du site](https://www.stephane-robert.info/labs/cka/) | `cka-capstone-portail`, `cka-examen-blanc` |
| CKS | pratique, 2 h, 67 %, CKA exigée | [CKS](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/) · [commandes essentielles](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/commandes-essentielles/) · [exercices](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/exercices/) · [quiz](https://www.stephane-robert.info/examens/cks/) · [labs du site](https://www.stephane-robert.info/labs/cks/) | `cks-capstone-enclave`, `cks-examen-blanc` |
| CKNE | pratique, 2 h, bureau Linux distant | [CKNE](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckne/) | en préparation : le niveau de la formation qui la couvre est en cours d'écriture |

Chaque examen pratique a, dans ce dépôt, un **capstone** et un **examen blanc
chronométré**, tous deux hébergés par la page d'exercices de la certification.
Les examens blancs durent 120 minutes, ne donnent aucun indice, appliquent le
seuil de l'examen réel (66 ou 67 %) et vous laissent tenir votre chronomètre.
La KCNA et la KCSA sont des QCM : elles n'ont pas de lab d'examen, et les labs
des modules servent à comprendre, pas à passer l'examen.

La formation est organisée en niveaux : chaque niveau se clôt par une épreuve,
et chaque module par un challenge, sans indice, livrés au fil des modules. [KAIA](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/kaia/)
et [CKIE](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckie/) ont une page de présentation sur le site,
et aucun lab.

## Le catalogue

<!-- LABS:START -->

Un tableau par examen, dans l'ordre que `meta.yml` déclare. Cet ordre est une progression pédagogique, pas la structure de l'examen : il va de ce dont un cluster est fait vers son diagnostic, et se termine par le capstone, qui suppose le reste joué. La colonne « Domaine du blueprint » répond à l'autre question, celle de la couverture : ce que chaque lab permet de prouver.

### KCNA, Kubernetes and Cloud Native Associate

Quatre domaines. Kubernetes Fundamentals pèse 44 %, le plus lourd : de quoi un cluster est fait et quel composant fait quoi, lu sur un cluster multi-nœuds vivant.

9 lab(s).

| # | Lab | Titre | Domaine du blueprint | Durée | Validé | Leçon jumelée |
|---|---|---|---|---|---|---|
| 1 | [`k8s-installer-kubectl`](labs/k8s-installer-kubectl/) | Installer et configurer kubectl | kubernetes-fundamentals | 20m | 2026-11-11 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-installation-configuration/#mettre-en-pratique) |
| 2 | [`k8s-creer-un-cluster-kind`](labs/k8s-creer-un-cluster-kind/) | Créer un cluster kind multi-nœuds | kubernetes-fundamentals | 15m | 2026-12-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/fondamentaux/premier-cluster/#mettre-en-pratique) |
| 3 | [`k8s-changer-de-contexte`](labs/k8s-changer-de-contexte/) | Changer de contexte et fixer le namespace par défaut | kubernetes-fundamentals | 20m | 2026-11-12 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-contexte/#mettre-en-pratique) |
| 4 | [`k8s-premier-deploiement`](labs/k8s-premier-deploiement/) | Déployer, exposer et mettre à l'échelle une première application | kubernetes-fundamentals | 20m | 2026-11-11 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/fondamentaux/premier-deploiement/#mettre-en-pratique) |
| 5 | [`k8s-challenge-premier-deploiement`](labs/k8s-challenge-premier-deploiement/) | Livrer la vitrine et remettre le stock en marche | kubernetes-fundamentals | 30m | 2027-01-02 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/premier-deploiement/#mettre-en-pratique) |
| 6 | [`k8s-suivre-un-pod-de-kubectl-au-conteneur`](labs/k8s-suivre-un-pod-de-kubectl-au-conteneur/) | Suivre un Pod de kubectl au conteneur | kubernetes-fundamentals | 20m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/architecture/#mettre-en-pratique) |
| 7 | [`k8s-observer-la-reconciliation`](labs/k8s-observer-la-reconciliation/) | Observer la réconciliation du control plane | kubernetes-fundamentals | 20m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/control-plan/#mettre-en-pratique) |
| 8 | [`k8s-lire-un-node`](labs/k8s-lire-un-node/) | Lire ce que déclare un Node worker | kubernetes-fundamentals | 15m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/worker-nodes/#mettre-en-pratique) |
| 9 | [`k8s-challenge-lire-un-cluster`](labs/k8s-challenge-lire-un-cluster/) | Lire un cluster : quel composant fait quoi | kubernetes-fundamentals | 30m | 2026-11-11 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/lire-un-cluster/#mettre-en-pratique) |

### CKA, Certified Kubernetes Administrator

Cinq domaines. Le troubleshooting pèse 30 %, plus que tout autre, et c'est celui qui sépare ceux qui connaissent Kubernetes de ceux qui savent l'exploiter.

61 lab(s).

| # | Lab | Titre | Domaine du blueprint | Durée | Validé | Leçon jumelée |
|---|---|---|---|---|---|---|
| 1 | [`cka-deployment-rollout-rollback`](labs/cka-deployment-rollout-rollback/) | Revenir en arrière sur un déploiement bloqué, puis livrer la bonne version | workloads-scheduling | 15m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/deployments/#mettre-en-pratique) |
| 2 | [`cka-kubectl-debug`](labs/cka-kubectl-debug/) | Entrer dans un conteneur sans shell avec kubectl debug | troubleshooting | 10m | 2026-12-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/debug-applications/#mettre-en-pratique) |
| 3 | [`cka-troubleshoot-networking`](labs/cka-troubleshoot-networking/) | Réparer le réseau des Pods d'un nœud et lire ce que dit le réseau | troubleshooting | 30m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/pod-networking/#mettre-en-pratique) |
| 4 | [`cka-troubleshoot-dns`](labs/cka-troubleshoot-dns/) | Rétablir la résolution DNS du cluster | troubleshooting | 20m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/coredns/#mettre-en-pratique) |
| 5 | [`cka-ingress-path-routing`](labs/cka-ingress-path-routing/) | Router deux applications sur un seul hôte, et vérifier que chacune reçoit la sienne | services-networking | 20m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/ingress/#mettre-en-pratique) |
| 6 | [`cka-gateway-api-httproute`](labs/cka-gateway-api-httproute/) | Router avec la Gateway API, et réparer une route que le cluster refuse | services-networking | 35m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/gateway-api/#mettre-en-pratique) |
| 7 | [`cka-networkpolicy-isolate-db`](labs/cka-networkpolicy-isolate-db/) | Isoler la base de données : seul le backend y accède | services-networking | 15m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/network-policies/#mettre-en-pratique) |
| 8 | [`k8s-challenge-exposer-et-isoler`](labs/k8s-challenge-exposer-et-isoler/) | Exposer une application et isoler ses flux | services-networking | 45m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/exposer-et-isoler/#mettre-en-pratique) |
| 9 | [`cka-pv-pvc-storageclass`](labs/cka-pv-pvc-storageclass/) | Un volume persistant : PersistentVolume, PersistentVolumeClaim et un Pod qui écrit | storage | 15m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/storage/#mettre-en-pratique) |
| 10 | [`cka-storageclass-provisionnement-dynamique`](labs/cka-storageclass-provisionnement-dynamique/) | Créer sa StorageClass et obtenir un volume qu'aucun administrateur n'a créé | storage | 30m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/storageclass/#mettre-en-pratique) |
| 11 | [`k8s-challenge-donnees-qui-survivent`](labs/k8s-challenge-donnees-qui-survivent/) | Garder des données au-delà de la vie d'un Pod | storage | 40m | 2026-11-15 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/donnees-qui-survivent/#mettre-en-pratique) |
| 12 | [`cka-statefulset-identite-stable`](labs/cka-statefulset-identite-stable/) | Donner une identité stable à chaque réplica avec un StatefulSet | workloads | 30m | 2026-11-12 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/statefulsets/#mettre-en-pratique) |
| 13 | [`cka-daemonset-all-nodes`](labs/cka-daemonset-all-nodes/) | Un agent sur chaque nœud, control plane compris | workloads-scheduling | 10m | 2026-12-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/daemonsets/#mettre-en-pratique) |
| 14 | [`cka-operateur-installer-et-configurer`](labs/cka-operateur-installer-et-configurer/) | Installer un opérateur et configurer ce qu'il fait tourner | workloads | 40m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operators/#mettre-en-pratique) |
| 15 | [`k8s-challenge-choisir-le-bon-workload`](labs/k8s-challenge-choisir-le-bon-workload/) | Choisir et déployer le bon workload pour trois besoins | workloads | 50m | 2026-11-15 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/choisir-le-bon-workload/#mettre-en-pratique) |
| 16 | [`cka-node-affinity`](labs/cka-node-affinity/) | Placer avec nodeAffinity : contrainte obligatoire et préférence | workloads-scheduling | 15m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/affinity-toleration-taint/) |
| 17 | [`cka-taints-tolerations-placement`](labs/cka-taints-tolerations-placement/) | Réserver un nœud : taint, tolérance et nodeSelector | workloads-scheduling | 10m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/affinity-toleration-taint/) |
| 18 | [`k8s-prioriser-et-preempter`](labs/k8s-prioriser-et-preempter/) | Prioriser des Pods et observer une préemption | workloads-scheduling | 25m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/scheduling-avance/#mettre-en-pratique) |
| 19 | [`cka-resourcequota-limitrange`](labs/cka-resourcequota-limitrange/) | Plafonner un namespace sans bloquer ceux qui oublient de se déclarer | workloads-scheduling | 25m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/resource-quotas/) |
| 20 | [`cka-hpa-autoscaling`](labs/cka-hpa-autoscaling/) | Faire monter en charge automatiquement avec un HorizontalPodAutoscaler | workloads-scheduling | 20m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/horizontal-pod-scaling/) |
| 21 | [`k8s-appliquer-une-recommandation-vpa`](labs/k8s-appliquer-une-recommandation-vpa/) | Appliquer une recommandation du VPA | workloads-scheduling | 25m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/vertical-pod-scaling/#mettre-en-pratique) |
| 22 | [`k8s-challenge-placer-et-plafonner`](labs/k8s-challenge-placer-et-plafonner/) | Placer des Pods, plafonner un namespace et dimensionner, seul et sans indice | workloads-scheduling | 50m | 2026-11-15 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/placer-et-plafonner/#mettre-en-pratique) |
| 23 | [`cka-rbac-serviceaccount`](labs/cka-rbac-serviceaccount/) | Donner une identité à une application : ServiceAccount, Role, RoleBinding | cluster-architecture-installation-configuration | 20m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/serviceaccounts-developpeurs/) |
| 24 | [`k8s-challenge-identite-et-droits-minimaux`](labs/k8s-challenge-identite-et-droits-minimaux/) | Donner à une application sa propre identité et le moindre droit | cluster-architecture-installation-configuration | 40m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/identite-et-droits-minimaux/#mettre-en-pratique) |
| 25 | [`k8s-epreuve-livrer-une-application`](labs/k8s-epreuve-livrer-une-application/) | Épreuve du niveau 3 : placer, sécuriser et livrer une application | capstone, plusieurs domaines | 120m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/epreuves/livrer-une-application/) |
| 26 | [`k8s-lire-les-interfaces-d-un-noeud`](labs/k8s-lire-les-interfaces-d-un-noeud/) | Lire les interfaces CRI, CNI et CSI d'un nœud | cluster-architecture-installation-configuration | 20m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/cni-csi-cri/#mettre-en-pratique) |
| 27 | [`cka-initialiser-un-plan-de-controle`](labs/cka-initialiser-un-plan-de-controle/) | Initialiser un plan de contrôle avec kubeadm | cluster-architecture-installation-configuration | 45m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/kubeadm/#mettre-en-pratique) |
| 28 | [`cka-joindre-un-noeud-kubeadm`](labs/cka-joindre-un-noeud-kubeadm/) | Joindre un worker à un cluster kubeadm | cluster-architecture-installation-configuration | 30m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/kubeadm-joindre-un-noeud/#mettre-en-pratique) |
| 29 | [`cka-control-plane-haute-disponibilite`](labs/cka-control-plane-haute-disponibilite/) | Monter un plan de contrôle kubeadm à trois nœuds derrière un répartiteur, et en perdre un | cluster-architecture-installation-configuration | 40m | 2026-11-16 | [leçon](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/ha-control-plane/) |
| 30 | [`k8s-challenge-installer-un-cluster`](labs/k8s-challenge-installer-un-cluster/) | Installer un cluster kubeadm, y joindre un nœud et rendre le plan de contrôle hautement disponible | cluster-architecture-installation-configuration | 60m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/installer-un-cluster/#mettre-en-pratique) |
| 31 | [`cka-etcd-sante-et-defragmentation`](labs/cka-etcd-sante-et-defragmentation/) | Contrôler la santé d'etcd et défragmenter sa base | cluster-architecture-installation-configuration | 25m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/etcd/#mettre-en-pratique) |
| 32 | [`cka-etcd-backup-restore`](labs/cka-etcd-backup-restore/) | Sauvegarder etcd, puis restaurer le cluster depuis un instantané | cluster-architecture-installation-configuration | 25m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/backup-restore/) |
| 33 | [`k8s-detecter-les-api-depreciees`](labs/k8s-detecter-les-api-depreciees/) | Détecter et migrer les API retirées | cluster-architecture-installation-configuration | 30m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/api-deprecations/#mettre-en-pratique) |
| 34 | [`k8s-challenge-migrer-les-api-retirees`](labs/k8s-challenge-migrer-les-api-retirees/) | Détecter et migrer les API retirées avant une montée de version | cluster-architecture-installation-configuration | 40m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/migrer-les-api-retirees/#mettre-en-pratique) |
| 35 | [`kubeadm-verifier-et-renouveler-les-certificats`](labs/kubeadm-verifier-et-renouveler-les-certificats/) | Vérifier et renouveler les certificats d'un cluster kubeadm | cluster-architecture-installation-configuration | 30m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/pki-cluster-kubernetes/#mettre-en-pratique) |
| 36 | [`k8s-donner-un-acces-par-csr`](labs/k8s-donner-un-acces-par-csr/) | Donner un accès humain par une CertificateSigningRequest | cluster-architecture-installation-configuration | 25m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/pki-cluster-kubernetes/#mettre-en-pratique) |
| 37 | [`k8s-challenge-sauvegarder-et-restaurer`](labs/k8s-challenge-sauvegarder-et-restaurer/) | Challenge : sauvegarder, restaurer et remettre un cluster en ordre | cluster-architecture-installation-configuration | 50m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/sauvegarder-et-restaurer/#mettre-en-pratique) |
| 38 | [`k8s-observer-la-sante-d-un-cluster`](labs/k8s-observer-la-sante-d-un-cluster/) | Rendre lisible la santé d'un cluster et rédiger son bulletin | troubleshooting | 25m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/observer-sante-cluster-kubernetes/) |
| 39 | [`k8s-reperer-les-signaux-d-un-cluster`](labs/k8s-reperer-les-signaux-d-un-cluster/) | Repérer les signaux clés d'un cluster et les alerter en PromQL | troubleshooting | 35m | 2026-11-23 | [leçon](https://www.stephane-robert.info/docs/observabilite/pratiques/observabilite-kubernetes/#mettre-en-pratique) |
| 40 | [`k8s-interroger-prometheus-en-promql`](labs/k8s-interroger-prometheus-en-promql/) | Répondre aux questions d'exploitation en PromQL | troubleshooting | 35m | 2026-11-23 | [leçon](https://www.stephane-robert.info/docs/outils/observabilite/metriques/prometheus/promql/#mettre-en-pratique) |
| 41 | [`k8s-reconstituer-un-incident-par-les-evenements`](labs/k8s-reconstituer-un-incident-par-les-evenements/) | Reconstituer un incident à partir des Events d'un namespace | troubleshooting | 20m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/analyser-evenements-kubernetes/) |
| 42 | [`cka-troubleshoot-crashloopbackoff`](labs/cka-troubleshoot-crashloopbackoff/) | Sortir un Deployment du CrashLoopBackOff | troubleshooting | 15m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/crashloopbackoff-kubernetes/) |
| 43 | [`cka-placer-un-pod-pending`](labs/cka-placer-un-pod-pending/) | Lire pourquoi quatre Pods restent en Pending et placer chacun | troubleshooting | 25m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/pods-pending-kubernetes/) |
| 44 | [`cka-troubleshoot-imagepullbackoff`](labs/cka-troubleshoot-imagepullbackoff/) | Sortir un Pod de l'ImagePullBackOff | troubleshooting | 10m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/imagepullbackoff-kubernetes/) |
| 45 | [`cka-troubleshoot-apiserver`](labs/cka-troubleshoot-apiserver/) | Remettre l'API server en service | troubleshooting | 15m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/cluster-troubleshooting/#mettre-en-pratique) |
| 46 | [`cka-static-pod`](labs/cka-static-pod/) | Poser un Pod statique sur un worker, sans passer par l'API | cluster-architecture-installation-configuration | 10m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/cluster-troubleshooting/#mettre-en-pratique) |
| 47 | [`cka-troubleshoot-kubelet`](labs/cka-troubleshoot-kubelet/) | Réparer un kubelet qui refuse de démarrer | troubleshooting | 15m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/depanner-un-noeud-kubernetes/#mettre-en-pratique) |
| 48 | [`cka-troubleshoot-node-notready`](labs/cka-troubleshoot-node-notready/) | Ramener un nœud NotReady dans le cluster | troubleshooting | 15m | 2027-01-02 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/depanner-un-noeud-kubernetes/#mettre-en-pratique) |
| 49 | [`k8s-challenge-depanner-une-application`](labs/k8s-challenge-depanner-une-application/) | Remettre en service une application en panne et son cluster | troubleshooting | 60m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/depanner-une-application/#mettre-en-pratique) |
| 50 | [`k8s-modifier-une-ressource-en-production`](labs/k8s-modifier-une-ressource-en-production/) | Modifier un Deployment en production sans perdre un conteneur, et résorber la dérive | workloads-scheduling | 25m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-edit-patch-replace/) |
| 51 | [`k8s-challenge-ramener-le-cluster-au-depot`](labs/k8s-challenge-ramener-le-cluster-au-depot/) | Ramener au dépôt Git les modifications faites en direct | workloads-scheduling | 35m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/ramener-le-cluster-au-depot/#mettre-en-pratique) |
| 52 | [`cka-node-drain-cordon`](labs/cka-node-drain-cordon/) | Vider un worker pour une maintenance, sans couper le service | cluster-architecture-installation-configuration | 15m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/preparer-maintenance-cluster-kubernetes/) |
| 53 | [`cka-etiqueter-et-isoler-un-noeud`](labs/cka-etiqueter-et-isoler-un-noeud/) | Étiqueter un nœud, afficher son rôle et le réserver à une équipe | troubleshooting | 20m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/gerer-noeuds-kubernetes/) |
| 54 | [`cka-kubeadm-upgrade`](labs/cka-kubeadm-upgrade/) | Monter un cluster d'une version mineure, sans interrompre ce qui tourne | cluster-architecture | 40m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/mettre-a-jour-cluster-kubernetes/) |
| 55 | [`k8s-challenge-maintenir-un-noeud`](labs/k8s-challenge-maintenir-un-noeud/) | Vider, maintenir et remettre en service un nœud, puis monter le cluster de version | cluster-architecture-installation-configuration | 60m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/maintenir-un-noeud/#mettre-en-pratique) |
| 56 | [`k8s-faire-la-routine-d-exploitation`](labs/k8s-faire-la-routine-d-exploitation/) | Résorber une semaine d'accumulation sans effacer la preuve | troubleshooting | 20m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/taches-quotidiennes-admin-kubernetes/) |
| 57 | [`k8s-challenge-garantir-la-disponibilite`](labs/k8s-challenge-garantir-la-disponibilite/) | Garantir la disponibilité d'une application pendant une maintenance | workloads-scheduling | 45m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/garantir-la-disponibilite/#mettre-en-pratique) |
| 58 | [`k8s-mesurer-un-slo-et-ecrire-un-runbook`](labs/k8s-mesurer-un-slo-et-ecrire-un-runbook/) | Écrire un runbook qui se rejoue, et mesurer le SLO d'une application | troubleshooting | 30m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/sre-exploitation-kubernetes/#mettre-en-pratique) |
| 59 | [`k8s-epreuve-administrer-un-cluster`](labs/k8s-epreuve-administrer-un-cluster/) | Épreuve du niveau 4 : administrer un cluster | capstone, plusieurs domaines | 180m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/epreuves/administrer-un-cluster/) |
| 60 | [`cka-capstone-portail`](labs/cka-capstone-portail/) | Capstone : remettre le portail en service, sans personne à qui demander | capstone, plusieurs domaines | 45m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/exercices/) |
| 61 | [`cka-examen-blanc`](labs/cka-examen-blanc/) | Examen blanc CKA : 17 tâches en 120 minutes | capstone, plusieurs domaines | 120m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/exercices/) |

### CKAD, Certified Kubernetes Application Developer

Cinq domaines orientés application. « Application Environment, Configuration and Security » pèse 25 %, le plus lourd des cinq.

48 lab(s).

| # | Lab | Titre | Domaine du blueprint | Durée | Validé | Leçon jumelée |
|---|---|---|---|---|---|---|
| 1 | [`k8s-lire-l-etat-d-un-pod-en-erreur`](labs/k8s-lire-l-etat-d-un-pod-en-erreur/) | Lire l'état d'un Pod en erreur | application-observability | 20m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-get-describe-logs-top/#mettre-en-pratique) |
| 2 | [`k8s-diagnostiquer-un-pod`](labs/k8s-diagnostiquer-un-pod/) | Diagnostiquer deux Pods en échec | application-observability | 20m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/pods/#mettre-en-pratique) |
| 3 | [`k8s-lire-les-replicasets`](labs/k8s-lire-les-replicasets/) | Remonter d'un Pod à son Deployment | application-deployment | 20m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/replicasets/#mettre-en-pratique) |
| 4 | [`ckad-rolling-update-strategy`](labs/ckad-rolling-update-strategy/) | Régler une mise à jour progressive : maxSurge et maxUnavailable | application-deployment | 15m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/rolling-updates-rollbacks/#mettre-en-pratique) |
| 5 | [`k8s-labels-et-selecteurs`](labs/k8s-labels-et-selecteurs/) | Étiqueter et sélectionner des Pods | application-design | 15m | 2027-01-02 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-label-annotate/#mettre-en-pratique) |
| 6 | [`ckad-expose-service`](labs/ckad-expose-service/) | Exposer un Deployment par un Service ClusterIP | services-networking | 10m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/services/#mettre-en-pratique) |
| 7 | [`ckad-blue-green-deployment`](labs/ckad-blue-green-deployment/) | Basculer le trafic d'une version à l'autre : blue-green | application-deployment | 15m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/services/#mettre-en-pratique) |
| 8 | [`ckad-service-nodeport-reparer`](labs/ckad-service-nodeport-reparer/) | Réparer un Service NodePort | services-networking | 20m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/services/#mettre-en-pratique) |
| 9 | [`k8s-atteindre-une-application`](labs/k8s-atteindre-une-application/) | Atteindre une application : expose et port-forward | services-networking | 15m | 2027-01-02 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-expose-port-forward-proxy/#mettre-en-pratique) |
| 10 | [`k8s-configurer-par-configmap`](labs/k8s-configurer-par-configmap/) | Configurer une application par ConfigMap | application-environment | 20m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/configmaps/#mettre-en-pratique) |
| 11 | [`ckad-secret-injection-protection`](labs/ckad-secret-injection-protection/) | Changer un mot de passe qui a fuité et le sortir du manifeste | application-environment | 20m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/secrets/#mettre-en-pratique) |
| 12 | [`ckad-configmap-secret-injection`](labs/ckad-configmap-secret-injection/) | Injecter configuration et secrets dans un Pod | application-environment | 15m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/secrets/#mettre-en-pratique) |
| 13 | [`k8s-isoler-par-namespace`](labs/k8s-isoler-par-namespace/) | Isoler une application dans un namespace | application-design | 15m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/namespaces/#mettre-en-pratique) |
| 14 | [`k8s-extraire-avec-kubectl`](labs/k8s-extraire-avec-kubectl/) | Extraire des champs avec JSONPath et custom-columns | application-observability | 15m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl/#mettre-en-pratique) |
| 15 | [`k8s-challenge-relier-config-et-service`](labs/k8s-challenge-relier-config-et-service/) | Relier un ConfigMap, un Secret et un Service à un Deployment | application-environment | 30m | 2026-11-11 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/relier-config-et-service/#mettre-en-pratique) |
| 16 | [`k8s-epreuve-livrer-et-mettre-a-jour`](labs/k8s-epreuve-livrer-et-mettre-a-jour/) | Épreuve du niveau 1 : livrer et mettre à jour une application | capstone, plusieurs domaines | 60m | 2026-11-12 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/epreuves/livrer-et-mettre-a-jour/) |
| 17 | [`k8s-explorer-l-api`](labs/k8s-explorer-l-api/) | Explorer l'API avec api-resources et explain | application-deployment | 25m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-api-resources-explain/#mettre-en-pratique) |
| 18 | [`k8s-ecrire-un-manifeste`](labs/k8s-ecrire-un-manifeste/) | Écrire et valider un manifeste | application-deployment | 30m | 2026-11-20 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/ecrire-manifests/#mettre-en-pratique) |
| 19 | [`k8s-creer-ou-appliquer`](labs/k8s-creer-ou-appliquer/) | Créer ou appliquer : apply, server-side apply et prune | application-deployment | 30m | 2026-11-11 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-create-apply/#mettre-en-pratique) |
| 20 | [`k8s-verifier-et-attendre`](labs/k8s-verifier-et-attendre/) | Prévisualiser avec diff, attendre avec wait | application-deployment | 25m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-wait-diff/#mettre-en-pratique) |
| 21 | [`ckad-kustomize-overlays`](labs/ckad-kustomize-overlays/) | Une base Kustomize et deux overlays, recette et production | application-deployment | 30m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kustomize/#mettre-en-pratique) |
| 22 | [`k8s-challenge-appliquer-et-verifier-ses-manifests`](labs/k8s-challenge-appliquer-et-verifier-ses-manifests/) | Appliquer et vérifier ses manifests, d'après un cahier des charges | application-deployment | 45m | 2026-12-30 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/appliquer-et-verifier-ses-manifests/#mettre-en-pratique) |
| 23 | [`k8s-inspecter-et-restaurer-une-release-helm`](labs/k8s-inspecter-et-restaurer-une-release-helm/) | Inspecter une release Helm en échec et la restaurer | application-deployment | 20m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/helm/commande-helm/) |
| 24 | [`ckad-helm-install-upgrade`](labs/ckad-helm-install-upgrade/) | Installer, mettre à jour et revenir en arrière avec Helm 4 | application-deployment | 15m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/helm/install-releases/) |
| 25 | [`k8s-surcharger-les-values-d-un-chart-helm`](labs/k8s-surcharger-les-values-d-un-chart-helm/) | Surcharger les values d'un chart Helm sans tomber dans le piège du typage | application-deployment | 20m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/helm/values/) |
| 26 | [`k8s-gerer-les-images`](labs/k8s-gerer-les-images/) | Figer une image par digest et tirer d'un registre privé | application-deployment | 30m | 2026-12-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/images-kubernetes/#mettre-en-pratique) |
| 27 | [`k8s-gitops-corriger-un-ecart`](labs/k8s-gitops-corriger-un-ecart/) | Corriger un écart entre Git et la production avec Argo CD | application-deployment | 45m | 2027-01-02 | [leçon](https://www.stephane-robert.info/docs/devops/delivery/gitops/) |
| 28 | [`k8s-challenge-livrer-avec-helm-et-gitops`](labs/k8s-challenge-livrer-avec-helm-et-gitops/) | Livrer une application avec Helm et GitOps, depuis une image construite | application-deployment | 60m | 2026-11-22 | [leçon](https://www.stephane-robert.info/docs/devops/delivery/gitops/) |
| 29 | [`ckad-init-container`](labs/ckad-init-container/) | Réparer le gardien d'une application avec un init container | application-design | 20m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/init-containers-sidecars/#mettre-en-pratique) |
| 30 | [`ckad-multi-container-sidecar`](labs/ckad-multi-container-sidecar/) | Un sidecar natif qui suit les logs de l'application | application-design | 20m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/init-containers-sidecars/#mettre-en-pratique) |
| 31 | [`ckad-job-cronjob`](labs/ckad-job-cronjob/) | Un Job à complétions parallèles et un CronJob | application-design | 20m | 2026-12-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/jobs-cronjobs/#mettre-en-pratique) |
| 32 | [`k8s-challenge-executer-et-planifier-des-taches`](labs/k8s-challenge-executer-et-planifier-des-taches/) | Exécuter des tâches ponctuelles et planifiées avec Jobs et CronJobs | application-design | 40m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/executer-et-planifier-des-taches/#mettre-en-pratique) |
| 33 | [`ckad-volumes-partage-entre-conteneurs`](labs/ckad-volumes-partage-entre-conteneurs/) | Faire lire à un conteneur ce qu'un autre écrit, et pas le reste | application-design | 20m | 2026-12-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/volumes-applicatifs/#mettre-en-pratique) |
| 34 | [`k8s-challenge-composer-un-pod-multi-conteneurs`](labs/k8s-challenge-composer-un-pod-multi-conteneurs/) | Composer un Pod multi-conteneurs : init container, sidecar natif, volumes partagés | application-design | 40m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/composer-un-pod-multi-conteneurs/#mettre-en-pratique) |
| 35 | [`ckad-probes-all-types`](labs/ckad-probes-all-types/) | Trois sondes sur un Pod : startup, liveness, readiness | application-observability | 20m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/probes/#mettre-en-pratique) |
| 36 | [`ckad-pod-resources-labels`](labs/ckad-pod-resources-labels/) | Un Pod à deux conteneurs et ses budgets de ressources | application-design | 15m | 2026-12-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/requests-limits/#mettre-en-pratique) |
| 37 | [`ckad-in-place-pod-vertical-scaling`](labs/ckad-in-place-pod-vertical-scaling/) | Redimensionner un Pod en place, sans le redémarrer | application-environment | 15m | 2026-12-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/requests-limits/#mettre-en-pratique) |
| 38 | [`ckad-troubleshoot-missing-configmap`](labs/ckad-troubleshoot-missing-configmap/) | Un Pod bloqué par une ConfigMap qui n'existe pas | application-observability | 15m | 2026-12-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/debug-applications/#mettre-en-pratique) |
| 39 | [`k8s-challenge-manifest-robuste`](labs/k8s-challenge-manifest-robuste/) | Livrer un manifeste robuste à partir d'un cahier des charges | application-deployment | 60m | 2026-11-15 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/manifest-robuste/#mettre-en-pratique) |
| 40 | [`k8s-rendre-une-application-conforme-12-facteurs`](labs/k8s-rendre-une-application-conforme-12-facteurs/) | Rendre une application conforme au 12-factor sur Kubernetes | application-design | 30m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/cloud-native/application-12-factor-kubernetes/) |
| 41 | [`ckad-networkpolicy-ingress-egress`](labs/ckad-networkpolicy-ingress-egress/) | Cloisonner trois tiers avec des NetworkPolicy ingress et egress | services-networking | 20m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/network-policies/#mettre-en-pratique) |
| 42 | [`ckad-crd-ressource-personnalisee`](labs/ckad-crd-ressource-personnalisee/) | Utiliser une ressource personnalisée, lire les refus de son schéma, la débloquer | workloads | 25m | 2026-11-12 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operators-crds-developpeurs/#mettre-en-pratique) |
| 43 | [`k8s-epreuve-deployer-une-application`](labs/k8s-epreuve-deployer-une-application/) | Épreuve du niveau 2 : déployer une application qui garde ses données | capstone, plusieurs domaines | 90m | 2026-11-12 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/epreuves/deployer-une-application/) |
| 44 | [`ckad-security-context-hardened`](labs/ckad-security-context-hardened/) | Durcir un Pod avec un securityContext | application-environment | 15m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/security-context/) |
| 45 | [`ckad-rbac-role-rolebinding`](labs/ckad-rbac-role-rolebinding/) | Donner un accès en lecture seule aux Pods avec RBAC | application-environment | 15m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/rbac/) |
| 46 | [`ckad-troubleshoot-crashloop`](labs/ckad-troubleshoot-crashloop/) | Trois Pods en CrashLoopBackOff, trois causes | application-observability | 15m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/crashloopbackoff-kubernetes/) |
| 47 | [`ckad-capstone-boutique`](labs/ckad-capstone-boutique/) | Capstone : livrer la boutique, à partir du seul cahier des charges | capstone, plusieurs domaines | 45m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/exercices/) |
| 48 | [`ckad-examen-blanc`](labs/ckad-examen-blanc/) | Examen blanc CKAD : 17 tâches en 120 minutes | capstone, plusieurs domaines | 120m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/exercices/) |

### CKS, Certified Kubernetes Security Specialist

Six domaines. Trois d'entre eux pèsent 20 % chacun, soit 60 % à eux seuls. Plusieurs compétences y sont invérifiables sur un cluster en conteneur, ce qui est la raison d'être des VM de ce catalogue.

39 lab(s).

| # | Lab | Titre | Domaine du blueprint | Durée | Validé | Leçon jumelée |
|---|---|---|---|---|---|---|
| 1 | [`cks-ingress-tls`](labs/cks-ingress-tls/) | Servir un site en HTTPS avec son propre certificat, et non celui du contrôleur | cluster-setup | 25m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/ingress/#mettre-en-pratique) |
| 2 | [`cks-networkpolicy-default-deny`](labs/cks-networkpolicy-default-deny/) | Tout interdire, puis rouvrir le strict nécessaire, DNS compris | cluster-setup | 20m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/network-policies/) |
| 3 | [`cks-security-context-immutable`](labs/cks-security-context-immutable/) | Rendre un conteneur immuable sans le faire tomber | minimize-vulnerabilities | 20m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/security-context/) |
| 4 | [`cks-rbac-least-privilege`](labs/cks-rbac-least-privilege/) | Retirer cluster-admin à un compte de service, sans le priver de son travail | cluster-hardening | 20m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/rbac/) |
| 5 | [`k8s-emettre-un-certificat-avec-cert-manager`](labs/k8s-emettre-un-certificat-avec-cert-manager/) | Émettre des certificats avec cert-manager et une CA interne | cluster-hardening | 35m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/cert-manager/#mettre-en-pratique) |
| 6 | [`k8s-detecter-une-persistance`](labs/k8s-detecter-une-persistance/) | Repérer et retirer ce qu'un attaquant a laissé derrière lui | cluster-hardening | 30m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/persistance-attaquant-cluster/) |
| 7 | [`k8s-contenir-un-deni-de-service`](labs/k8s-contenir-un-deni-de-service/) | Contenir un déni de service dans son namespace | cluster-hardening | 30m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/deni-de-service-cluster/) |
| 8 | [`k8s-challenge-contenir-une-attaque`](labs/k8s-challenge-contenir-une-attaque/) | Détecter et contenir une persistance et un déni de service | cluster-hardening | 45m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/contenir-une-attaque/#mettre-en-pratique) |
| 9 | [`cks-api-server-hardening`](labs/cks-api-server-hardening/) | Fermer le profileur de l'API server, sans fermer l'API | cluster-hardening | 25m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/cis-benchmark/) |
| 10 | [`cks-cis-benchmark-remediate`](labs/cks-cis-benchmark-remediate/) | Faire baisser le compte d'un audit CIS, et le vérifier par un second audit | cluster-setup | 30m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/cis-benchmark/) |
| 11 | [`cks-reduire-la-surface-du-noeud`](labs/cks-reduire-la-surface-du-noeud/) | Retirer d'un worker ce qui écoute sans servir Kubernetes | system-hardening | 20m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/durcir-les-noeuds/) |
| 12 | [`cks-restreindre-l-acces-au-noeud`](labs/cks-restreindre-l-acces-au-noeud/) | Restreindre qui se connecte à un worker, et avec quels droits | system-hardening | 25m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/durcir-les-noeuds/) |
| 13 | [`cks-fermer-l-acces-reseau-au-noeud`](labs/cks-fermer-l-acces-reseau-au-noeud/) | Fermer un worker au réseau, sauf les flux dont Kubernetes a besoin | system-hardening | 35m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/durcir-les-noeuds/) |
| 14 | [`cks-restreindre-l-acces-anonyme`](labs/cks-restreindre-l-acces-anonyme/) | Fermer l'API server et le kubelet aux clients anonymes sans casser kubeadm join | cluster-hardening | 35m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/restreindre-acces-api-server/) |
| 15 | [`k8s-challenge-durcir-les-noeuds-et-l-acces-api`](labs/k8s-challenge-durcir-les-noeuds-et-l-acces-api/) | Durcir un nœud worker et l'accès à l'API server, sans casser le cluster | system-hardening | 60m | 2026-11-22 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/durcir-les-noeuds/) |
| 16 | [`cks-apparmor-confiner-un-pod`](labs/cks-apparmor-confiner-un-pod/) | Confiner un Pod avec un profil AppArmor | system-hardening | 25m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/apparmor/) |
| 17 | [`cks-seccomp-profile`](labs/cks-seccomp-profile/) | Interdire un appel système à un conteneur, et le vérifier de l'intérieur | system-hardening | 25m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/seccomp/) |
| 18 | [`cks-pod-security-admission`](labs/cks-pod-security-admission/) | Refuser un Pod privilégié à l'admission, avec Pod Security Admission | minimize-vulnerabilities | 15m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/pod-security-standards/) |
| 19 | [`cks-secure-existing-pod`](labs/cks-secure-existing-pod/) | Reprendre un Pod privilégié en production, sans le priver de son travail | minimize-vulnerabilities | 20m | 2026-11-26 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/pod-security-standards/) |
| 20 | [`cks-validating-admission-policy`](labs/cks-validating-admission-policy/) | Faire refuser une image non épinglée par le cluster lui-même, sans webhook | supply-chain-security | 30m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/validating-admission-policy/) |
| 21 | [`k8s-valider-et-modifier-a-l-admission`](labs/k8s-valider-et-modifier-a-l-admission/) | Débloquer un namespace, puis valider et modifier à l'admission sans webhook | cluster-hardening | 30m | 2026-11-23 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/admission-controllers/#mettre-en-pratique) |
| 22 | [`k8s-imposer-des-regles-avec-gatekeeper`](labs/k8s-imposer-des-regles-avec-gatekeeper/) | Installer Gatekeeper, imposer une règle et lire son audit | minimize-vulnerabilities | 35m | 2026-11-23 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/gatekeeper/#mettre-en-pratique) |
| 23 | [`k8s-challenge-faire-refuser-par-admission`](labs/k8s-challenge-faire-refuser-par-admission/) | Imposer une règle d'admission et vérifier le refus, seul et sans indice | minimize-vulnerabilities | 45m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/faire-refuser-par-admission/#mettre-en-pratique) |
| 24 | [`cks-istio-mtls-lockdown`](labs/cks-istio-mtls-lockdown/) | Exiger le mTLS dans un maillage, et le vérifier par un client qui reste dehors | monitoring-logging | 30m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/mtls-pod-to-pod/) |
| 25 | [`cks-image-pinned-digest`](labs/cks-image-pinned-digest/) | Épingler une image par son digest, et vérifier que le tag ne suffit pas | supply-chain-security | 15m | 2027-01-02 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/supply-chain-security/) |
| 26 | [`cks-dockerfile-static-analysis`](labs/cks-dockerfile-static-analysis/) | Corriger un Dockerfile que l'analyse statique refuse, sans changer l'application | supply-chain-security | 20m | 2027-01-02 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/supply-chain-security/) |
| 27 | [`cks-cosign-verify-image`](labs/cks-cosign-verify-image/) | Signer une image, et vérifier la signature en faisant refuser une autre | supply-chain-security | 30m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/signer-et-verifier-une-image/) |
| 28 | [`cks-image-scanning-trivy`](labs/cks-image-scanning-trivy/) | Remplacer une image criblée de failles, et le vérifier par un second scan | supply-chain-security | 25m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/image-scanning/) |
| 29 | [`k8s-chiffrer-les-secrets-au-repos`](labs/k8s-chiffrer-les-secrets-au-repos/) | Chiffrer les Secrets au repos dans etcd et limiter qui les lit | minimize-vulnerabilities | 35m | 2026-11-23 | [leçon](https://www.stephane-robert.info/docs/securiser/secrets/secrets-kubernetes/#mettre-en-pratique) |
| 30 | [`k8s-challenge-livrer-une-image-verifiee`](labs/k8s-challenge-livrer-une-image-verifiee/) | Ne laisser entrer que des images vérifiées, seul et sans indice | supply-chain-security | 60m | 2026-12-05 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/livrer-une-image-verifiee/#mettre-en-pratique) |
| 31 | [`cks-audit-log-policy`](labs/cks-audit-log-policy/) | Enregistrer qui lit les Secrets, et seulement les métadonnées du reste | monitoring-logging | 25m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/audit-logs/) |
| 32 | [`k8s-challenge-durcir-le-plan-de-controle`](labs/k8s-challenge-durcir-le-plan-de-controle/) | Corriger les écarts CIS d'un cluster, seul et sans indice | cluster-hardening | 50m | 2026-11-14 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/durcir-le-plan-de-controle/#mettre-en-pratique) |
| 33 | [`cks-falco-detecter-un-shell`](labs/cks-falco-detecter-un-shell/) | Faire lever par Falco une alerte sur un shell ouvert dans un namespace protégé | monitoring-logging | 25m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/falco/) |
| 34 | [`cks-runtime-sandbox-gvisor`](labs/cks-runtime-sandbox-gvisor/) | Isoler un Pod du noyau de l'hôte, et le vérifier en lisant sa version du noyau | minimize-vulnerabilities | 25m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/runtime-sandboxes/) |
| 35 | [`k8s-challenge-confiner-et-detecter`](labs/k8s-challenge-confiner-et-detecter/) | Confiner un Pod et détecter une activité anormale, seul et sans indice | monitoring-logging | 75m | 2026-11-15 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/confiner-et-detecter/#mettre-en-pratique) |
| 36 | [`k8s-observer-et-bloquer-avec-tetragon`](labs/k8s-observer-et-bloquer-avec-tetragon/) | Observer la lecture d'un fichier sensible avec Tetragon, puis la bloquer | runtime-security | 35m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/falco-vs-tetragon/#mettre-en-pratique) |
| 37 | [`k8s-epreuve-securiser-un-cluster`](labs/k8s-epreuve-securiser-un-cluster/) | Épreuve du niveau 5 : sécuriser un cluster | capstone, plusieurs domaines | 150m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/epreuves/securiser-un-cluster/) |
| 38 | [`cks-capstone-enclave`](labs/cks-capstone-enclave/) | Capstone : ouvrir une enclave pour une équipe qui n'est pas de confiance | capstone, plusieurs domaines | 45m | 2026-11-13 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/exercices/) |
| 39 | [`cks-examen-blanc`](labs/cks-examen-blanc/) | Examen blanc CKS : 16 tâches en 120 minutes | capstone, plusieurs domaines | 120m | 2026-11-17 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/exercices/) |

### Réseau avancé (CKNE)

Cinq domaines au programme de la CKNE. Service Networking and DNS et Network Security and Policy pèsent 25 % chacun. Les labs tournent sur un cluster Cilium dédié, sans kube-proxy, ou font tourner Istio en mode ambient sur le cluster kubeadm, agrandi d'un second worker.

15 lab(s).

| # | Lab | Titre | Domaine du blueprint | Durée | Validé | Leçon jumelée |
|---|---|---|---|---|---|---|
| 1 | [`k8s-installer-cilium-sans-kube-proxy`](labs/k8s-installer-cilium-sans-kube-proxy/) | Installer Cilium sans kube-proxy | core-infrastructure-and-cni | 45m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/cilium/) |
| 2 | [`k8s-capturer-le-trafic-d-un-pod`](labs/k8s-capturer-le-trafic-d-un-pod/) | Capturer le trafic d'un Pod et désigner la cause de chaque échec | core-infrastructure-and-cni | 40m | 2026-11-16 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/capturer-trafic-pod/) |
| 3 | [`k8s-attacher-une-seconde-interface`](labs/k8s-attacher-une-seconde-interface/) | Donner une seconde interface réseau à un Pod avec Multus | core-infrastructure-and-cni | 35m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/pods-multi-interfaces/) |
| 4 | [`k8s-auditer-les-flux-avec-hubble`](labs/k8s-auditer-les-flux-avec-hubble/) | Auditer les flux réseau avec Hubble | observability | 40m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/hubble/) |
| 5 | [`k8s-challenge-retrouver-les-flux-refuses`](labs/k8s-challenge-retrouver-les-flux-refuses/) | Retrouver, compter et journaliser les flux refusés avec Hubble | observability | 45m | 2026-11-21 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/retrouver-les-flux-refuses/#mettre-en-pratique) |
| 6 | [`k8s-annoncer-un-service-en-bgp`](labs/k8s-annoncer-un-service-en-bgp/) | Annoncer les Pods et les Services à un routeur en BGP | service-networking-and-dns | 40m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/annoncer-services-bgp/) |
| 7 | [`k8s-faire-sortir-le-trafic-par-une-passerelle`](labs/k8s-faire-sortir-le-trafic-par-une-passerelle/) | Faire sortir le trafic d'un Pod par une passerelle d'egress | advanced-traffic-management | 30m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/egress-gateway/) |
| 8 | [`k8s-challenge-reseau-avance`](labs/k8s-challenge-reseau-avance/) | Réparer, ouvrir, faire sortir et auditer les flux d'un cluster Cilium, seul et sans indice | advanced-traffic-management | 60m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/challenges/reseau-avance/#mettre-en-pratique) |
| 9 | [`k8s-relier-deux-clusters`](labs/k8s-relier-deux-clusters/) | Relier deux clusters avec Cilium ClusterMesh | core-infrastructure-and-cni | 30m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/clustermesh/) |
| 10 | [`k8s-servir-une-gateway-en-https`](labs/k8s-servir-une-gateway-en-https/) | Servir une Gateway d'Istio en HTTPS avec un certificat de cert-manager | network-security-policy | 35m | 2026-11-15 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/tls-gateway-api/) |
| 11 | [`k8s-tracer-une-requete-lente`](labs/k8s-tracer-une-requete-lente/) | Tracer une requête lente à travers le maillage Istio | observability | 40m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/tracer-requetes-istio/) |
| 12 | [`k8s-router-des-requetes-d-inference`](labs/k8s-router-des-requetes-d-inference/) | Router des requêtes d'inférence selon la charge des réplicas avec la Gateway API Inference Extension | advanced-traffic-management | 35m | 2026-11-15 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/trafic-llm/) |
| 13 | [`k8s-filtrer-en-l7-avec-cilium`](labs/k8s-filtrer-en-l7-avec-cilium/) | Servir un Gateway et filtrer en L7 avec Cilium | network-security-policy | 35m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/reseau-avance/cilium-gateway-l7/) |
| 14 | [`k8s-epreuve-reseau-avance`](labs/k8s-epreuve-reseau-avance/) | Épreuve du niveau 6 : exposer et protéger un service sur Cilium | capstone, plusieurs domaines | 120m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/epreuves/reseau-avance/) |
| 15 | [`ckne-capstone-relier-deux-sites`](labs/ckne-capstone-relier-deux-sites/) | Capstone : relier deux sites, annoncer un Service au réseau et le servir en HTTPS | capstone, plusieurs domaines | 75m | 2026-11-18 | [leçon](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckne/exercices/) |

Total : **172 lab(s)**. La colonne « Validé » porte la date du dernier passage de `scripts/valider-labs.py`, qui joue le lab dans les deux sens et vérifie qu'il ne laisse aucune trace. Un lab livrable n'est pas un lab validé.

**Runtime validé : Kubernetes v1.37.0, v1.37.2, v1.37.3, v1.37.4.** **Curriculum de référence : CKA v1.37, CKAD v1.37, CKS v1.37, KCNA PDF 2026-03-22 (c2df915), CKNE PDF 2026-10-01 (f423fa4)** ([cncf/curriculum](https://github.com/cncf/curriculum)). Les deux n'avancent pas à la même vitesse : les labs tournent sur un Kubernetes plus récent que le curriculum publié, et les annoncer séparément évite de laisser croire que l'examen porte sur la version du runtime.

<!-- LABS:END -->

## Contribuer

Les règles d'écriture d'un lab, la doctrine de test et les pièges du dépôt
vivent dans [`CONTRIBUTING.md`](CONTRIBUTING.md).

Un lab n'est validé que joué **dans les deux sens**, et sans trace :

```bash
python3 scripts/valider-labs.py --lab <id>
```

Le validateur photographie le cluster, joue le lab, vérifie que les tests
rendent 0 avant le travail et 100 après la solution du formateur, nettoie,
rejoue, puis compare le cluster à sa photographie. Un namespace oublié rend le
lab ROUGE : ce n'est pas lui qui en paierait le prix, c'est le lab suivant. Le
résultat de chaque lab, date et version de Kubernetes comprises, est dans
[`validation-labs.json`](validation-labs.json).

## Ce que la confrontation au cluster a corrigé dans les leçons

Chaque lab est jumelé à une leçon du blog, et l'écrire oblige à jouer ce que la
leçon affirme. Quatre erreurs y ont été relevées et corrigées, dont deux qui
rendaient une procédure inopérante :

- la procédure de restauration d'etcd arrêtait le kubelet, ce qui n'arrête pas
  le conteneur etcd : rien n'était restauré ;
- une restauration etcd ne change pas l'identité du membre sur un cluster
  kubeadm, contrairement à ce qui était écrit, parce qu'elle se recalcule à
  partir des URL de pair et du jeton de cluster.

La formation enseigne, ce catalogue éprouve : ce qu'il contredit remonte au
blog.

## Licence

Copyright (c) 2026 Stéphane Robert, https://www.stephane-robert.info

Ce catalogue est publié sous licence
[Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE). Vous
pouvez le partager et l'adapter, y compris commercialement, à une condition :
créditer Stéphane Robert, lier le blog, et indiquer si vous avez modifié le
contenu, sans laisser entendre que l'auteur approuve votre usage.

Le fichier `LICENSE` ne contient que le texte officiel de la licence, sans
en-tête ajouté : c'est ce qui permet à GitHub de la reconnaître.
