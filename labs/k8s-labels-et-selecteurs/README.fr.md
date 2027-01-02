# Étiqueter et sélectionner des Pods

Dans la leçon, vous avez posé et retiré des labels sur des Pods, comparé les
sélecteurs `=`, `!=`, `in`, `notin` et `!clé`, écrit un label durable dans le
modèle de Pod avec `kubectl patch`, et vu qu'une annotation ne se filtre pas.
Ce cours vous fait refaire ces gestes sur des **Deployments**, en trouvant
vous-même une partie des commandes. Il ajoute trois choses que la leçon ne
montre pas :

- vérifier à blanc une suppression par sélecteur, avant qu'une négation
  n'emporte un objet de trop ;
- le label du modèle de Pod qu'on ne peut pas changer : celui que lit le
  sélecteur du Deployment ;
- lire les labels et les annotations d'un objet avec `--list`.

Vous travaillez dans un namespace d'essai, `essai-labels`, avec trois
Deployments, `panier`, `stock` et `journal`. Le challenge vous demandera le
même genre de travail sur d'autres objets : vous le ferez seul, à la fin.

Page associée : [Labels et annotations Kubernetes : kubectl label et annotate](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-label-annotate/).

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run k8s-labels-et-selecteurs
```

Vous êtes maintenant connecté à la machine `k8s-kind.lab`. Le cluster kind
`boutique` y tourne, et votre kubectl le vise déjà.

Créez le namespace d'essai et ses trois Deployments. Ces commandes préparent
le terrain, elles ne sont pas l'exercice :

```bash
kubectl create namespace essai-labels
kubectl create deployment panier -n essai-labels --replicas=2 \
  --image=nginx:1.30.5@sha256:9bf97bd7714f5e24c1ccd545ecb9eb5435cb6d109c97cebb15e7e455e0239edb
kubectl create deployment stock -n essai-labels --replicas=2 \
  --image=nginx:1.30.5@sha256:9bf97bd7714f5e24c1ccd545ecb9eb5435cb6d109c97cebb15e7e455e0239edb
kubectl create deployment journal -n essai-labels --replicas=1 \
  --image=nginx:1.30.5@sha256:9bf97bd7714f5e24c1ccd545ecb9eb5435cb6d109c97cebb15e7e455e0239edb
```

```text
namespace/essai-labels created
deployment.apps/panier created
deployment.apps/stock created
deployment.apps/journal created
```

## 📚 Exercice 1 : étiqueter plusieurs Deployments d'un coup

Dans la leçon, `-l app=web` choisissait les Pods d'une seule application. Ici,
vous voulez poser `equipe=ventes` sur `panier` **et** `stock` en une seule
commande. Le sélecteur `in` choisit les objets dont la valeur fait partie
d'une liste :

```bash
kubectl label deployments -n essai-labels -l "app in (panier,stock)" equipe=ventes
```

```text
deployment.apps/panier labeled
deployment.apps/stock labeled
```

Deux lignes : un objet touché par ligne. `journal` n'est pas dans la liste, il
n'a rien reçu.

À vous maintenant : posez `equipe=exploitation` sur `journal`. Vous connaissez
le nom de l'objet, vous n'avez donc pas besoin de sélecteur. Ensuite, affichez
les trois Deployments avec une colonne `EQUIPE` : la leçon donne l'option qui
fait d'un label une colonne.

Réponse :

```bash
kubectl label deployment journal -n essai-labels equipe=exploitation
kubectl get deployments -n essai-labels -L equipe
```

```text
deployment.apps/journal labeled
NAME      READY   UP-TO-DATE   AVAILABLE   AGE   EQUIPE
journal   0/1     1            0           1s    exploitation
panier    0/2     2            0           1s    ventes
stock     0/2     2            0           1s    ventes
```

La colonne `READY` peut encore afficher `0/2` : les Pods démarrent. Les labels,
eux, sont déjà posés.

## 📚 Exercice 2 : vérifier à blanc une suppression par sélecteur

Retirez d'abord le label `equipe` de `journal`. La leçon montre le geste : un
tiret collé derrière la clé.

Réponse :

```bash
kubectl label deployment journal -n essai-labels equipe-
```

```text
deployment.apps/journal unlabeled
```

Imaginez maintenant qu'on vous demande de supprimer les Deployments des
équipes autres que `ventes`. Un collègue propose `-l "equipe!=ventes"`. Avant
de lancer quoi que ce soit, **prédisez** : quel Deployment cette commande
supprimerait-elle ?

Ne la lancez pas telle quelle. L'option `--dry-run=server` fait vérifier la
demande par le cluster et affiche ce qui serait supprimé, sans rien supprimer :

```bash
kubectl delete deployments -n essai-labels -l "equipe!=ventes" --dry-run=server
```

```text
deployment.apps "journal" deleted from essai-labels namespace (server dry run)
```

`journal` serait supprimé, alors qu'il n'appartient à aucune équipe. Une
négation garde aussi les objets qui n'ont pas du tout la clé.

Corrigez le sélecteur pour ne viser que les Deployments qui **ont** une clé
`equipe`, avec une autre valeur que `ventes`. La leçon donne la forme : deux
conditions séparées par une virgule. Relancez à blanc.

Réponse :

```bash
kubectl delete deployments -n essai-labels -l "equipe,equipe!=ventes" --dry-run=server
```

```text
No resources found
```

Aucun objet : c'est juste, plus aucun Deployment n'a d'autre équipe que
`ventes`.

Dernière vérification, avant de lancer : `"equipe notin (ventes)"` rend-il
`journal` ? Et `'!equipe'` ? Lancez les deux avec `kubectl get deployments`.
Le second s'écrit entre apostrophes : entre guillemets, un bash interactif
prend `!equipe` pour un rappel de l'historique, répond
`bash: !equipe: event not found` et ne lance rien.

```bash
kubectl get deployments -n essai-labels -l "equipe notin (ventes)"
kubectl get deployments -n essai-labels -l '!equipe'
```

```text
NAME      READY   UP-TO-DATE   AVAILABLE   AGE
journal   0/1     1            0           1s
NAME      READY   UP-TO-DATE   AVAILABLE   AGE
journal   0/1     1            0           1s
```

Les deux rendent `journal`. `notin` se comporte comme `!=` : il garde les
objets sans la clé. `!equipe`, lui, ne choisit **que** les objets sans la clé.

## 📚 Exercice 3 : le label du modèle qu'on ne peut pas changer

Les Pods de `stock` portent-ils `equipe=ventes` ? Prédisez, puis regardez :

```bash
kubectl get pods -n essai-labels -l app=stock --show-labels
```

```text
NAME                     READY   STATUS    RESTARTS   AGE   LABELS
stock-565d974c88-968vm   1/1     Running   0          2s    app=stock,pod-template-hash=565d974c88
stock-565d974c88-kxs22   1/1     Running   0          2s    app=stock,pod-template-hash=565d974c88
```

Non. `kubectl describe` montre les deux endroits où un Deployment range ses
labels, sans écrire de jsonpath :

```bash
kubectl describe deployment stock -n essai-labels
```

```text title="Extrait de la sortie"
Labels:                 app=stock
                        equipe=ventes
Selector:               app=stock
Pod Template:
  Labels:  app=stock
```

`Labels` sont ceux du Deployment lui-même. `Pod Template` / `Labels` sont ceux
que reçoit chaque nouveau Pod. `Selector` dit comment le Deployment retrouve
ses Pods.

Ajoutez `niveau=critique` dans le modèle de Pod de `stock`. Complétez la
commande : remplacez `____` par le champ du modèle de Pod, le même que dans la
leçon.

```bash
kubectl patch deployment stock -n essai-labels -p '{"spec":{"____":{"metadata":{"labels":{"niveau":"critique"}}}}}'
```

Réponse : `template`. Attendez ensuite que les Pods soient remplacés, et
cherchez-les par ce label :

```bash
kubectl patch deployment stock -n essai-labels -p '{"spec":{"template":{"metadata":{"labels":{"niveau":"critique"}}}}}'
kubectl rollout status deployment/stock -n essai-labels --timeout=120s
kubectl get pods -n essai-labels -l niveau=critique
```

```text title="Extrait de la sortie"
deployment.apps/stock patched
deployment "stock" successfully rolled out
NAME                    READY   STATUS    RESTARTS   AGE
stock-6bb545dd4-jwzzf   1/1     Running   0          1s
stock-6bb545dd4-xs57j   1/1     Running   0          2s
```

Les noms des Pods ont changé : modifier le modèle remplace les Pods.

Voici le cas que la leçon ne montre pas. Reprenez la même commande, mais
changez cette fois la valeur de `app` dans le modèle : `app` à `entrepot` au
lieu de `niveau` à `critique`. Lancez-la et lisez l'erreur.

Réponse :

```bash
kubectl patch deployment stock -n essai-labels -p '{"spec":{"template":{"metadata":{"labels":{"app":"entrepot"}}}}}'
```

```text
The Deployment "stock" is invalid: spec.template.metadata.labels: Invalid value: {"app":"entrepot","niveau":"critique"}: `selector` does not match template `labels`
```

Le cluster refuse. Le sélecteur de `stock` vaut `app=stock` : un Pod créé avec
`app=entrepot` ne serait plus retrouvé par son propre Deployment. Vous pouvez
**ajouter** des labels au modèle, pas changer ceux que lit le sélecteur.

## 📚 Exercice 4 : annoter par sélecteur et relire avec `--list`

Annotez en une seule commande les Deployments de l'équipe `ventes`, avec une
annotation `revue` qui vaut `à relire avant la mise en production`. Prenez la
commande de l'exercice 1 : changez le verbe, le sélecteur et la paire
`clé=valeur`. La valeur contient des espaces, mettez-la entre guillemets.

Réponse :

```bash
kubectl annotate deployments -n essai-labels -l equipe=ventes revue="à relire avant la mise en production"
```

```text
deployment.apps/panier annotated
deployment.apps/stock annotated
```

Le tableau de `kubectl get` n'affiche pas les annotations. On les trouve dans
`kubectl get -o yaml`, sous `metadata.annotations`, au milieu de tout le reste.
L'option `--list` de `kubectl annotate` les affiche seules, pour un objet,
une par ligne :

```bash
kubectl annotate deployment panier -n essai-labels --list
```

```text
revue=à relire avant la mise en production
deployment.kubernetes.io/revision=1
```

La seconde ligne a été posée par le contrôleur de Deployment, pas par vous.
`kubectl label` a la même option : affichez les labels de `panier` de la même
façon.

Réponse :

```bash
kubectl label deployment panier -n essai-labels --list
```

```text
app=panier
equipe=ventes
```

Dernière question : pouvez-vous choisir des Deployments par l'annotation
`revue` ? Essayez avec `-l revue`.

```bash
kubectl get deployments -n essai-labels -l revue
```

```text
No resources found in essai-labels namespace.
```

Rien : un sélecteur ne lit que les labels, jamais les annotations.

## 🧹 Nettoyage

Supprimez d'abord ce que vous avez créé pendant les exercices : le namespace
d'essai, avec ses trois Deployments.

```bash
kubectl delete namespace essai-labels
```

```text
namespace "essai-labels" deleted
```

Quittez ensuite la machine et remettez le lab à zéro. `dsoxlab reset` rejoue
le nettoyage puis la préparation du lab : vous retrouvez exactement l'état de
départ du challenge. Il vous demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset k8s-labels-et-selecteurs
dsoxlab check k8s-labels-et-selecteurs
```

```text title="Extrait de la sortie"
╭─ Résultat : k8s-labels-et-selecteurs ─╮
│  0 / 100 pts                          │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests      │
╰───────────────────────────────────────╯
```

0 sur 4 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : étiqueter durablement les Pods d'une application,
documenter son Deployment, et écrire un sélecteur avec une négation.

```bash
dsoxlab run k8s-labels-et-selecteurs
dsoxlab challenge k8s-labels-et-selecteurs
```
