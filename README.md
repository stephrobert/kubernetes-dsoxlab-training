# Kubernetes DevSecOps Training: labs for the Kubernetes certifications

**Language:** [English](./README.md) · [Français](./README.fr.md)

[![CI](https://github.com/stephrobert/kubernetes-dsoxlab-training/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/kubernetes-dsoxlab-training/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/kubernetes-dsoxlab-training?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/kubernetes-dsoxlab-training)
[![Plumber compliance](https://score.getplumber.io/github.com/stephrobert/kubernetes-dsoxlab-training.svg)](https://score.getplumber.io/github.com/stephrobert/kubernetes-dsoxlab-training)
[![SLSA 3](https://slsa.dev/images/gh-badge-level3.svg)](https://slsa.dev)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](LICENSE)

A catalogue of **verifiable labs and capstones** for the
[Kubernetes training](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/)
on Stéphane Robert's blog. Played by the
[dsoxlab](https://github.com/stephrobert/dsoxlab) CLI. The site lists them, by
certification and by lab type, on its
[Kubernetes labs page](https://www.stephane-robert.info/en/labs/kubernetes/).

## What it is

A **micro-lab** exercises one competency named by the blueprint, and says so in
its title. A **capstone** names none: it hands over a situation, the pass
mark of its exam (66 % for the CKA and the CKAD, 67 % for the CKS), and
leaves you to pick the tools.

**The CKA, the CKAD, the CKS and the CKNE are hands-on exams.** The candidate
repairs or builds on a real cluster: they do not pick the right answer out of
four. For these four, a quiz is not enough, and this catalogue gives the learner the
means to **prove** they can do the work. The **KCNA** and the **KCSA** are
multiple-choice exams: the site prepares them with its pages and its mock
exams, and the labs here help understand what the questions are about.

Every lab sets an initial state, states a goal, and validates by reading **the
state of the system**, never the commands typed.

## Requirements

- **Python 3.11+ and [`uv`](https://docs.astral.sh/uv/)**
- **`git`**
- **A hypervisor**, because every lab here is `runtime: vm`: either
  **libvirt/KVM** (with `terraform` and the `dmacvicar/libvirt` provider) or
  **Incus**. The provider is declared as a list in [`meta.yml`](meta.yml), and
  **a list does not resolve on its own**: pick one with
  `dsoxlab use --provider kvm`.
- **About 11 GB of free RAM and 75 GB of disk** for the three machines, and
  the next section says why there are three. A single module asks for less: the
  labs of the Fundamentals module run on the kind host alone, **4 GB and
  30 GB**, and the kubeadm labs on the other two, **6.5 GB and 45 GB**. These
  sizes are measured, not estimated, and [`meta.yml`](meta.yml) carries the
  reading.
- **The Ansible collections** of [`requirements.yml`](requirements.yml), whose
  versions are **pinned on purpose** to a commit of their Git repository: the
  ones that validated the catalogue, never Galaxy.
- **Outbound network access** on first provision, to pull the base image and
  the Kubernetes packages.

`dsoxlab doctor` says what this repository needs and what it does not, and
tells apart a check that failed from one it could not measure.

## Install

`dsoxlab` is published on [PyPI](https://pypi.org/project/dsoxlab/). Install it
as a standalone tool, so it stays out of this repository:

```bash
# 1. The dsoxlab CLI (external tool, stays out of this repo)
uv tool install dsoxlab

# 2. This lab catalogue
git clone https://github.com/stephrobert/kubernetes-dsoxlab-training.git
cd kubernetes-dsoxlab-training

# 3. The Ansible collections, at the bounded versions
ansible-galaxy collection install -r requirements.yml --no-deps

# 4. Check the contract and the machine
dsoxlab validate-structure
dsoxlab doctor
```

### Your first lab, in five minutes

The cluster has to exist first: nothing here runs on your own host.

```bash
export LAB_HOME=$PWD
dsoxlab use --provider kvm           # a list of providers does not resolve on its own
dsoxlab provision                    # creates the three machines and the cluster

dsoxlab list-labs
dsoxlab run       cks-apparmor-confiner-un-pod
dsoxlab challenge cks-apparmor-confiner-un-pod
dsoxlab check     cks-apparmor-confiner-un-pod

dsoxlab destroy                             # gives the machines back
```

`provision` exits non-zero if a host does not answer, and names the orphan
domains it left behind rather than claiming success. Running `check` on a lab
you never started measures nothing, and says so rather than recording a 0.

### Keeping it up to date

```bash
uv tool upgrade dsoxlab        # the engine, published on PyPI
git -C <this repo> pull        # the catalogue
```

The engine and the catalogue move independently: a new `dsoxlab` never requires
re-cloning the labs, and new labs never require upgrading the tool, as long as
the contract version matches.

## How it works

### The engine, documented where it lives

This catalog is played by `dsoxlab`, which documents its own contract and
commands. This README does not repeat them, so that it cannot drift when the
engine changes (dsoxlab issue #201):

- the contract: `meta.yml`, `lab.yaml`, `lab.<lang>.yaml`, the runtimes and
  their fields: [contract](https://github.com/stephrobert/dsoxlab/blob/main/docs/contract-v1.md);
- the commands and the life of a lab, from `run` to `check`:
  [commands](https://github.com/stephrobert/dsoxlab/blob/main/docs/commands.md) and [playing a lab](https://github.com/stephrobert/dsoxlab/blob/main/docs/learner.md);
- writing a lab, and what `validate-structure` checks:
  [catalog author guide](https://github.com/stephrobert/dsoxlab/blob/main/docs/catalog-author.md).

This repository declares only its `infra:` block in `meta.yml` (network
`lab-k8s`, `10.10.50.0/24`, and the three hosts with their roles) and its
public key in `ssh/`. The Terraform and cloud-init templates are **packaged
inside dsoxlab**, not here.

### Runtimes

| Runtime | What the lab asks for |
|---|---|
| `vm` | the machines provisioned by `dsoxlab provision`. The tests query the API server and enter the nodes. |

Every lab is `vm`, and none declares `runtime.services`: the cluster is the
subject, so it lives in the machines and not on your host.

**Where the cluster comes from depends on the host.** The labs on the two
kubeadm machines find it already up. Those on the kind host see it created by
their own `setup.yaml`, and each creates its own: no `cleanup` destroys its
cluster, because that cluster is its foundation.

### The validation model

Validation **proves the state, it does not trust the learner**. The tests query
the API server and the nodes for what they actually hold, and a lab is proven
**in both directions**: the tests must fail before the work and pass after the
trainer's solution. A test that is green before the work is not a test, it is
an assumption about the setup.

`scripts/valider-labs.py` plays that whole cycle: it photographs the cluster,
plays the lab, checks 0 before and 100 after, cleans up, replays, then compares
the cluster to its photograph. **A forgotten namespace turns the lab RED**, and
that is deliberate: it is not that lab that would pay the price, it is the next
one. Every lab's result, with its date and Kubernetes version, is in
[`validation-labs.json`](validation-labs.json).

### Scoring, hints, progress

`check` records a score (tests passed out of total, minus the cost of any hints
revealed). Hints are **base64-encoded** in `challenge/hints.yaml`, so that
opening the file does not give them away, and their cost grows with their
precision. History lives in a SQLite database **local to this repository**.

A capstone declares the **pass mark of its exam** (66 % for the CKA and the
CKAD, 67 % for the CKS), and `submit` turns the
score into a verdict. A run that measured nothing is neither a pass nor a
failure: if every collected test skips, `check` records no score and says why.
A score of 0 would accuse the lab of what is missing from the cluster, which
here is usually the cluster not being provisioned.

### The infrastructure: a kubeadm cluster, and a kind host

Two Ubuntu 24.04 VMs, the distribution the published kubeadm guide recommends:
a control plane, `k8s-cp.lab`, and a worker, `k8s-w1.lab`, reachable over `ssh`
from the control plane as in the exam. The foundation installs a **Kubernetes
1.37** cluster, the version the training teaches, with Calico as the CNI.

**And a third VM for kind.** `k8s-kind.lab`, on Debian 13, carries Docker and
kind: that is where the labs of the training's Fundamentals module run, the
module that teaches on kind. They are therefore played with the tool the
learner will actually have in front of them.

**Then why not kind everywhere?** Because some facts cannot be proven inside a
container. On a kind node, the kubelet refuses an AppArmor Pod with
`Cannot enforce AppArmor: AppArmor is not enabled on the host`. The labs that
prove such facts need real machines; those that teach the basic moves are
played where those moves are learned.

## Certifications prepared by the training

The [Kubernetes training](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/) prepares six certifications from the Linux
Foundation. Format, pass mark and Kubernetes version follow the exam: the pages
of the site are the reference and are kept up to date there, not here. To pick
one, start from [which Kubernetes certification to choose](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/).

| Certification | Format | Preparation | Exam labs in this repository |
| --- | --- | --- | --- |
| KCNA | proctored multiple-choice, 90 min | [KCNA](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/kcna/) · [mock exam](https://www.stephane-robert.info/examens/kcna/) (in French) · [site labs](https://www.stephane-robert.info/en/labs/kcna/) | none: a multiple-choice exam |
| KCSA | proctored multiple-choice, no terminal, 90 min | [KCSA](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/kcsa/) · [mock exam](https://www.stephane-robert.info/examens/kcsa/) (in French) · [site labs](https://www.stephane-robert.info/en/labs/kcsa/) | none: a multiple-choice exam |
| CKAD | hands-on, 2 h, 66 % | [CKAD](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/) · [essential commands](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/essential-commands/) · [exercises](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/exercises/) · [quiz](https://www.stephane-robert.info/examens/ckad/) (in French) · [site labs](https://www.stephane-robert.info/en/labs/ckad/) | `ckad-capstone-boutique`, `ckad-examen-blanc` |
| CKA | hands-on, 2 h, 66 % | [CKA](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/) · [essential commands](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/essential-commands/) · [exercises](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/exercises/) · [quiz](https://www.stephane-robert.info/examens/cka/) (in French) · [site labs](https://www.stephane-robert.info/en/labs/cka/) | `cka-capstone-portail`, `cka-examen-blanc` |
| CKS | hands-on, 2 h, 67 %, CKA required | [CKS](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/) · [essential commands](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/essential-commands/) · [exercises](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/exercises/) · [quiz](https://www.stephane-robert.info/examens/cks/) (in French) · [site labs](https://www.stephane-robert.info/en/labs/cks/) | `cks-capstone-enclave`, `cks-examen-blanc` |
| CKNE | hands-on, 2 h, remote Linux desktop | [CKNE](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckne/) | in preparation: the training level that covers it is being written |

Each hands-on exam has, in this repository, a **capstone** and a **timed mock
exam**, both hosted by the exercises page of the certification. The mock exams
last 120 minutes, give no hint, use the pass mark of the real exam (66 or
67 %), and leave you to keep your own clock. The KCNA and the KCSA are
multiple-choice: there is no exam lab for them, and the labs of the modules
are there to understand, not to pass the exam.

The training is organised in levels: each level ends with a test, and each
module with a challenge, without hints, delivered as the modules are written. [KAIA](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/kaia/) and
[CKIE](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckie/) have an overview page on the site, and no
labs.

## Catalog

<!-- LABS:START -->

One table per exam, in the order `meta.yml` declares. That order is a teaching progression, not the structure of the exam: it goes from what a cluster is made of to diagnosing it, and ends with the capstone, which assumes the rest has been played. The `Blueprint domain` column answers the other question, the one about coverage: what each lab lets you prove.

### KCNA, Kubernetes and Cloud Native Associate

Four domains. Kubernetes Fundamentals weighs 44 %, the heaviest: what a cluster is made of and which component does what, read on a live multi-node cluster.

9 lab(s).

| # | Lab | Title | Blueprint domain | Duration | Validated | Companion lesson |
|---|---|---|---|---|---|---|
| 1 | [`k8s-installer-kubectl`](labs/k8s-installer-kubectl/) | Install and configure kubectl | kubernetes-fundamentals | 20m | 2026-11-11 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/install-and-configure-kubectl/) |
| 2 | [`k8s-creer-un-cluster-kind`](labs/k8s-creer-un-cluster-kind/) | Create a multi-node kind cluster | kubernetes-fundamentals | 15m | 2026-12-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/fundamentals/first-cluster/) |
| 3 | [`k8s-changer-de-contexte`](labs/k8s-changer-de-contexte/) | Switch context and set the default namespace | kubernetes-fundamentals | 20m | 2026-11-12 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubeconfig-and-contexts/) |
| 4 | [`k8s-premier-deploiement`](labs/k8s-premier-deploiement/) | Deploy, expose and scale a first application | kubernetes-fundamentals | 20m | 2026-11-11 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/fundamentals/first-deployment/) |
| 5 | [`k8s-challenge-premier-deploiement`](labs/k8s-challenge-premier-deploiement/) | Ship the storefront and bring the stock service back | kubernetes-fundamentals | 30m | 2027-01-02 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/ship-the-storefront/#put-it-into-practice) |
| 6 | [`k8s-suivre-un-pod-de-kubectl-au-conteneur`](labs/k8s-suivre-un-pod-de-kubectl-au-conteneur/) | Follow a Pod from kubectl to the container | kubernetes-fundamentals | 20m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/architecture/) |
| 7 | [`k8s-observer-la-reconciliation`](labs/k8s-observer-la-reconciliation/) | Watch the control plane reconcile | kubernetes-fundamentals | 20m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/control-plane/) |
| 8 | [`k8s-lire-un-node`](labs/k8s-lire-un-node/) | Read what a worker Node declares | kubernetes-fundamentals | 15m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/worker-nodes/) |
| 9 | [`k8s-challenge-lire-un-cluster`](labs/k8s-challenge-lire-un-cluster/) | Read a cluster: which component does what | kubernetes-fundamentals | 30m | 2026-11-11 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/read-a-cluster/#put-it-into-practice) |

### CKA, Certified Kubernetes Administrator

Five domains. Troubleshooting weighs 30 %, more than any other, and it is the one that separates those who know Kubernetes from those who can operate it.

61 lab(s).

| # | Lab | Title | Blueprint domain | Duration | Validated | Companion lesson |
|---|---|---|---|---|---|---|
| 1 | [`cka-deployment-rollout-rollback`](labs/cka-deployment-rollout-rollback/) | Roll back a stuck rollout, then ship the right version | workloads-scheduling | 15m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/deployments/) |
| 2 | [`cka-kubectl-debug`](labs/cka-kubectl-debug/) | Get inside a container with no shell using kubectl debug | troubleshooting | 10m | 2026-12-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/debug-applications/) |
| 3 | [`cka-troubleshoot-networking`](labs/cka-troubleshoot-networking/) | Repair a node's Pod network and read what the network says | troubleshooting | 30m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/pod-networking/) |
| 4 | [`cka-troubleshoot-dns`](labs/cka-troubleshoot-dns/) | Restore the cluster's DNS resolution | troubleshooting | 20m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/coredns/) |
| 5 | [`cka-ingress-path-routing`](labs/cka-ingress-path-routing/) | Route two applications on a single host, and check each gets its own | services-networking | 20m | 2026-11-17 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/ingress/) |
| 6 | [`cka-gateway-api-httproute`](labs/cka-gateway-api-httproute/) | Route with the Gateway API, and repair a route the cluster refuses | services-networking | 35m | 2026-11-17 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/gateway-api/) |
| 7 | [`cka-networkpolicy-isolate-db`](labs/cka-networkpolicy-isolate-db/) | Isolate the database: only the backend gets in | services-networking | 15m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/network-policies/) |
| 8 | [`k8s-challenge-exposer-et-isoler`](labs/k8s-challenge-exposer-et-isoler/) | Expose an application and isolate its flows | services-networking | 45m | 2026-11-17 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/expose-and-isolate/#put-it-into-practice) |
| 9 | [`cka-pv-pvc-storageclass`](labs/cka-pv-pvc-storageclass/) | A persistent volume: PersistentVolume, PersistentVolumeClaim and a Pod that writes | storage | 15m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/storage/) |
| 10 | [`cka-storageclass-provisionnement-dynamique`](labs/cka-storageclass-provisionnement-dynamique/) | Create your StorageClass and get a volume no administrator created | storage | 30m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/storageclass/) |
| 11 | [`k8s-challenge-donnees-qui-survivent`](labs/k8s-challenge-donnees-qui-survivent/) | Keep data beyond the life of a Pod | storage | 40m | 2026-11-15 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/data-that-survives/#put-it-into-practice) |
| 12 | [`cka-statefulset-identite-stable`](labs/cka-statefulset-identite-stable/) | Give each replica a stable identity with a StatefulSet | workloads | 30m | 2026-11-12 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/statefulsets/) |
| 13 | [`cka-daemonset-all-nodes`](labs/cka-daemonset-all-nodes/) | An agent on every node, including the control plane | workloads-scheduling | 10m | 2026-12-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/daemonsets/) |
| 14 | [`cka-operateur-installer-et-configurer`](labs/cka-operateur-installer-et-configurer/) | Install an operator and configure what it runs | workloads | 40m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/operators/) |
| 15 | [`k8s-challenge-choisir-le-bon-workload`](labs/k8s-challenge-choisir-le-bon-workload/) | Choose and deploy the right workload for three needs | workloads | 50m | 2026-11-15 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/choose-the-right-workload/#put-it-into-practice) |
| 16 | [`cka-node-affinity`](labs/cka-node-affinity/) | Placing with nodeAffinity: required constraint and preference | workloads-scheduling | 15m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/affinity-tolerations-and-taints/) |
| 17 | [`cka-taints-tolerations-placement`](labs/cka-taints-tolerations-placement/) | Reserve a node: taint, toleration and nodeSelector | workloads-scheduling | 10m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/affinity-tolerations-and-taints/) |
| 18 | [`k8s-prioriser-et-preempter`](labs/k8s-prioriser-et-preempter/) | Prioritize Pods and watch a preemption | workloads-scheduling | 25m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/priority-and-preemption/) |
| 19 | [`cka-resourcequota-limitrange`](labs/cka-resourcequota-limitrange/) | Cap a namespace without blocking those who forget to declare themselves | workloads-scheduling | 25m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/resource-quotas/) |
| 20 | [`cka-hpa-autoscaling`](labs/cka-hpa-autoscaling/) | Scale out automatically with a HorizontalPodAutoscaler | workloads-scheduling | 20m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/horizontal-pod-autoscaling/) |
| 21 | [`k8s-appliquer-une-recommandation-vpa`](labs/k8s-appliquer-une-recommandation-vpa/) | Apply a VPA recommendation | workloads-scheduling | 25m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/vertical-pod-scaling/) |
| 22 | [`k8s-challenge-placer-et-plafonner`](labs/k8s-challenge-placer-et-plafonner/) | Place Pods, cap a namespace and scale, on your own and without hints | workloads-scheduling | 50m | 2026-11-15 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/place-and-cap/#put-it-into-practice) |
| 23 | [`cka-rbac-serviceaccount`](labs/cka-rbac-serviceaccount/) | Give an application an identity: ServiceAccount, Role, RoleBinding | cluster-architecture-installation-configuration | 20m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/serviceaccounts-for-developers/) |
| 24 | [`k8s-challenge-identite-et-droits-minimaux`](labs/k8s-challenge-identite-et-droits-minimaux/) | Give an application its own identity and the least rights | cluster-architecture-installation-configuration | 40m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/identity-and-least-privilege/#put-it-into-practice) |
| 25 | [`k8s-epreuve-livrer-une-application`](labs/k8s-epreuve-livrer-une-application/) | Level 3 exam: place, secure and deliver an application | capstone, several domains | 120m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/exam-ship-an-application/) |
| 26 | [`k8s-lire-les-interfaces-d-un-noeud`](labs/k8s-lire-les-interfaces-d-un-noeud/) | Read the CRI, CNI and CSI interfaces of a node | cluster-architecture-installation-configuration | 20m | 2026-11-13 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/cni-csi-cri/#mettre-en-pratique) |
| 27 | [`cka-initialiser-un-plan-de-controle`](labs/cka-initialiser-un-plan-de-controle/) | Initialise a control plane with kubeadm | cluster-architecture-installation-configuration | 45m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/install-kubernetes-with-kubeadm/) |
| 28 | [`cka-joindre-un-noeud-kubeadm`](labs/cka-joindre-un-noeud-kubeadm/) | Join a worker node to a kubeadm cluster | cluster-architecture-installation-configuration | 30m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubeadm-join-a-node/) |
| 29 | [`cka-control-plane-haute-disponibilite`](labs/cka-control-plane-haute-disponibilite/) | Build a kubeadm control plane with three nodes behind a load balancer, and lose one | cluster-architecture-installation-configuration | 40m | 2026-11-16 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/ha-control-plane/) |
| 30 | [`k8s-challenge-installer-un-cluster`](labs/k8s-challenge-installer-un-cluster/) | Install a kubeadm cluster, join a node and make the control plane highly available | cluster-architecture-installation-configuration | 60m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/install-a-cluster/#put-it-into-practice) |
| 31 | [`cka-etcd-sante-et-defragmentation`](labs/cka-etcd-sante-et-defragmentation/) | Check etcd health and defragment its database | cluster-architecture-installation-configuration | 25m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/etcd/) |
| 32 | [`cka-etcd-backup-restore`](labs/cka-etcd-backup-restore/) | Back up etcd, then restore the cluster from a snapshot | cluster-architecture-installation-configuration | 25m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/backup-restore/) |
| 33 | [`k8s-detecter-les-api-depreciees`](labs/k8s-detecter-les-api-depreciees/) | Detect and migrate removed APIs | cluster-architecture-installation-configuration | 30m | 2026-11-13 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/api-deprecations/#mettre-en-pratique) |
| 34 | [`k8s-challenge-migrer-les-api-retirees`](labs/k8s-challenge-migrer-les-api-retirees/) | Detect and migrate removed APIs before an upgrade | cluster-architecture-installation-configuration | 40m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/migrate-removed-apis/#put-it-into-practice) |
| 35 | [`kubeadm-verifier-et-renouveler-les-certificats`](labs/kubeadm-verifier-et-renouveler-les-certificats/) | Check and renew the certificates of a kubeadm cluster | cluster-architecture-installation-configuration | 30m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/cluster-pki/) |
| 36 | [`k8s-donner-un-acces-par-csr`](labs/k8s-donner-un-acces-par-csr/) | Give a person access through a CertificateSigningRequest | cluster-architecture-installation-configuration | 25m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/cluster-pki/) |
| 37 | [`k8s-challenge-sauvegarder-et-restaurer`](labs/k8s-challenge-sauvegarder-et-restaurer/) | Challenge: back up, restore and put a cluster back in order | cluster-architecture-installation-configuration | 50m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/back-up-and-restore/#put-it-into-practice) |
| 38 | [`k8s-observer-la-sante-d-un-cluster`](labs/k8s-observer-la-sante-d-un-cluster/) | Make the health of a cluster readable and write its health report | troubleshooting | 25m | 2026-11-16 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/observer-sante-cluster-kubernetes/) |
| 39 | [`k8s-reperer-les-signaux-d-un-cluster`](labs/k8s-reperer-les-signaux-d-un-cluster/) | Spot the key signals of a cluster and alert on them with PromQL | troubleshooting | 35m | 2026-11-23 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/reliability/kubernetes-observability/#put-it-into-practice) |
| 40 | [`k8s-interroger-prometheus-en-promql`](labs/k8s-interroger-prometheus-en-promql/) | Answer operations questions with PromQL | troubleshooting | 35m | 2026-11-23 | [lesson](https://www.stephane-robert.info/en/docs/outils/observabilite/metriques/prometheus/promql/#put-it-into-practice) |
| 41 | [`k8s-reconstituer-un-incident-par-les-evenements`](labs/k8s-reconstituer-un-incident-par-les-evenements/) | Rebuild an incident from the Events of a namespace | troubleshooting | 20m | 2026-11-16 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/analyser-evenements-kubernetes/) |
| 42 | [`cka-troubleshoot-crashloopbackoff`](labs/cka-troubleshoot-crashloopbackoff/) | Get a Deployment out of CrashLoopBackOff | troubleshooting | 15m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/crashloopbackoff/) |
| 43 | [`cka-placer-un-pod-pending`](labs/cka-placer-un-pod-pending/) | Read why four Pods stay Pending and get each one placed | troubleshooting | 25m | 2026-11-16 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/pods-pending-kubernetes/) |
| 44 | [`cka-troubleshoot-imagepullbackoff`](labs/cka-troubleshoot-imagepullbackoff/) | Get a Pod out of ImagePullBackOff | troubleshooting | 10m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/imagepullbackoff/) |
| 45 | [`cka-troubleshoot-apiserver`](labs/cka-troubleshoot-apiserver/) | Bring the API server back into service | troubleshooting | 15m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/cluster-troubleshooting/) |
| 46 | [`cka-static-pod`](labs/cka-static-pod/) | Place a static Pod on a worker, without going through the API | cluster-architecture-installation-configuration | 10m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/cluster-troubleshooting/) |
| 47 | [`cka-troubleshoot-kubelet`](labs/cka-troubleshoot-kubelet/) | Repair a kubelet that refuses to start | troubleshooting | 15m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/troubleshoot-a-node/) |
| 48 | [`cka-troubleshoot-node-notready`](labs/cka-troubleshoot-node-notready/) | Bring a NotReady node back into the cluster | troubleshooting | 15m | 2027-01-02 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/troubleshoot-a-node/) |
| 49 | [`k8s-challenge-depanner-une-application`](labs/k8s-challenge-depanner-une-application/) | Bring a broken application and its cluster back into service | troubleshooting | 60m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/troubleshoot-an-application/#put-it-into-practice) |
| 50 | [`k8s-modifier-une-ressource-en-production`](labs/k8s-modifier-une-ressource-en-production/) | Change a live Deployment without losing a container, and resolve the drift | workloads-scheduling | 25m | 2026-11-16 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-edit-patch-replace/) |
| 51 | [`k8s-challenge-ramener-le-cluster-au-depot`](labs/k8s-challenge-ramener-le-cluster-au-depot/) | Bring live changes back to the Git repository, declaratively | workloads-scheduling | 35m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/sync-the-cluster-with-git/#put-it-into-practice) |
| 52 | [`cka-node-drain-cordon`](labs/cka-node-drain-cordon/) | Drain a worker for maintenance, without cutting the service | cluster-architecture-installation-configuration | 15m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/prepare-cluster-maintenance/) |
| 53 | [`cka-etiqueter-et-isoler-un-noeud`](labs/cka-etiqueter-et-isoler-un-noeud/) | Label a node, show its role and reserve it for one team | troubleshooting | 20m | 2026-11-16 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/gerer-noeuds-kubernetes/) |
| 54 | [`cka-kubeadm-upgrade`](labs/cka-kubeadm-upgrade/) | Upgrade a cluster one minor version, without interrupting what runs on it | cluster-architecture | 40m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/upgrade-a-kubernetes-cluster/) |
| 55 | [`k8s-challenge-maintenir-un-noeud`](labs/k8s-challenge-maintenir-un-noeud/) | Drain, maintain and bring a node back into service, then upgrade the cluster | cluster-architecture-installation-configuration | 60m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/maintain-a-node/#put-it-into-practice) |
| 56 | [`k8s-faire-la-routine-d-exploitation`](labs/k8s-faire-la-routine-d-exploitation/) | Clear a week of accumulation without erasing the evidence | troubleshooting | 20m | 2026-11-16 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/operer/taches-quotidiennes-admin-kubernetes/) |
| 57 | [`k8s-challenge-garantir-la-disponibilite`](labs/k8s-challenge-garantir-la-disponibilite/) | Keep an application available during a maintenance | workloads-scheduling | 45m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/keep-an-application-available/#put-it-into-practice) |
| 58 | [`k8s-mesurer-un-slo-et-ecrire-un-runbook`](labs/k8s-mesurer-un-slo-et-ecrire-un-runbook/) | Write a runbook that replays, and measure an application's SLO | troubleshooting | 30m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/sre-and-kubernetes-operations/#put-it-into-practice) |
| 59 | [`k8s-epreuve-administrer-un-cluster`](labs/k8s-epreuve-administrer-un-cluster/) | Level 4 test: administer a cluster | capstone, several domains | 180m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/exam-administer-a-cluster/) |
| 60 | [`cka-capstone-portail`](labs/cka-capstone-portail/) | Capstone: bring the portal back, with nobody left to ask | capstone, several domains | 45m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/exercises/) |
| 61 | [`cka-examen-blanc`](labs/cka-examen-blanc/) | CKA mock exam: 17 tasks in 120 minutes | capstone, several domains | 120m | 2026-11-17 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cka/exercises/) |

### CKAD, Certified Kubernetes Application Developer

Five application-facing domains. « Application Environment, Configuration and Security » weighs 25 %, the heaviest of the five.

48 lab(s).

| # | Lab | Title | Blueprint domain | Duration | Validated | Companion lesson |
|---|---|---|---|---|---|---|
| 1 | [`k8s-lire-l-etat-d-un-pod-en-erreur`](labs/k8s-lire-l-etat-d-un-pod-en-erreur/) | Read the state of a failing Pod | application-observability | 20m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubectl-get-describe-logs-top/) |
| 2 | [`k8s-diagnostiquer-un-pod`](labs/k8s-diagnostiquer-un-pod/) | Diagnose two failing Pods | application-observability | 20m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/pods/) |
| 3 | [`k8s-lire-les-replicasets`](labs/k8s-lire-les-replicasets/) | Trace a Pod back to its Deployment | application-deployment | 20m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/replicasets/) |
| 4 | [`ckad-rolling-update-strategy`](labs/ckad-rolling-update-strategy/) | Tune a rolling update: maxSurge and maxUnavailable | application-deployment | 15m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/rolling-updates-and-rollbacks/) |
| 5 | [`k8s-labels-et-selecteurs`](labs/k8s-labels-et-selecteurs/) | Label and select Pods | application-design | 15m | 2027-01-02 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubectl-label-and-annotate/) |
| 6 | [`ckad-expose-service`](labs/ckad-expose-service/) | Expose a Deployment through a ClusterIP Service | services-networking | 10m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/services/) |
| 7 | [`ckad-blue-green-deployment`](labs/ckad-blue-green-deployment/) | Switch traffic from one version to the other: blue-green | application-deployment | 15m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/services/) |
| 8 | [`ckad-service-nodeport-reparer`](labs/ckad-service-nodeport-reparer/) | Repair a NodePort Service | services-networking | 20m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/services/) |
| 9 | [`k8s-atteindre-une-application`](labs/k8s-atteindre-une-application/) | Reach an application: expose and port-forward | services-networking | 15m | 2027-01-02 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubectl-expose-port-forward-proxy/) |
| 10 | [`k8s-configurer-par-configmap`](labs/k8s-configurer-par-configmap/) | Configure an application through ConfigMaps | application-environment | 20m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/configmaps/) |
| 11 | [`ckad-secret-injection-protection`](labs/ckad-secret-injection-protection/) | Rotate a leaked password and take it out of the manifest | application-environment | 20m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/secrets/) |
| 12 | [`ckad-configmap-secret-injection`](labs/ckad-configmap-secret-injection/) | Inject configuration and secrets into a Pod | application-environment | 15m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/secrets/) |
| 13 | [`k8s-isoler-par-namespace`](labs/k8s-isoler-par-namespace/) | Isolate an application in a namespace | application-design | 15m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/namespaces/) |
| 14 | [`k8s-extraire-avec-kubectl`](labs/k8s-extraire-avec-kubectl/) | Extract fields with JSONPath and custom-columns | application-observability | 15m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubectl-cheat-sheet/) |
| 15 | [`k8s-challenge-relier-config-et-service`](labs/k8s-challenge-relier-config-et-service/) | Wire a ConfigMap, a Secret and a Service to a Deployment | application-environment | 30m | 2026-11-11 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/wire-config-and-service/#put-it-into-practice) |
| 16 | [`k8s-epreuve-livrer-et-mettre-a-jour`](labs/k8s-epreuve-livrer-et-mettre-a-jour/) | Level 1 test: ship and update an application | capstone, several domains | 60m | 2026-11-12 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/exam-ship-and-update-an-application/) |
| 17 | [`k8s-explorer-l-api`](labs/k8s-explorer-l-api/) | Explore the API with api-resources and explain | application-deployment | 25m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubectl-api-resources-explain/) |
| 18 | [`k8s-ecrire-un-manifeste`](labs/k8s-ecrire-un-manifeste/) | Write and validate a manifest | application-deployment | 30m | 2026-11-20 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/write-kubernetes-manifests/) |
| 19 | [`k8s-creer-ou-appliquer`](labs/k8s-creer-ou-appliquer/) | Create or apply: apply, server-side apply and prune | application-deployment | 30m | 2026-11-11 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubectl-create-apply/) |
| 20 | [`k8s-verifier-et-attendre`](labs/k8s-verifier-et-attendre/) | Preview with diff, wait with wait | application-deployment | 25m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubectl-wait-diff/) |
| 21 | [`ckad-kustomize-overlays`](labs/ckad-kustomize-overlays/) | One Kustomize base and two overlays, recette and production | application-deployment | 30m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kustomize/) |
| 22 | [`k8s-challenge-appliquer-et-verifier-ses-manifests`](labs/k8s-challenge-appliquer-et-verifier-ses-manifests/) | Apply and check your manifests, from a set of requirements | application-deployment | 45m | 2026-12-30 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/apply-and-check-your-manifests/#put-it-into-practice) |
| 23 | [`k8s-inspecter-et-restaurer-une-release-helm`](labs/k8s-inspecter-et-restaurer-une-release-helm/) | Inspect a failed Helm release and restore it | application-deployment | 20m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/tools/helm/helm-command-reference/) |
| 24 | [`ckad-helm-install-upgrade`](labs/ckad-helm-install-upgrade/) | Install, upgrade and roll back with Helm 4 | application-deployment | 15m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/tools/helm/helm-install-releases/) |
| 25 | [`k8s-surcharger-les-values-d-un-chart-helm`](labs/k8s-surcharger-les-values-d-un-chart-helm/) | Override the values of a Helm chart without falling into the typing trap | application-deployment | 20m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/tools/helm/helm-values/) |
| 26 | [`k8s-gerer-les-images`](labs/k8s-gerer-les-images/) | Pin an image by digest and pull from a private registry | application-deployment | 30m | 2026-12-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubernetes-images/) |
| 27 | [`k8s-gitops-corriger-un-ecart`](labs/k8s-gitops-corriger-un-ecart/) | Fix a gap between Git and production with Argo CD | application-deployment | 45m | 2027-01-02 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/delivery/gitops/) |
| 28 | [`k8s-challenge-livrer-avec-helm-et-gitops`](labs/k8s-challenge-livrer-avec-helm-et-gitops/) | Ship an application with Helm and GitOps, from a built image | application-deployment | 60m | 2026-11-22 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/delivery/gitops/) |
| 29 | [`ckad-init-container`](labs/ckad-init-container/) | Repair the gatekeeper of an application with an init container | application-design | 20m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/init-containers-and-sidecars/) |
| 30 | [`ckad-multi-container-sidecar`](labs/ckad-multi-container-sidecar/) | A native sidecar that tails the application logs | application-design | 20m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/init-containers-and-sidecars/) |
| 31 | [`ckad-job-cronjob`](labs/ckad-job-cronjob/) | A Job with parallel completions, and a CronJob | application-design | 20m | 2026-12-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/jobs-and-cronjobs/) |
| 32 | [`k8s-challenge-executer-et-planifier-des-taches`](labs/k8s-challenge-executer-et-planifier-des-taches/) | Run one-off and scheduled tasks with Jobs and CronJobs | application-design | 40m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/run-and-schedule-tasks/#put-it-into-practice) |
| 33 | [`ckad-volumes-partage-entre-conteneurs`](labs/ckad-volumes-partage-entre-conteneurs/) | Let one container read what another writes, and nothing else | application-design | 20m | 2026-12-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/application-volumes/) |
| 34 | [`k8s-challenge-composer-un-pod-multi-conteneurs`](labs/k8s-challenge-composer-un-pod-multi-conteneurs/) | Compose a multi-container Pod: init container, native sidecar, shared volumes | application-design | 40m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/compose-a-multi-container-pod/#put-it-into-practice) |
| 35 | [`ckad-probes-all-types`](labs/ckad-probes-all-types/) | Three probes on one Pod: startup, liveness, readiness | application-observability | 20m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/probes/) |
| 36 | [`ckad-pod-resources-labels`](labs/ckad-pod-resources-labels/) | A two-container Pod with its resource budgets | application-design | 15m | 2026-12-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/requests-limits/) |
| 37 | [`ckad-in-place-pod-vertical-scaling`](labs/ckad-in-place-pod-vertical-scaling/) | Resize a Pod in place, without restarting it | application-environment | 15m | 2026-12-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/requests-limits/) |
| 38 | [`ckad-troubleshoot-missing-configmap`](labs/ckad-troubleshoot-missing-configmap/) | A Pod blocked by a ConfigMap that does not exist | application-observability | 15m | 2026-12-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/debug-applications/) |
| 39 | [`k8s-challenge-manifest-robuste`](labs/k8s-challenge-manifest-robuste/) | Ship a robust manifest from a set of requirements | application-deployment | 60m | 2026-11-15 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/robust-manifest/#put-it-into-practice) |
| 40 | [`k8s-rendre-une-application-conforme-12-facteurs`](labs/k8s-rendre-une-application-conforme-12-facteurs/) | Make an application 12-factor compliant on Kubernetes | application-design | 30m | 2026-11-16 | [lesson](https://www.stephane-robert.info/docs/conteneurs/cloud-native/application-12-factor-kubernetes/) |
| 41 | [`ckad-networkpolicy-ingress-egress`](labs/ckad-networkpolicy-ingress-egress/) | Partition three tiers with ingress and egress NetworkPolicy | services-networking | 20m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/network-policies/) |
| 42 | [`ckad-crd-ressource-personnalisee`](labs/ckad-crd-ressource-personnalisee/) | Use a custom resource, read its schema refusals, unblock it | workloads | 25m | 2026-11-12 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/operators-crds-developpeurs/) |
| 43 | [`k8s-epreuve-deployer-une-application`](labs/k8s-epreuve-deployer-une-application/) | Level 2 test: deploy an application that keeps its data | capstone, several domains | 90m | 2026-11-12 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/exam-deploy-an-application/) |
| 44 | [`ckad-security-context-hardened`](labs/ckad-security-context-hardened/) | Harden a Pod with a securityContext | application-environment | 15m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/security-context/) |
| 45 | [`ckad-rbac-role-rolebinding`](labs/ckad-rbac-role-rolebinding/) | Grant read-only access to Pods with RBAC | application-environment | 15m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/rbac/) |
| 46 | [`ckad-troubleshoot-crashloop`](labs/ckad-troubleshoot-crashloop/) | Three Pods in CrashLoopBackOff, three causes | application-observability | 15m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/crashloopbackoff/) |
| 47 | [`ckad-capstone-boutique`](labs/ckad-capstone-boutique/) | Capstone: ship the shop, from the specification alone | capstone, several domains | 45m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/exercises/) |
| 48 | [`ckad-examen-blanc`](labs/ckad-examen-blanc/) | CKAD mock exam: 17 tasks in 120 minutes | capstone, several domains | 120m | 2026-11-17 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckad/exercises/) |

### CKS, Certified Kubernetes Security Specialist

Six domains. Three of them weigh 20 % each, so 60 % between them. Several of their skills cannot be checked on a containerised cluster, which is the reason this catalogue uses virtual machines.

39 lab(s).

| # | Lab | Title | Blueprint domain | Duration | Validated | Companion lesson |
|---|---|---|---|---|---|---|
| 1 | [`cks-ingress-tls`](labs/cks-ingress-tls/) | Serve a site over HTTPS with its own certificate, not the controller's | cluster-setup | 25m | 2026-11-17 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/ingress/) |
| 2 | [`cks-networkpolicy-default-deny`](labs/cks-networkpolicy-default-deny/) | Deny everything, then reopen the strict minimum, DNS included | cluster-setup | 20m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/network-policies/) |
| 3 | [`cks-security-context-immutable`](labs/cks-security-context-immutable/) | Make a container immutable without bringing it down | minimize-vulnerabilities | 20m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/security-context/) |
| 4 | [`cks-rbac-least-privilege`](labs/cks-rbac-least-privilege/) | Take cluster-admin away from a service account, without stopping its work | cluster-hardening | 20m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/rbac/) |
| 5 | [`k8s-emettre-un-certificat-avec-cert-manager`](labs/k8s-emettre-un-certificat-avec-cert-manager/) | Issue certificates with cert-manager and an internal CA | cluster-hardening | 35m | 2026-11-13 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/cert-manager/#mettre-en-pratique) |
| 6 | [`k8s-detecter-une-persistance`](labs/k8s-detecter-une-persistance/) | Find and remove what an attacker left behind | cluster-hardening | 30m | 2026-11-14 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/persistance-attaquant-cluster/) |
| 7 | [`k8s-contenir-un-deni-de-service`](labs/k8s-contenir-un-deni-de-service/) | Contain a denial of service inside its namespace | cluster-hardening | 30m | 2026-11-14 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/deni-de-service-cluster/) |
| 8 | [`k8s-challenge-contenir-une-attaque`](labs/k8s-challenge-contenir-une-attaque/) | Detect and contain a persistence and a denial of service | cluster-hardening | 45m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/contain-an-attack/#put-it-into-practice) |
| 9 | [`cks-api-server-hardening`](labs/cks-api-server-hardening/) | Close the API server profiler, without closing the API | cluster-hardening | 25m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/cis-benchmark/) |
| 10 | [`cks-cis-benchmark-remediate`](labs/cks-cis-benchmark-remediate/) | Bring down a CIS audit count, and check it with a second audit | cluster-setup | 30m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/cis-benchmark/) |
| 11 | [`cks-reduire-la-surface-du-noeud`](labs/cks-reduire-la-surface-du-noeud/) | Remove from a worker node what listens without serving Kubernetes | system-hardening | 20m | 2026-11-17 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/durcir-les-noeuds/) |
| 12 | [`cks-restreindre-l-acces-au-noeud`](labs/cks-restreindre-l-acces-au-noeud/) | Restrict who can log into a worker node, and with what rights | system-hardening | 25m | 2026-11-17 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/durcir-les-noeuds/) |
| 13 | [`cks-fermer-l-acces-reseau-au-noeud`](labs/cks-fermer-l-acces-reseau-au-noeud/) | Close a worker node to the network, except the flows Kubernetes needs | system-hardening | 35m | 2026-11-17 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/durcir-les-noeuds/) |
| 14 | [`cks-restreindre-l-acces-anonyme`](labs/cks-restreindre-l-acces-anonyme/) | Close the API server and the kubelet to anonymous clients without breaking kubeadm join | cluster-hardening | 35m | 2026-11-17 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/restreindre-acces-api-server/) |
| 15 | [`k8s-challenge-durcir-les-noeuds-et-l-acces-api`](labs/k8s-challenge-durcir-les-noeuds-et-l-acces-api/) | Harden a worker node and the access to the API server, without breaking the cluster | system-hardening | 60m | 2026-11-22 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/durcir-les-noeuds/) |
| 16 | [`cks-apparmor-confiner-un-pod`](labs/cks-apparmor-confiner-un-pod/) | Confine a Pod with an AppArmor profile | system-hardening | 25m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/apparmor/) |
| 17 | [`cks-seccomp-profile`](labs/cks-seccomp-profile/) | Deny a system call to a container, and check it from the inside | system-hardening | 25m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/seccomp/) |
| 18 | [`cks-pod-security-admission`](labs/cks-pod-security-admission/) | Reject a privileged Pod at admission, with Pod Security Admission | minimize-vulnerabilities | 15m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/pod-security-standards/) |
| 19 | [`cks-secure-existing-pod`](labs/cks-secure-existing-pod/) | Take over a privileged Pod in production, without stopping its work | minimize-vulnerabilities | 20m | 2026-11-26 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/pod-security-standards/) |
| 20 | [`cks-validating-admission-policy`](labs/cks-validating-admission-policy/) | Have the cluster itself reject an unpinned image, with no webhook | supply-chain-security | 30m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/validating-admission-policy/) |
| 21 | [`k8s-valider-et-modifier-a-l-admission`](labs/k8s-valider-et-modifier-a-l-admission/) | Unblock a namespace, then validate and modify at admission without a webhook | cluster-hardening | 30m | 2026-11-23 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/admission-controllers/#put-it-into-practice) |
| 22 | [`k8s-imposer-des-regles-avec-gatekeeper`](labs/k8s-imposer-des-regles-avec-gatekeeper/) | Install Gatekeeper, enforce a rule and read its audit | minimize-vulnerabilities | 35m | 2026-11-23 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/gatekeeper/#put-it-into-practice) |
| 23 | [`k8s-challenge-faire-refuser-par-admission`](labs/k8s-challenge-faire-refuser-par-admission/) | Enforce an admission rule and check the refusal, on your own and without hints | minimize-vulnerabilities | 45m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/refuse-at-admission/#put-it-into-practice) |
| 24 | [`cks-istio-mtls-lockdown`](labs/cks-istio-mtls-lockdown/) | Require mTLS in a mesh, and check it with a client left outside | monitoring-logging | 30m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/mtls-pod-to-pod/) |
| 25 | [`cks-image-pinned-digest`](labs/cks-image-pinned-digest/) | Pin an image by digest, and check the tag is not enough | supply-chain-security | 15m | 2027-01-02 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/kubernetes-supply-chain-security/) |
| 26 | [`cks-dockerfile-static-analysis`](labs/cks-dockerfile-static-analysis/) | Fix a Dockerfile static analysis refuses, without changing the application | supply-chain-security | 20m | 2027-01-02 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/kubernetes-supply-chain-security/) |
| 27 | [`cks-cosign-verify-image`](labs/cks-cosign-verify-image/) | Sign an image, and check the signature by having another one refused | supply-chain-security | 30m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/sign-and-verify-an-image/) |
| 28 | [`cks-image-scanning-trivy`](labs/cks-image-scanning-trivy/) | Replace an image riddled with flaws, and check it with a second scan | supply-chain-security | 25m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/scan-kubernetes-images/) |
| 29 | [`k8s-chiffrer-les-secrets-au-repos`](labs/k8s-chiffrer-les-secrets-au-repos/) | Encrypt Secrets at rest in etcd and limit who reads them | minimize-vulnerabilities | 35m | 2026-11-23 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/secrets/protect-kubernetes-secrets/#put-it-into-practice) |
| 30 | [`k8s-challenge-livrer-une-image-verifiee`](labs/k8s-challenge-livrer-une-image-verifiee/) | Let only verified images in, on your own and without hints | supply-chain-security | 60m | 2026-12-05 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/deliver-a-verified-image/#put-it-into-practice) |
| 31 | [`cks-audit-log-policy`](labs/cks-audit-log-policy/) | Record who reads Secrets, and only the metadata of everything else | monitoring-logging | 25m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/audit-logs/) |
| 32 | [`k8s-challenge-durcir-le-plan-de-controle`](labs/k8s-challenge-durcir-le-plan-de-controle/) | Fix a cluster's CIS findings, on your own and without hints | cluster-hardening | 50m | 2026-11-14 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/harden-the-control-plane/#put-it-into-practice) |
| 33 | [`cks-falco-detecter-un-shell`](labs/cks-falco-detecter-un-shell/) | Make Falco raise an alert on a shell opened in a protected namespace | monitoring-logging | 25m | 2026-11-16 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/falco/) |
| 34 | [`cks-runtime-sandbox-gvisor`](labs/cks-runtime-sandbox-gvisor/) | Isolate a Pod from the host kernel, and check it by reading its kernel version | minimize-vulnerabilities | 25m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/runtime-sandboxes/) |
| 35 | [`k8s-challenge-confiner-et-detecter`](labs/k8s-challenge-confiner-et-detecter/) | Confine a Pod and detect abnormal activity, on your own and without hints | monitoring-logging | 75m | 2026-11-15 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/confine-and-detect/#put-it-into-practice) |
| 36 | [`k8s-observer-et-bloquer-avec-tetragon`](labs/k8s-observer-et-bloquer-avec-tetragon/) | Observe a sensitive file being read with Tetragon, then block it | runtime-security | 35m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/devsecops/runtime/falco-vs-tetragon/#put-it-into-practice) |
| 37 | [`k8s-epreuve-securiser-un-cluster`](labs/k8s-epreuve-securiser-un-cluster/) | Level 5 test: secure a cluster | capstone, several domains | 150m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/exam-secure-a-cluster/) |
| 38 | [`cks-capstone-enclave`](labs/cks-capstone-enclave/) | Capstone: open an enclave for a team you do not trust | capstone, several domains | 45m | 2026-11-13 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/exercises/) |
| 39 | [`cks-examen-blanc`](labs/cks-examen-blanc/) | CKS mock exam: 16 tasks in 120 minutes | capstone, several domains | 120m | 2026-11-17 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/cks/exercises/) |

### Advanced networking (CKNE)

Five domains in the CKNE curriculum. Service Networking and DNS and Network Security and Policy weigh 25 % each. The labs run on a dedicated Cilium cluster without kube-proxy, or run Istio in ambient mode on the kubeadm cluster, with a second worker.

15 lab(s).

| # | Lab | Title | Blueprint domain | Duration | Validated | Companion lesson |
|---|---|---|---|---|---|---|
| 1 | [`k8s-installer-cilium-sans-kube-proxy`](labs/k8s-installer-cilium-sans-kube-proxy/) | Install Cilium without kube-proxy | core-infrastructure-and-cni | 45m | 2026-11-18 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/cilium/) |
| 2 | [`k8s-capturer-le-trafic-d-un-pod`](labs/k8s-capturer-le-trafic-d-un-pod/) | Capture the traffic of a Pod and name the cause of each failure | core-infrastructure-and-cni | 40m | 2026-11-16 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/capture-pod-traffic/) |
| 3 | [`k8s-attacher-une-seconde-interface`](labs/k8s-attacher-une-seconde-interface/) | Attach a second network interface to a Pod with Multus | core-infrastructure-and-cni | 35m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/multus-pod-interfaces/) |
| 4 | [`k8s-auditer-les-flux-avec-hubble`](labs/k8s-auditer-les-flux-avec-hubble/) | Audit network flows with Hubble | observability | 40m | 2026-11-18 | [lesson](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/hubble/) |
| 5 | [`k8s-challenge-retrouver-les-flux-refuses`](labs/k8s-challenge-retrouver-les-flux-refuses/) | Find, count and log refused flows with Hubble | observability | 45m | 2026-11-21 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/find-refused-flows/#put-it-into-practice) |
| 6 | [`k8s-annoncer-un-service-en-bgp`](labs/k8s-annoncer-un-service-en-bgp/) | Announce Pods and Services to a router with BGP | service-networking-and-dns | 40m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/announce-services-bgp/) |
| 7 | [`k8s-faire-sortir-le-trafic-par-une-passerelle`](labs/k8s-faire-sortir-le-trafic-par-une-passerelle/) | Send a Pod's traffic out through an egress gateway | advanced-traffic-management | 30m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/egress-gateway/) |
| 8 | [`k8s-challenge-reseau-avance`](labs/k8s-challenge-reseau-avance/) | Repair, open, route out and audit the flows of a Cilium cluster, on your own and without hints | advanced-traffic-management | 60m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/challenges/repair-and-audit-cilium/#put-it-into-practice) |
| 9 | [`k8s-relier-deux-clusters`](labs/k8s-relier-deux-clusters/) | Connect two clusters with Cilium ClusterMesh | core-infrastructure-and-cni | 30m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/clustermesh/) |
| 10 | [`k8s-servir-une-gateway-en-https`](labs/k8s-servir-une-gateway-en-https/) | Serve an Istio Gateway over HTTPS with a cert-manager certificate | network-security-policy | 35m | 2026-11-15 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/gateway-api-https-cert-manager/) |
| 11 | [`k8s-tracer-une-requete-lente`](labs/k8s-tracer-une-requete-lente/) | Trace a slow request through the Istio mesh | observability | 40m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/trace-slow-request-istio/) |
| 12 | [`k8s-router-des-requetes-d-inference`](labs/k8s-router-des-requetes-d-inference/) | Route inference requests by replica load with the Gateway API Inference Extension | advanced-traffic-management | 35m | 2026-11-15 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/route-llm-inference-traffic/) |
| 13 | [`k8s-filtrer-en-l7-avec-cilium`](labs/k8s-filtrer-en-l7-avec-cilium/) | Serve a Gateway and filter at L7 with Cilium | network-security-policy | 35m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/cilium-gateway-l7/) |
| 14 | [`k8s-epreuve-reseau-avance`](labs/k8s-epreuve-reseau-avance/) | Level 6 test: expose and protect a service on Cilium | capstone, several domains | 120m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/exam-advanced-networking/) |
| 15 | [`ckne-capstone-relier-deux-sites`](labs/ckne-capstone-relier-deux-sites/) | Capstone: link two sites, announce a Service to the network and serve it over HTTPS | capstone, several domains | 75m | 2026-11-18 | [lesson](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/certifications/ckne/exercises/) |

Total: **172 lab(s)**. The validation column carries the date of the last run of `scripts/valider-labs.py`, which plays the lab in both directions and checks that it leaves no trace. A shippable lab is not a validated lab.

**Runtime validated: Kubernetes v1.37.0, v1.37.2, v1.37.3, v1.37.4.** **Reference curriculum: CKA v1.37, CKAD v1.37, CKS v1.37, KCNA PDF 2026-03-22 (c2df915), CKNE PDF 2026-10-01 (f423fa4)** ([cncf/curriculum](https://github.com/cncf/curriculum)). The two move at different speeds: the labs run on a newer Kubernetes than the published exam curriculum, which is why they are stated separately rather than as one version.

<!-- LABS:END -->

## Contributing

The rules for writing a lab, the testing doctrine and the repository's traps
live in [`CONTRIBUTING.md`](CONTRIBUTING.md).

A lab is only validated once played **in both directions**, leaving no trace:

```bash
python3 scripts/valider-labs.py --lab <id>
```

The validator photographs the cluster, plays the lab, checks that the tests
return 0 before the work and 100 after the trainer's solution, cleans up,
replays, then compares the cluster to its photograph. A forgotten namespace
turns the lab RED: it is not that lab that would pay the price, it is the next
one. Every lab's result, with its date and Kubernetes version, is in
[`validation-labs.json`](validation-labs.json).

## What facing the cluster corrected in the lessons

Every lab is paired with a blog lesson, and writing the lab forces you to play
what the lesson claims. Four errors were found and fixed, two of which made a
procedure inoperative:

- the etcd restore procedure stopped the kubelet, which does not stop the etcd
  container: nothing was being restored;
- an etcd restore does not change the member identity on a kubeadm cluster,
  contrary to what was written, because it is recomputed from the peer URLs and
  the cluster token.

The training teaches, this catalogue proves: what it contradicts goes back to
the blog.

## License

Copyright (c) 2026 Stéphane Robert, https://www.stephane-robert.info

This catalogue is published under the
[Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE) license.
You may share and adapt it, including commercially, on one condition: credit
Stéphane Robert, link to the blog, and indicate whether you changed the
content, without suggesting that the author endorses your use.

The `LICENSE` file contains only the official text of the license, with no
added header: that is what allows GitHub to recognise it.
