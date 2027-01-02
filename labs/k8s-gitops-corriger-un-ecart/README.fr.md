# Corriger un écart entre Git et la production avec Argo CD

Avec GitOps, ce qui doit tourner est écrit dans un dépôt Git, et un agent,
ici Argo CD, ramène la production à ce qui est écrit. Ce cours vous fait
toucher les deux chemins d'un changement : par Git, qu'Argo CD applique, et à
la main, qu'Argo CD laisse ou défait selon ses réglages. Vous allumerez ces
réglages un par un et vous verrez ce que chacun change.

Vous travaillez sur la page de réservation d'un planétarium, l'application
`reservation`, servie par Apache httpd. Le challenge vous demandera le même
travail sur une autre application du planétarium : vous le ferez seul, à la
fin.

Page associée : [GitOps : principes, ArgoCD vs Flux et mise en œuvre](https://www.stephane-robert.info/docs/devops/delivery/gitops/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run k8s-gitops-corriger-un-ecart
```

Vous êtes connecté à la machine `k8s-kind.lab`. Le cluster kind `lab` y
tourne, Argo CD y est installé, et votre kubectl vise déjà ce cluster. Deux
dossiers vous attendent :

- `~/planetarium` : votre clone du dépôt Git que lit Argo CD ;
- `~/argocd` : les manifests des deux Applications Argo CD, `reservation` et
  `ciel`. Une Application dit à Argo CD quel dossier de quel dépôt suivre, et
  dans quel namespace l'appliquer.

Les sorties de ce cours viennent d'Argo CD v3.5.5 et de Kubernetes 1.37.0. Les
noms de Pods et les numéros de commit changent à chaque lab : les vôtres seront
différents.

Placez-vous dans votre clone, vous y resterez tout le cours :

```bash
cd ~/planetarium
```

## 📚 Exercice 1 : lire l'état voulu et l'état réel

Le dépôt décrit l'état **voulu**. Le cluster montre l'état **réel**. Argo CD
compare les deux. Avant de changer quoi que ce soit, vous lisez les trois.

Affichez la description de la page de réservation dans le dépôt :

```bash
cat reservation/deployment.yaml
```

```text
apiVersion: apps/v1
kind: Deployment
metadata:
  name: reservation
spec:
  replicas: 2
  selector:
    matchLabels:
      app: reservation
  template:
    metadata:
      labels:
        app: reservation
    spec:
      containers:
        - name: httpd
          image: httpd:2.4.72@sha256:1d8c9f08f254f0c26dd44956602919754ee47cc82290f6ab57ea8b89ee9490fc
          ports:
            - containerPort: 80
          volumeMounts:
            - name: page
              mountPath: /usr/local/apache2/htdocs
      volumes:
        - name: page
          configMap:
            name: page-reservation
```

La ligne `replicas: 2` est le nombre d'exemplaires voulu. Le dossier contient
aussi le Service, la page et une annonce :

```bash
ls reservation
```

```text
annonce.yaml
deployment.yaml
page.yaml
service.yaml
```

Demandez maintenant au cluster ce qui tourne :

```bash
kubectl get deployment -n reservation
```

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   2/2     2            2           26s
```

Deux aussi. C'est le même nombre, mais il répond à une autre question : ce qui
existe en ce moment. Demandez enfin à Argo CD ce qu'il en pense :

```bash
kubectl get applications -n argocd
```

```text
NAME          SYNC STATUS   HEALTH STATUS
ciel          OutOfSync     Healthy
reservation   Synced        Healthy
```

`Synced` veut dire que l'état réel correspond au dépôt, `OutOfSync` qu'il
ne correspond plus. `Healthy` dit que les objets fonctionnent. Laissez `ciel`
de côté, c'est l'application du challenge.

Argo CD note aussi le commit qu'il a comparé. Affichez-le :

```bash
kubectl get application reservation -n argocd -o jsonpath='{.status.sync.revision}'
```

```text
006b46f5c4e40b606f9c3a60d6afed8a072fc359
```

La réponse n'est pas suivie d'un retour à la ligne : votre invite s'affiche
collée derrière. Comparez avec le dernier commit du dépôt :

```bash
git log --oneline
```

```text
947363e ciel : l'éclipse est passée, on retire l'annonce
006b46f planétarium : réservation et carte du ciel
```

Le numéro complet d'Argo CD commence comme le commit `006b46f`. Le commit
`947363e` ne touche que le dossier `ciel`, il ne change rien pour
`reservation`.

## 📚 Exercice 2 : changer par Git

L'équipe veut trois exemplaires pour les soirées. Elle ne le dit pas au
cluster : elle l'écrit dans le dépôt.

Ouvrez le fichier dans nano :

```bash
nano reservation/deployment.yaml
```

Remplacez `replicas: 2` par `replicas: 3`, enregistrez avec `Ctrl+O` puis
`Entrée`, et quittez avec `Ctrl+X`. Vérifiez votre modification :

```bash
git diff
```

```text
diff --git a/reservation/deployment.yaml b/reservation/deployment.yaml
index a7726d4..1a8d644 100644
--- a/reservation/deployment.yaml
+++ b/reservation/deployment.yaml
@@ -3,7 +3,7 @@ kind: Deployment
 metadata:
   name: reservation
 spec:
-  replicas: 2
+  replicas: 3
   selector:
     matchLabels:
       app: reservation
```

À vous d'enregistrer ce changement. Complétez les trois commandes : ajoutez le
fichier, faites un commit avec un message qui dit pourquoi, puis envoyez-le au
dépôt.

```bash
git add ______
git commit -m "______"
git ______
```

**Réponse :**

```bash
git add reservation/deployment.yaml
git commit -m "reservation : 3 exemplaires pour les soirées"
git push
```

```text
[main 6afa15d] reservation : 3 exemplaires pour les soirées
 1 file changed, 1 insertion(+), 1 deletion(-)
To /srv/git/planetarium.git
   947363e..6afa15d  main -> main
```

Regardez tout de suite le cluster :

```bash
kubectl get deployment reservation -n reservation
```

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   2/2     2            2           26s
```

Toujours deux, et Argo CD affiche toujours `Synced`. Il ne relit pas le dépôt
à chaque instant : il y repasse environ toutes les deux minutes, et compare
entre-temps avec la dernière version lue. Relancez `kubectl get deployment`
avec la flèche du haut toutes les trente secondes. Au bout de quelques
minutes, sans aucune autre commande :

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   3/3     3            3           4m38s
```

Ici, il a fallu un peu plus de quatre minutes. Relisez le commit comparé par
Argo CD avec la commande `jsonpath` de l'exercice 1 : il commence maintenant
par `6afa15d`, votre commit.

**Question :** vous n'avez lancé aucune commande vers le cluster. Qui a
contacté qui ?

**Réponse :** Argo CD, qui tourne dans le cluster, est venu lire le dépôt, puis
a appliqué le changement sur place. Votre `git push` n'a parlé qu'au dépôt.
C'est le mode pull : l'agent vient chercher, personne ne pousse vers la
production.

## 📚 Exercice 3 : changer à la main

Une soirée chargée, quelqu'un veut cinq exemplaires tout de suite, et passe par
le cluster. L'Application a la synchronisation automatique, mais rien d'autre.

**Prédisez :** après une minute, combien d'exemplaires trouverez-vous ?

Lancez la commande :

```bash
kubectl scale deployment reservation -n reservation --replicas=5
```

```text
deployment.apps/reservation scaled
```

Attendez une bonne minute, puis relancez `kubectl get deployment reservation -n
reservation` :

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   5/5     5            5           6m9s
```

**Réponse :** cinq, et ça tient. Une autre valeur, par exemple 4, tiendrait
aussi. Argo CD a pourtant vu le changement :

```bash
kubectl get applications -n argocd
```

```text
NAME          SYNC STATUS   HEALTH STATUS
ciel          OutOfSync     Healthy
reservation   OutOfSync     Healthy
```

Il signale l'écart, et il le laisse.

## 📚 Exercice 4 : lire l'écart

Demandez le détail à Argo CD :

```bash
kubectl describe application reservation -n argocd
```

La sortie est longue. Cherchez la partie `Resources:`, la liste des objets
que l'Application suit (extrait) :

```text
  Resources:
    Kind:       ConfigMap
    Name:       annonce-soiree
    Namespace:  reservation
    Status:     Synced
    Version:    v1
    Kind:       ConfigMap
    Name:       page-reservation
    Namespace:  reservation
    Status:     Synced
    Version:    v1
    Kind:       Service
    Name:       reservation
    Namespace:  reservation
    Status:     Synced
    Version:    v1
    Group:      apps
    Kind:       Deployment
    Name:       reservation
    Namespace:  reservation
    Status:     OutOfSync
    Version:    v1
```

**Question :** répondez avec ce que vous avez déjà lu. Combien d'exemplaires
le dépôt demande-t-il ? Combien en tourne-t-il ? Et que va faire Argo CD ?

**Réponse :** le dépôt demande 3 (votre commit de l'exercice 2), le cluster en
fait tourner 5, et seul le Deployment diffère. Argo CD ne fera rien : la
synchronisation automatique applique les **nouveaux commits**, pas les
modifications faites à la main. Un écart né hors de Git s'appelle une
**dérive**.

## 📚 Exercice 5 : activer la correction des écarts

Le réglage qui fait corriger les dérives se pose dans l'Application, sous
`syncPolicy.automated`. Affichez le manifeste :

```bash
cat ~/argocd/reservation.yaml
```

```text
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: reservation
  namespace: argocd
spec:
  project: default
  source:
    repoURL: ssh://git@172.18.0.1/srv/git/planetarium.git
    targetRevision: main
    path: reservation
  destination:
    server: https://kubernetes.default.svc
    namespace: reservation
  syncPolicy:
    automated:
      enabled: true
    syncOptions:
      - CreateNamespace=true
```

Le cluster porte la documentation des champs d'une Application. Lisez celle
du bloc `automated` :

```bash
kubectl explain application.spec.syncPolicy.automated
```

```text
FIELDS:
  allowEmpty	<boolean>
    AllowEmpty allows apps have zero live resources (default: false)

  enabled	<boolean>
    Enable allows apps to explicitly control automated sync

  prune	<boolean>
    Prune specifies whether to delete resources from the cluster that are not
    found in the sources anymore as part of automated sync (default: false)

  selfHeal	<boolean>
    SelfHeal specifies whether to revert resources back to their desired state
    upon modification in the cluster (default: false)
```

**À vous :** trouvez le champ qui ramène une ressource modifiée dans le
cluster à son état voulu. Ajoutez-le dans `~/argocd/reservation.yaml` avec
nano, sous `enabled: true` et à la même indentation, avec la valeur `true`.
Puis appliquez le fichier avec `kubectl apply -f`.

**Réponse :** c'est `selfHeal`. Le bloc devient :

```yaml
    automated:
      enabled: true
      selfHeal: true
```

```bash
kubectl apply -f ~/argocd/reservation.yaml
```

```text
application.argoproj.io/reservation configured
```

Ne relancez rien d'autre. Affichez le Deployment après quelques secondes :

```bash
kubectl get deployment reservation -n reservation
```

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   3/3     3            3           6m14s
```

Argo CD est revenu à 3 en moins de cinq secondes, sans nouveau commit : il a
corrigé l'écart qui traînait déjà. Refaites le `kubectl scale` de
l'exercice 3 avec 5, puis relisez le Deployment : il est revenu à 3 presque
aussitôt. Pour changer le nombre d'exemplaires, il faut maintenant passer par
Git.

## 📚 Exercice 6 : annuler par un commit

Trois exemplaires, finalement, c'est trop. L'équipe revient à deux. Elle ne
tape pas de commande sur le cluster, et elle ne réécrit pas l'historique :
elle annule son commit par un nouveau commit.

**À vous :** la commande `git revert` crée un commit qui fait l'inverse d'un
commit donné. Composez-la pour annuler le dernier commit (`HEAD`), sans
ouvrir d'éditeur pour le message (option `--no-edit`), puis envoyez le
résultat au dépôt.

**Réponse :**

```bash
git revert --no-edit HEAD
```

```text
[main 7604f04] Revert "reservation : 3 exemplaires pour les soirées"
 Date: Sat Jan 2 17:37:32 2027 +0000
 1 file changed, 1 insertion(+), 1 deletion(-)
```

```bash
git push
```

Relisez l'historique :

```bash
git log --oneline
```

```text
7604f04 Revert "reservation : 3 exemplaires pour les soirées"
6afa15d reservation : 3 exemplaires pour les soirées
947363e ciel : l'éclipse est passée, on retire l'annonce
006b46f planétarium : réservation et carte du ciel
```

Rien n'est effacé : on lit l'erreur, puis son annulation. Attendez le passage
d'Argo CD en relançant `kubectl get deployment reservation -n reservation`.
Ici, il a fallu deux minutes et demie pour revenir à deux :

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   2/2     2            2           8m51s
```

## 📚 Exercice 7 : retirer un fichier du dépôt

La soirée est passée, l'annonce n'a plus lieu d'être. Elle est dans le
cluster, sous la forme d'un ConfigMap :

```bash
kubectl get configmaps -n reservation
```

```text
NAME               DATA   AGE
annonce-soiree     1      8m51s
kube-root-ca.crt   1      8m51s
page-reservation   1      8m51s
```

**À vous :** retirez `reservation/annonce.yaml` du dépôt avec `git rm`, faites
un commit, et poussez-le.

**Prédisez :** après le passage d'Argo CD, le ConfigMap `annonce-soiree`
sera-t-il encore là ?

Attendez quatre à cinq minutes, puis relisez les ConfigMaps :

```text
NAME               DATA   AGE
annonce-soiree     1      15m
kube-root-ca.crt   1      15m
page-reservation   1      15m
```

**Réponse :** il est toujours là, même avec `selfHeal`. L'Application est
`OutOfSync`, et la partie `Resources:` de `kubectl describe application` le
dit :

```text
    Kind:              ConfigMap
    Name:              annonce-soiree
    Namespace:         reservation
    Requires Pruning:  true
    Status:            OutOfSync
```

`Requires Pruning` : l'objet n'est plus dans le dépôt et il faudrait le
supprimer. Argo CD ne supprime pas de lui-même ce qui a quitté le dépôt, et
c'est une sécurité : un fichier effacé par erreur n'emporte pas ce qui tourne.

**À vous :** relisez la sortie de `kubectl explain` de l'exercice 5. Trouvez
le champ qui autorise cette suppression, ajoutez-le dans
`~/argocd/reservation.yaml` sous `selfHeal: true`, puis appliquez le fichier.

**Réponse :** c'est `prune`.

```yaml
    automated:
      enabled: true
      selfHeal: true
      prune: true
```

Quelques secondes après le `kubectl apply -f ~/argocd/reservation.yaml`,
l'annonce a disparu :

```text
NAME               DATA   AGE
kube-root-ca.crt   1      16m
page-reservation   1      16m
```

Et `kubectl get applications -n argocd` montre `reservation` revenue à
`Synced`.

## 🧹 Nettoyage

L'application `reservation` ne compte pas pour la vérification : vous pouvez
la laisser telle quelle. Le challenge porte sur `ciel`, que vous n'avez pas
touchée. Pour rejouer le cours depuis le début, remettez tout à l'état de
départ :

```bash
dsoxlab reset k8s-gitops-corriger-un-ecart
```

## 🎯 Le challenge

L'application `ciel` ne correspond plus à son dépôt, et personne ne sait dire
en quoi. Trouvez les écarts, puis ramenez-la à ce que demande l'énoncé, par Git
et par les réglages de son Application. L'énoncé est dans
[`challenge/README.fr.md`](challenge/README.fr.md).
