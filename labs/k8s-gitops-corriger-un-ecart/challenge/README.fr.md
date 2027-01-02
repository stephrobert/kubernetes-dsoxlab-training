# Challenge : Corriger un écart entre Git et la production avec Argo CD

## 📍 La situation

Le planétarium a une deuxième application, **`ciel`**, la carte du ciel du
soir. Elle est décrite dans le même dépôt que la réservation, dans le dossier
**`ciel/`** de votre clone **`~/planetarium`**. Argo CD la suit sous le nom
d'Application **`ciel`**, et son manifeste est dans **`~/argocd/ciel.yaml`**.

Ces dernières semaines, plusieurs personnes sont intervenues sur cette
application, pas toujours par Git. Aujourd'hui, la production ne correspond
plus au dépôt, et personne ne sait dire en quoi.

## 🎯 Ce que vous devez obtenir

1. Le dépôt demande **4 exemplaires** de `ciel`, sur la branche `main`.
2. La production est **conforme au dépôt** : 4 exemplaires prêts, et Argo CD
   dit l'application `Synced`.
3. Argo CD **applique seul** les nouveaux commits de `ciel` **et corrige seul**
   une modification faite à la main.
4. Rien ne reste dans le namespace `ciel` qui ne soit **plus dans le dépôt**.
5. Argo CD a appliqué en dernier **le commit de tête** du dépôt.

Cherchez d'abord les écarts, avant de corriger quoi que ce soit.

## 🧭 Les repères utiles

Comparez ce que dit le dépôt, ce qui tourne et ce que dit Argo CD, comme dans
le cours. La liste des ressources que suit une Application dit aussi lesquelles
ne correspondent plus. Une correction qui ne passe pas par Git ne tient pas.

## ✅ Comment vous saurez que c'est bon

Les tests lisent le dépôt Git que suit Argo CD, l'Application `ciel` et le
namespace `ciel`. Argo CD relit le dépôt environ toutes les deux minutes : après
votre dernier `git push`, laissez-lui le temps de passer.

```bash
dsoxlab check k8s-gitops-corriger-un-ecart
```
