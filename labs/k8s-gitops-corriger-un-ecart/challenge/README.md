# Challenge: Fix a gap between Git and production with Argo CD

## 📍 The situation

The planetarium has a second application, **`ciel`**, the map of tonight's
sky. It is described in the same repository as the booking page, in the
**`ciel/`** folder of your clone **`~/planetarium`**. Argo CD follows it as the
**`ciel`** Application, and its manifest is in **`~/argocd/ciel.yaml`**.

Over the last weeks, several people worked on this application, not always
through Git. Today, production no longer matches the repository, and nobody
can say how.

## 🎯 What you must obtain

1. The repository asks for **4 copies** of `ciel`, on the `main` branch.
2. Production **matches the repository**: 4 ready copies, and Argo CD reports
   the application `Synced`.
3. Argo CD **applies** new commits of `ciel` **and corrects** a manual change
   **by itself**.
4. Nothing is left in the `ciel` namespace that is **no longer in the
   repository**.
5. Argo CD last applied **the head commit** of the repository.

Look for the gaps first, before correcting anything.

## 🧭 Useful landmarks

Compare what the repository says, what runs and what Argo CD says, as in the
course. The list of resources an Application follows also tells which ones no
longer match. A correction that does not go through Git does not hold.

## ✅ How you will know it works

The tests read the Git repository Argo CD follows, the `ciel` Application and
the `ciel` namespace. Argo CD reads the repository again about every two
minutes: after your last `git push`, give it time to come by.

```bash
dsoxlab check k8s-gitops-corriger-un-ecart
```
