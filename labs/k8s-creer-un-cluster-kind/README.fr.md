# Créer un cluster kind multi-nœuds

kind crée un cluster Kubernetes sur votre machine. Chaque machine du cluster,
qu'on appelle un **nœud**, y est un conteneur Docker. La leçon montre comment
créer, arrêter et supprimer un cluster. Ce cours vous fait rencontrer les
erreurs de kind et de kubectl qu'elle ne montre pas, et la panne d'un nœud.

Vous travaillez sur des clusters d'essai, `kind`, `essai`, `duo` et `faux`. Le
challenge vous demandera un autre cluster, `atelier` : vous le ferez seul, à la
fin.

Dans plusieurs exercices, on vous demande de **prédire** un résultat avant de
lancer la commande. Écrivez votre réponse, même en deux mots, puis comparez.
C'est l'écart entre les deux qui vous apprend quelque chose.

Page associée : [Créer votre premier cluster Kubernetes](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/fondamentaux/premier-cluster/).

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run k8s-creer-un-cluster-kind
```

Vous êtes maintenant connecté à la machine `k8s-kind.lab`. Docker, kind et
kubectl y sont installés. Le lab a installé kind pour vous : la leçon montre
comment le faire en vérifiant son empreinte. Pour vous laisser assez de
mémoire, le lab a supprimé les clusters des autres labs : aucun cluster ne
tourne. Le répertoire `~/atelier/` du challenge est vide.

## 📚 Exercice 1 : créer un cluster sans nom ni image

La leçon donne toujours `--name` et `--image`. Vous allez les oublier tous les
deux.

**Prédisez** d'abord : sans `--name`, quel nom kind va-t-il donner au cluster ?
Et quel nom aura le contexte de kubectl ? La leçon vous donne la règle : le
contexte, c'est `kind-` suivi du nom du cluster.

Lancez la commande :

```bash
kind create cluster
```

```text title="Extrait de la sortie"
Creating cluster "kind" ...
Set kubectl context to "kind-kind"
```

Sans `--name`, le cluster s'appelle `kind`, et le contexte `kind-kind`. Entre
ces deux lignes, kind affiche ses étapes. L'une d'elles,
`Ensuring node image (kindest/node:v1.37.0)`, nomme l'image du nœud. Sans `--image`, kind prend
l'image fixée à la construction du binaire kind.

Listez les nœuds de ce cluster. Chacun est un conteneur Docker du même nom :

```bash
kind get nodes
```

```text
kind-control-plane
```

L'image exacte du nœud, avec son digest, se lit dans la configuration de ce
conteneur :

```bash
docker inspect kind-control-plane --format '{{.Config.Image}}'
```

```text
kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5
```

Gardez cette ligne sous les yeux : c'est l'image de la formation, celle du
challenge. Elle tombe juste ici, mais par hasard : un autre binaire kind aurait
fixé une autre image, donc une autre version de Kubernetes. Supprimez ce
cluster :

```bash
kind delete cluster
```

```text
Deleting cluster "kind" ...
Deleted nodes: ["kind-control-plane"]
```

Sans `--name`, `kind delete cluster` vise lui aussi le cluster `kind`, et le
supprime sans demander de confirmation.

## 📚 Exercice 2 : créer un cluster dont le nom est déjà pris

Écrivez vous-même la commande qui crée le cluster **`essai`** avec l'image
relevée à l'exercice 1. Il vous faut deux options : `--name` pour le nom,
`--image` pour l'image. Copiez l'image depuis votre terminal, digest compris.

Une fois le cluster créé, **prédisez** : si vous relancez exactement la même
commande, kind va-t-il remplacer `essai` par un cluster neuf, ou refuser ?

Relancez-la (flèche du haut, puis Entrée) :

```text title="Fin de la sortie"
ERROR: failed to create cluster: node(s) already exist for a cluster with the name "essai"
```

kind ne remplace jamais un cluster existant. Pour repartir de zéro, il faut
d'abord `kind delete cluster --name essai`. Gardez `essai` : il sert à
l'exercice suivant.

## 📚 Exercice 3 : vérifier ce qui survit à un arrêt

La leçon affirme qu'un cluster arrêté par `docker stop` garde ses objets.
Vérifiez-le. Créez d'abord un objet témoin : un **ConfigMap**, un petit objet
qui stocke des réglages.

```bash
kubectl create configmap temoin --from-literal=couleur=vert
kubectl get configmap temoin -o yaml
```

```text
configmap/temoin created
apiVersion: v1
data:
  couleur: vert
kind: ConfigMap
metadata:
  creationTimestamp: "2026-12-20T15:59:33Z"
  name: temoin
  namespace: default
  resourceVersion: "303"
  uid: b9d3778a-e115-465b-908b-1979152f1ca1
```

Notez son **uid** : c'est l'identifiant unique que Kubernetes donne à un objet
à sa création. Un objet recréé aurait un autre uid.

Le cluster `essai` n'a qu'un nœud, son control plane. Son conteneur porte le
nom que `kind get nodes --name essai` affiche. Arrêtez-le, puis relancez-le :

```bash
docker stop essai-control-plane
docker start essai-control-plane
```

```text
essai-control-plane
essai-control-plane
```

**Prédisez** : quand le cluster répondra de nouveau, le témoin aura-t-il le
même uid ? Attendez que le nœud soit prêt :

```bash
kubectl wait --for=condition=Ready nodes --all --timeout=120s
```

```text
Error from server (Forbidden): nodes is forbidden: User "kubernetes-admin" cannot list resource "nodes" in API group "" at the cluster scope
```

Le refus `Forbidden` est passager. Le serveur d'API vient de redémarrer : il
répond déjà, mais il n'a pas encore chargé les règles qui disent qui a le droit
de faire quoi. Selon le moment, vous pouvez aussi voir `connection refused`, ou
directement `condition met`. Attendez quelques secondes et relancez
`kubectl wait` jusqu'à lire `condition met`. Relisez alors le témoin avec la
même commande `kubectl get configmap temoin -o yaml`, et comparez l'uid et la
valeur de `couleur` avec votre première lecture.

Même uid, même valeur : c'est le même objet, il n'a pas été recréé. Les
données du cluster vivent dans le conteneur du nœud, et `docker stop` ne
supprime pas le conteneur.

## 📚 Exercice 4 : écrire un fichier de configuration et lire son erreur

Un cluster de plusieurs nœuds se décrit dans un fichier. Vous allez écrire
`~/essai/kind-duo.yaml` pour un control plane et un **worker**, le nœud qui
fait tourner les applications. Créez le répertoire :

```bash
mkdir -p ~/essai
```

Ouvrez le fichier avec un éditeur, par exemple `nano ~/essai/kind-duo.yaml`, et
recopiez ce squelette en remplaçant chaque `___` :

```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
    image: ___
  - role: ___
    image: ___
```

- Les deux `image:` reçoivent l'image relevée à l'exercice 1, digest compris.
- Le second `role:` est celui d'un worker. Écrivez-le **volontairement faux**,
  avec une majuscule : `Worker`.

**Prédisez** : avec cette faute, kind va-t-il créer le control plane puis
échouer sur le worker, ou refuser avant de créer quoi que ce soit ?

```bash
kind create cluster --name duo --config ~/essai/kind-duo.yaml
kind get clusters
```

```text
ERROR: failed to create cluster: invalid configuration for node 1: "Worker" is not a valid node role
essai
```

kind lit le fichier avant de créer quoi que ce soit : aucun cluster `duo`
n'existe. Il nomme le nœud fautif par sa position dans la liste, en comptant à
partir de 0 : le nœud 1 est le second.

Rouvrez le fichier dans l'éditeur et corrigez la faute. Vérifiez les deux rôles :

```bash
grep role ~/essai/kind-duo.yaml
```

```text
  - role: control-plane
  - role: worker
```

## 📚 Exercice 5 : mettre l'image dans le fichier

Votre fichier donne l'image de chaque nœud avec `image:`. Vous n'avez donc plus
besoin de `--image`. Relancez la création de `duo` (flèche du haut, jusqu'à la
commande `kind create cluster --name duo ...`) :

```text title="Extrait de la sortie"
Creating cluster "duo" ...
Set kubectl context to "kind-duo"
```

Parmi les étapes, `Joining worker nodes` rattache le worker au control plane. Listez les
nœuds du cluster `duo` avec la commande de l'exercice 1, en ajoutant le nom du
cluster :

```bash
kind get nodes --name duo
```

```text
duo-control-plane
duo-worker
```

Et si l'image est donnée deux fois, dans le fichier **et** avec `--image` ?
Vous allez le vérifier avec un fichier qui cite une image qui n'existe pas.
Partez d'une copie :

```bash
cp ~/essai/kind-duo.yaml ~/essai/kind-faux.yaml
```

Dans l'éditeur, modifiez `kind-faux.yaml` :

- supprimez les deux lignes du worker, pour ne garder que le control plane ;
- remplacez son image par `kindest/node:v0.0.0-image-qui-n-existe-pas`.

**Prédisez** : si vous créez le cluster `faux` avec ce fichier **et** l'option
`--image` de l'exercice 2, sur quelle image démarre son nœud ? Ou bien la
création échoue-t-elle ?

Écrivez la commande : `--name faux`, `--config` vers ce fichier, et `--image`
avec l'image de la formation. Puis lisez l'image du nœud :

```bash
docker inspect faux-control-plane --format '{{.Config.Image}}'
```

```text
kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5
```

Le cluster `faux` a démarré sur l'image de `--image` : celle du fichier n'a
jamais été téléchargée. `--image` l'emporte, pour tous les nœuds. Les deux
façons sont donc valables : l'image dans la commande, ou nœud par nœud dans le
fichier. Supprimez `faux`, puis revenez sur `duo` :

```bash
kind delete cluster --name faux
kubectl config use-context kind-duo
```

```text
Deleting cluster "faux" ...
Deleted nodes: ["faux-control-plane"]
Switched to context "kind-duo".
```

## 📚 Exercice 6 : voir un worker tomber

Simulez une panne de machine : **arrêtez le conteneur du worker de `duo`**. Son
nom, vous l'avez lu à l'exercice 5 ; la commande, à l'exercice 3.

**Prédisez** : juste après l'arrêt, quel `STATUS` affiche `kubectl get nodes`
pour ce worker ? Et une minute plus tard ? Regardez tout de suite, puis attendez
une minute et regardez de nouveau :

```bash
kubectl get nodes
```

```text title="Au bout d'une minute"
NAME                STATUS     ROLES           AGE   VERSION
duo-control-plane   Ready      control-plane   92s   v1.37.0
duo-worker          NotReady   <none>          82s   v1.37.0
```

Juste après l'arrêt, le worker est encore `Ready` : le control plane ne sait
pas encore qu'il est tombé. Il passe `NotReady` au bout d'une minute environ.
Lisez pourquoi, dans la section `Conditions` de la description du nœud :

```bash
kubectl describe node duo-worker
```

```text title="Extrait de la sortie, section Conditions"
Conditions:
  Type             Status    LastHeartbeatTime                 LastTransitionTime                Reason              Message
  ----             ------    -----------------                 ------------------                ------              -------
  MemoryPressure   Unknown   Sun, 20 Dec 2026 16:01:02 +0000   Sun, 20 Dec 2026 16:02:00 +0000   NodeStatusUnknown   Kubelet stopped posting node status.
  DiskPressure     Unknown   Sun, 20 Dec 2026 16:01:02 +0000   Sun, 20 Dec 2026 16:02:00 +0000   NodeStatusUnknown   Kubelet stopped posting node status.
  PIDPressure      Unknown   Sun, 20 Dec 2026 16:01:02 +0000   Sun, 20 Dec 2026 16:02:00 +0000   NodeStatusUnknown   Kubelet stopped posting node status.
  Ready            Unknown   Sun, 20 Dec 2026 16:01:02 +0000   Sun, 20 Dec 2026 16:02:00 +0000   NodeStatusUnknown   Kubelet stopped posting node status.
```

Le **kubelet** est le programme qui tourne sur chaque nœud et donne de ses
nouvelles au control plane. Comparez les deux colonnes d'heure : son dernier
message (`LastHeartbeatTime`) et le passage à `Unknown`
(`LastTransitionTime`) sont séparés d'environ une minute. Sans nouvelles pendant ce
délai, le control plane a passé toutes les conditions à `Unknown`. Il ne sait
pas ce qu'est devenu le nœud : il sait seulement qu'il ne répond plus.

Relancez le worker, puis attendez qu'il soit prêt :

```bash
docker start duo-worker
kubectl wait --for=condition=Ready node/duo-worker --timeout=120s
```

```text
duo-worker
node/duo-worker condition met
```

## 📚 Exercice 7 : supprimer le cluster sur lequel on travaille

Le contexte actif est `kind-duo`. Vérifiez-le, puis supprimez ce cluster :

```bash
kubectl config current-context
kind delete cluster --name duo
```

```text
kind-duo
Deleting cluster "duo" ...
Deleted nodes: ["duo-control-plane" "duo-worker"]
```

Le cluster `essai` tourne toujours. **Prédisez** : que va répondre
`kubectl get nodes` maintenant ? Les nœuds d'`essai`, une erreur, ou autre
chose ?

```bash
kubectl config current-context
kubectl get nodes
```

```text title="Extrait de la sortie"
error: current-context is not set
The connection to the server localhost:8080 was refused - did you specify the right host or port?
```

kind a retiré le contexte `kind-duo` avec le cluster. kubectl n'a plus de
contexte actif, et il se rabat sur une adresse par défaut, `localhost:8080`,
où rien n'écoute. Plusieurs lignes `memcache.go` précèdent ce message : elles
disent la même chose. Un message qui cite `localhost:8080` signale donc un
kubectl sans contexte actif, même si vos clusters tournent.

Listez les contextes qui restent :

```bash
kubectl config get-contexts
```

```text
CURRENT   NAME         CLUSTER      AUTHINFO     NAMESPACE
          kind-essai   kind-essai   kind-essai
```

Aucune étoile dans la colonne `CURRENT` : aucun contexte n'est actif. Activez
celui d'`essai` en complétant la commande, puis relisez le témoin :

```text
kubectl config use-context ___
kubectl get configmap temoin
```

```text
Switched to context "kind-essai".
NAME     DATA   AGE
temoin   1      2m40s
```

kubectl retrouve `essai` et son témoin.

## 🧹 Nettoyage

Supprimez d'abord ce que vous avez créé pendant les exercices : le cluster
`essai` et le répertoire `~/essai`.

```bash
kind delete cluster --name essai
rm -r ~/essai
kind get clusters
```

```text
Deleting cluster "essai" ...
Deleted nodes: ["essai-control-plane"]
No kind clusters found.
```

Quittez ensuite la machine et remettez le lab à zéro. `dsoxlab reset` rejoue
le nettoyage puis la préparation du lab : vous retrouvez exactement l'état de
départ du challenge. Il vous demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset k8s-creer-un-cluster-kind
dsoxlab check k8s-creer-un-cluster-kind
```

```text
╭─ Résultat : k8s-creer-un-cluster-kind ─╮
│  0 / 100 pts                           │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests       │
╰────────────────────────────────────────╯
```

0 sur 4 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : créer le cluster `atelier`, décrit dans son propre
fichier, avec un control plane et deux workers.

```bash
dsoxlab run k8s-creer-un-cluster-kind
dsoxlab challenge k8s-creer-un-cluster-kind
```
