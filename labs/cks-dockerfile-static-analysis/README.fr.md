# Analyser un Dockerfile avant de construire l'image

La leçon montre comment `trivy config` lit un Dockerfile et dit, constat par
constat, quoi corriger. Ce cours ajoute ce qu'il faut pour s'en servir au
quotidien : analyser aussi un manifeste Kubernetes avec le même outil, ne
garder que les constats graves, faire échouer une chaîne d'intégration par le
code de sortie, et écarter un constat de façon visible.

Vous travaillez dans le dossier `~/essai-recette`, avec une recette Python et
un manifeste de Pod. Le challenge porte sur un autre Dockerfile : vous le
ferez seul, à la fin.

Page associée : [Sécuriser la chaîne d'approvisionnement](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/supply-chain-security/).

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run cks-dockerfile-static-analysis
```

Vous êtes maintenant connecté à `k8s-cp.lab`, le nœud qui pilote le cluster
kubeadm (le control plane). `trivy` y est installé. Vérifiez sa version :

```bash
trivy --version
```

```text
Version: 0.74.0
```

Les sorties de ce cours viennent de cette version.

Créez le dossier d'essai :

```bash
mkdir -p ~/essai-recette
```

Ouvrez le Dockerfile avec un éditeur, par exemple `nano ~/essai-recette/Dockerfile`,
et écrivez cette recette :

```dockerfile
FROM python:3.13
RUN pip install flask
COPY app.py /app.py
CMD python /app.py
```

Enregistrez, puis ouvrez de la même façon `~/essai-recette/pod.yaml` et
écrivez ce manifeste de Pod privilégié :

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: recette
spec:
  containers:
    - name: app
      image: python:3.13
      securityContext:
        privileged: true
```

## 📄 Exercice 1 : la même analyse, sur un manifeste Kubernetes

`trivy config` ne lit pas que les Dockerfile : il reconnaît aussi les
manifestes Kubernetes, et les analyse avec ses propres règles. Lancez-le sur
le dossier :

```bash
trivy config --quiet ~/essai-recette
```

La sortie est longue. Elle commence par un tableau de synthèse, puis détaille
chaque fichier. Voici son début :

```text
Report Summary

┌────────────┬────────────┬───────────────────┐
│   Target   │    Type    │ Misconfigurations │
├────────────┼────────────┼───────────────────┤
│ Dockerfile │ dockerfile │         2         │
├────────────┼────────────┼───────────────────┤
│ pod.yaml   │ kubernetes │        17         │
└────────────┴────────────┴───────────────────┘
Legend:
- '-': Not scanned
- '0': Clean (no security findings detected)


Dockerfile (dockerfile)
=======================
Tests: 27 (SUCCESSES: 25, FAILURES: 2)
Failures: 2 (UNKNOWN: 0, LOW: 1, MEDIUM: 0, HIGH: 1, CRITICAL: 0)

DS-0002 (HIGH): Specify at least 1 USER command in Dockerfile with non-root user as argument
```

Faites défiler jusqu'à la partie `pod.yaml (kubernetes)`. Elle annonce
`Failures: 17 (UNKNOWN: 0, LOW: 11, MEDIUM: 3, HIGH: 3, CRITICAL: 0)`, puis
chaque constat avec les lignes du manifeste qu'il vise.

Deux fichiers, deux familles de constats. Ceux du Dockerfile commencent par
`DS-`, ceux du manifeste par `KSV-`. Le Pod en cumule 17 : pas d'utilisateur
non root, pas de limite de ressources, conteneur privilégié… Un seul outil
couvre ainsi la recette de l'image et la façon dont elle sera lancée.

## 🎯 Exercice 2 : ne garder que le grave

17 constats d'un coup noient l'essentiel. `--severity` filtre par gravité :

```bash
trivy config --quiet --severity HIGH,CRITICAL ~/essai-recette
```

Dans la sortie, relevez les lignes de constats :

```text
DS-0002 (HIGH): Specify at least 1 USER command in Dockerfile with non-root user as argument
KSV-0014 (HIGH): Container 'app' of Pod 'recette' should set 'securityContext.readOnlyRootFilesystem' to true
KSV-0017 (HIGH): Container 'app' of Pod 'recette' should set 'securityContext.privileged' to false
KSV-0118 (HIGH): pod recette in default namespace is using the default security context, which allows root privileges
```

Il reste un constat élevé sur le Dockerfile (aucun `USER` non root) et trois
sur le manifeste, dont le conteneur privilégié. Le tableau de synthèse le dit
aussi : 1 pour le Dockerfile, 3 pour `pod.yaml`. C'est par eux qu'on commence.
Notez l'identifiant du constat du Dockerfile, `DS-0002` : il resservira à
l'exercice 4.

## 🚦 Exercice 3 : faire échouer une chaîne d'intégration

Par défaut, `trivy config` sort en 0 même quand il trouve des constats : il
informe, il ne bloque rien. `--exit-code 1` le fait sortir en 1 dès qu'un
constat du niveau demandé reste. Essayez d'abord le seuil « critique » :

```bash
trivy config --quiet --severity CRITICAL --exit-code 1 ~/essai-recette
```

Le tableau de synthèse affiche 0 pour les deux fichiers. Lisez le code de
sortie de la commande :

```bash
echo $?
```

```text
0
```

Recommencez avec le seuil « élevé » :

```bash
trivy config --quiet --severity HIGH --exit-code 1 ~/essai-recette
```

```bash
echo $?
```

```text
1
```

Aucun constat critique, donc code 0. Au moins un constat élevé, donc code 1 :
une chaîne d'intégration qui lance cette commande s'arrête là. Le seuil se
choisit par équipe, et il se relève au fur et à mesure des corrections.

## 🙈 Exercice 4 : écarter un constat, en le disant

Un constat qu'on accepte se note dans un fichier `.trivyignore`, un
identifiant par ligne, plutôt que de baisser le seuil pour tout le monde.
Écartez `DS-0002`, relevé à l'exercice 2. Placez-vous dans le dossier :

```bash
cd ~/essai-recette
```

Ouvrez `.trivyignore` avec votre éditeur (`nano .trivyignore`) et écrivez-y
une seule ligne :

```text
DS-0002
```

Relancez l'analyse sur le dossier courant :

```bash
trivy config --quiet --severity HIGH,CRITICAL .
```

```text
┌────────────┬────────────┬───────────────────┐
│   Target   │    Type    │ Misconfigurations │
├────────────┼────────────┼───────────────────┤
│ Dockerfile │ dockerfile │         0         │
├────────────┼────────────┼───────────────────┤
│ pod.yaml   │ kubernetes │         3         │
└────────────┴────────────┴───────────────────┘
```

Le Dockerfile passe à 0 : `DS-0002` n'apparaît plus. Attention, trivy lit
`.trivyignore` dans le **répertoire courant**, pas dans le dossier analysé.
Revenez dans votre dossier personnel et relancez la même analyse :

```bash
cd ~
trivy config --quiet --severity HIGH,CRITICAL ~/essai-recette
```

Le tableau affiche de nouveau 1 pour le Dockerfile, et `DS-0002` revient.
Le fichier reste dans le dépôt, à côté du Dockerfile : quiconque le relit voit
ce qui a été écarté. Écarter un constat n'est pas le corriger, et ce n'est pas
ce que le challenge demande.

## 🧹 Nettoyage

Supprimez le dossier d'essai :

```bash
rm -rf ~/essai-recette
```

La commande n'affiche rien.

Quittez ensuite la machine et remettez le lab à zéro. `dsoxlab reset` rejoue
le nettoyage puis la préparation du lab : vous retrouvez exactement l'état de
départ du challenge. Il vous demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset cks-dockerfile-static-analysis
dsoxlab check cks-dockerfile-static-analysis
```

```text
╭─ Résultat : cks-dockerfile-static-analysis ─╮
│  0 / 100 pts                                │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests            │
╰─────────────────────────────────────────────╯
```

0 sur 5 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : un Dockerfile Node auquel l'analyse reproche cinq
constats, à corriger tous sans changer ce que fait l'image.

```bash
dsoxlab run cks-dockerfile-static-analysis
dsoxlab challenge cks-dockerfile-static-analysis
```
