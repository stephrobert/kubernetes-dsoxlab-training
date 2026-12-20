# Un agent sur chaque nœud, control plane compris

La leçon montre un DaemonSet qui place un Pod sur chaque nœud. Les agents
lancés ainsi (supervision, journaux, réseau) touchent souvent au nœud
lui-même. Ce cours ajoute des cas que la leçon ne montre pas : un port ouvert
sur chaque nœud avec `hostPort`, deux DaemonSets qui se disputent ce port, un
agent qui partage le réseau du nœud sans perdre le DNS du cluster, et la
vidange d'un nœud qui porte des Pods de DaemonSet.

Vous travaillez dans un namespace d'essai, `essai-ds`, avec deux DaemonSets
d'essai, `sentinelle` et `doublon`, et un Pod `sonde-hote`. Le challenge porte
sur d'autres objets : vous le ferez seul, à la fin.

Page associée : [DaemonSets](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/daemonsets/).

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run cka-daemonset-all-nodes
```

Vous êtes maintenant connecté à `k8s-cp.lab`, le nœud qui pilote le cluster
kubeadm (le control plane). Votre kubectl le vise déjà. Le cluster a deux
nœuds : `k8s-cp.lab` et le worker `k8s-w1.lab`.

Dans ce cours, vous écrivez les manifestes dans des fichiers, avec l'éditeur de
votre choix (`nano` ou `vim`), puis vous les appliquez avec `kubectl apply -f`.

## 🔌 Exercice 1 : un port ouvert sur chaque nœud

Avec `hostPort`, le port d'un conteneur s'ouvre aussi sur l'adresse du nœud
qui porte le Pod. Créez le namespace d'essai :

```bash
kubectl create namespace essai-ds
```

Écrivez ce DaemonSet dans `sentinelle.yaml`. Son agent répond son nom de Pod
sur le port 9376, publié sur le port 19376 du nœud :

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: sentinelle
spec:
  selector:
    matchLabels:
      app: sentinelle
  template:
    metadata:
      labels:
        app: sentinelle
    spec:
      containers:
        - name: agent
          image: registry.k8s.io/e2e-test-images/agnhost:2.53
          args: [serve-hostname, --port=9376]
          ports:
            - containerPort: 9376
              hostPort: 19376
```

Appliquez-le, attendez la fin du déploiement, puis regardez où sont les Pods :

```bash
kubectl apply -n essai-ds -f sentinelle.yaml
kubectl rollout status daemonset/sentinelle -n essai-ds --timeout=120s
kubectl get pods -n essai-ds -o wide
```

```text
NAME               READY   STATUS    RESTARTS   AGE   IP             NODE         NOMINATED NODE   READINESS GATES
sentinelle-qkcwc   1/1     Running   0          1s    10.244.38.68   k8s-w1.lab   <none>           <none>
```

Un seul Pod, sur `k8s-w1.lab`. Relevez l'adresse de chaque nœud, dans la
colonne `INTERNAL-IP` :

```bash
kubectl get nodes -o wide
```

```text
NAME         STATUS   ROLES           AGE   VERSION   INTERNAL-IP   ...
k8s-cp.lab   Ready    control-plane   69m   v1.37.4   10.10.50.11   ...
k8s-w1.lab   Ready    <none>          67m   v1.37.4   10.10.50.12   ...
```

Appelez le port 19376 du worker :

```bash
curl -s -m 3 http://10.10.50.12:19376
```

```text
sentinelle-qkcwc
```

**À vous :** prédisez ce que répond le control plane, puis vérifiez avec
`curl` sur son adresse.

**Réponse :** rien. `curl` n'affiche rien, et `echo $?` donne `7` :
connexion refusée. Le control plane n'a pas de Pod `sentinelle`. Il porte un
taint qui écarte les Pods qui ne le tolèrent pas, ceux d'un DaemonSet compris.
C'est précisément l'objet du challenge.

## ⚔️ Exercice 2 : deux DaemonSets veulent le même port

**À vous :** créez `doublon.yaml`, un second DaemonSet identique à
`sentinelle`, qui demande lui aussi le port 19376 du nœud. Copiez le fichier,
puis remplacez `sentinelle` par `doublon` aux trois endroits où il apparaît :
le nom, le sélecteur et le label du template.

```bash
cp sentinelle.yaml doublon.yaml
```

Avant de l'appliquer, prédisez : dans quel état sera son Pod ?

```bash
kubectl apply -n essai-ds -f doublon.yaml
kubectl get pods -n essai-ds -l app=doublon
```

**Réponse :** il reste `Pending` :

```text
NAME            READY   STATUS    RESTARTS   AGE
doublon-p8gbn   0/1     Pending   0          10s
```

**À vous :** trouvez la raison donnée par le scheduler. Elle est dans les
événements du Pod, en bas de la sortie de `kubectl describe`.

**Réponse :**

```bash
kubectl describe pod -n essai-ds -l app=doublon
```

```text
Events:
  Type     Reason            Age   From               Message
  ----     ------            ----  ----               -------
  Warning  FailedScheduling  10s   default-scheduler  0/2 nodes are available: 1 node(s) didn't have free ports for the requested pod ports, 1 node(s) didn't satisfy plugin(s) [NodeAffinity]. preemption: 0/2 nodes are available: 1 No preemption victims found for incoming pod, 1 Preemption is not helpful for scheduling.
```

Deux raisons, une par nœud. Sur le worker, le port 19376 est déjà pris par
`sentinelle` (`didn't have free ports`). L'autre nœud est refusé par
`NodeAffinity` : chaque Pod d'un DaemonSet est attaché à un nœud précis, et ne
peut pas aller ailleurs. Deux agents qui publient le même `hostPort` ne
peuvent donc pas cohabiter sur un nœud. Supprimez `doublon` :

```bash
kubectl delete daemonset doublon -n essai-ds
```

## 🏠 Exercice 3 : partager le réseau du nœud sans perdre le DNS du cluster

Un agent réseau tourne souvent en `hostNetwork`. Écrivez ce Pod dans
`sonde-hote.yaml` :

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: sonde-hote
spec:
  hostNetwork: true
  containers:
    - name: sonde
      image: busybox:1.38.0@sha256:a46257e06c82ad85242d0d38077d0a52d9896389ca60a1a59d3463db586e5fa4
      command: [sleep, "3600"]
```

Appliquez-le et attendez qu'il soit prêt :

```bash
kubectl apply -n essai-ds -f sonde-hote.yaml
kubectl wait --for=condition=Ready pod/sonde-hote -n essai-ds --timeout=120s
```

**À vous :** depuis ce Pod, le nom du Service `kubernetes` se résout-il ?
Prédisez, puis vérifiez :

```bash
kubectl exec sonde-hote -n essai-ds -- nslookup -timeout=3 kubernetes.default.svc.cluster.local
```

**Réponse :** non.

```text
;; connection timed out; no servers could be reached

command terminated with exit code 1
```

En `hostNetwork`, la politique DNS par défaut (`ClusterFirst`) donne au Pod le
DNS du nœud, qui ne connaît pas les noms du cluster. La politique qui garde le
DNS du cluster s'appelle `ClusterFirstWithHostNet`.

**À vous :** ajoutez à `sonde-hote.yaml` le champ `dnsPolicy` avec cette
valeur, au même niveau que `hostNetwork`. Prédisez : `kubectl apply` met-il
le Pod à jour ?

**Réponse :** non, l'API refuse :

```text
The Pod "sonde-hote" is invalid: spec: Forbidden: pod updates may not change fields other than `spec.containers[*].image`, ...
```

La plupart des champs d'un Pod ne changent plus après sa création. Supprimez
le Pod, appliquez le fichier, attendez qu'il soit prêt, puis relancez
`nslookup`.

**Réponse :**

```bash
kubectl delete pod sonde-hote -n essai-ds
kubectl apply -n essai-ds -f sonde-hote.yaml
kubectl wait --for=condition=Ready pod/sonde-hote -n essai-ds --timeout=120s
kubectl exec sonde-hote -n essai-ds -- nslookup -timeout=3 kubernetes.default.svc.cluster.local
```

```text
Server:		10.96.0.10
Address:	10.96.0.10:53


Name:	kubernetes.default.svc.cluster.local
Address: 10.96.0.1
```

Le nom se résout. Un agent en `hostNetwork` qui doit joindre des Services par
leur nom a besoin de cette politique.

## 🚧 Exercice 4 : vider un nœud qui porte des Pods de DaemonSet

`kubectl drain` vide un nœud avant une maintenance. Avec `--dry-run=server`,
l'API vérifie tout, mais rien n'est déplacé.

**À vous :** le worker porte `sentinelle` et `sonde-hote`. Prédisez : la
vidange passe-t-elle ? Vérifiez :

```bash
kubectl drain k8s-w1.lab --dry-run=server
```

**Réponse :** non, deux blocages :

```text
node/k8s-w1.lab cordoned (server dry run)
error: unable to drain node "k8s-w1.lab" due to error: [cannot delete DaemonSet-managed Pods (use --ignore-daemonsets to ignore): calico-system/calico-node-wxskl, calico-system/csi-node-driver-j5zd7, essai-ds/sentinelle-qkcwc, kube-system/kube-proxy-m8hb4, cannot delete Pods that declare no controller (use --force to override): essai-ds/sonde-hote], continuing command...
There are pending nodes to be drained:
 k8s-w1.lab
cannot delete DaemonSet-managed Pods (use --ignore-daemonsets to ignore): calico-system/calico-node-wxskl, calico-system/csi-node-driver-j5zd7, essai-ds/sentinelle-qkcwc, kube-system/kube-proxy-m8hb4
cannot delete Pods that declare no controller (use --force to override): essai-ds/sonde-hote
```

Les Pods de DaemonSet ne peuvent pas être évincés : le DaemonSet les
recréerait aussitôt sur le même nœud. Et `sonde-hote`, créé sans contrôleur,
serait perdu pour de bon.

**À vous :** levez les deux blocages. Le message donne l'option pour les Pods
de DaemonSet. Pour `sonde-hote`, ne forcez pas : supprimez-le vous-même, puis
relancez la vidange à blanc.

**Réponse :**

```bash
kubectl delete pod sonde-hote -n essai-ds
kubectl drain k8s-w1.lab --dry-run=server --ignore-daemonsets
```

```text
node/k8s-w1.lab cordoned (server dry run)
Warning: ignoring DaemonSet-managed Pods: calico-system/calico-node-wxskl, calico-system/csi-node-driver-j5zd7, essai-ds/sentinelle-qkcwc, kube-system/kube-proxy-m8hb4
node/k8s-w1.lab drained (server dry run)
```

La vidange passe : les Pods de DaemonSet restent sur le nœud, et il n'y a plus
rien d'autre à évincer. Le nœud n'a pas bougé, puisque tout était à blanc :

```bash
kubectl get nodes
```

```text
NAME         STATUS   ROLES           AGE   VERSION
k8s-cp.lab   Ready    control-plane   71m   v1.37.4
k8s-w1.lab   Ready    <none>          68m   v1.37.4
```

## 🧹 Nettoyage

Supprimez le namespace d'essai :

```bash
kubectl delete namespace essai-ds
```

```text
namespace "essai-ds" deleted
```

Quittez ensuite la machine et remettez le lab à zéro. `dsoxlab reset` rejoue
le nettoyage puis la préparation du lab : vous retrouvez exactement l'état de
départ du challenge. Il vous demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset cka-daemonset-all-nodes
dsoxlab check cka-daemonset-all-nodes
```

```text
╭─ Résultat : cka-daemonset-all-nodes ─╮
│  0 / 100 pts                         │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests     │
╰──────────────────────────────────────╯
```

0 sur 5 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : un agent sur chaque nœud, control plane compris,
sans retirer son taint.

```bash
dsoxlab run cka-daemonset-all-nodes
dsoxlab challenge cka-daemonset-all-nodes
```
