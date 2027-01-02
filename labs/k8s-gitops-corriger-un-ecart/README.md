# Fix a gap between Git and production with Argo CD

With GitOps, what must run is written in a Git repository, and an agent, here
Argo CD, brings production back to what is written. This course makes you
try both paths of a change: through Git, which Argo CD applies, and by hand,
which Argo CD leaves or undoes depending on its settings. You will turn these
settings on one by one and see what each one changes.

You work on the booking page of a planetarium, the `reservation` application,
served by Apache httpd. The challenge will ask you for the same work on
another application of the planetarium: you will do it alone, at the end.

Related page: [GitOps: principles, ArgoCD vs Flux and implementation](https://www.stephane-robert.info/en/docs/devsecops/delivery/gitops/).

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
running. Otherwise, start it:

```bash
dsoxlab run k8s-gitops-corriger-un-ecart
```

You are connected to the `k8s-kind.lab` machine. The kind cluster `lab` runs
on it, Argo CD is installed, and your kubectl already targets this cluster.
Two folders are waiting for you:

- `~/planetarium`: your clone of the Git repository Argo CD reads;
- `~/argocd`: the manifests of the two Argo CD Applications, `reservation` and
  `ciel`. An Application tells Argo CD which folder of which repository to
  follow, and in which namespace to apply it.

The outputs of this course come from Argo CD v3.5.5 and Kubernetes 1.37.0. Pod
names and commit numbers change with every lab: yours will be different.

Move into your clone, you will stay there for the whole course:

```bash
cd ~/planetarium
```

## 📚 Exercise 1: read the desired state and the actual state

The repository describes the **desired** state. The cluster shows the
**actual** state. Argo CD compares the two. Before changing anything, you
read all three.

Display the description of the booking page in the repository:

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

The line `replicas: 2` is the desired number of copies. The folder also holds
the Service, the page and an announcement:

```bash
ls reservation
```

```text
annonce.yaml
deployment.yaml
page.yaml
service.yaml
```

Now ask the cluster what runs:

```bash
kubectl get deployment -n reservation
```

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   2/2     2            2           26s
```

Two as well. It is the same number, but it answers another question: what
exists right now. Finally, ask Argo CD what it thinks:

```bash
kubectl get applications -n argocd
```

```text
NAME          SYNC STATUS   HEALTH STATUS
ciel          OutOfSync     Healthy
reservation   Synced        Healthy
```

`Synced` means the actual state matches the repository, `OutOfSync` that it
no longer does. `Healthy` says the objects work. Leave `ciel` aside, it is the
challenge application.

Argo CD also records the commit it compared. Display it:

```bash
kubectl get application reservation -n argocd -o jsonpath='{.status.sync.revision}'
```

```text
006b46f5c4e40b606f9c3a60d6afed8a072fc359
```

The answer is not followed by a line break: your prompt shows up right behind
it. Compare with the last commit of the repository:

```bash
git log --oneline
```

```text
947363e ciel : l'éclipse est passée, on retire l'annonce
006b46f planétarium : réservation et carte du ciel
```

The full number from Argo CD starts like commit `006b46f`. Commit `947363e`
only touches the `ciel` folder, it changes nothing for `reservation`.

## 📚 Exercise 2: change through Git

The team wants three copies for the evening shows. It does not tell the
cluster: it writes it in the repository.

Open the file in nano:

```bash
nano reservation/deployment.yaml
```

Replace `replicas: 2` with `replicas: 3`, save with `Ctrl+O` then `Enter`, and
quit with `Ctrl+X`. Check your change:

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

Your turn to record this change. Complete the three commands: add the file,
make a commit with a message that says why, then send it to the repository.

```bash
git add ______
git commit -m "______"
git ______
```

**Answer:**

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

Look at the cluster right away:

```bash
kubectl get deployment reservation -n reservation
```

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   2/2     2            2           26s
```

Still two, and Argo CD still shows `Synced`. It does not read the repository
all the time: it comes back about every two minutes, and in between it
compares with the last version it read. Run `kubectl get deployment` again
with the up arrow every thirty seconds. After a few minutes, without any
other command:

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   3/3     3            3           4m38s
```

Here, it took a little over four minutes. Read the commit Argo CD compared
again with the `jsonpath` command of exercise 1: it now starts with
`6afa15d`, your commit.

**Question:** you ran no command against the cluster. Who contacted whom?

**Answer:** Argo CD, which runs in the cluster, came to read the repository,
then applied the change on the spot. Your `git push` only talked to the
repository. This is the pull mode: the agent comes to fetch, nobody pushes to
production.

## 📚 Exercise 3: change by hand

On a busy evening, someone wants five copies right now, and goes through the
cluster. The Application has automated sync, but nothing else.

**Predict:** after one minute, how many copies will you find?

Run the command:

```bash
kubectl scale deployment reservation -n reservation --replicas=5
```

```text
deployment.apps/reservation scaled
```

Wait a good minute, then run `kubectl get deployment reservation -n
reservation` again:

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   5/5     5            5           6m9s
```

**Answer:** five, and it holds. Another value, for example 4, would hold too.
Argo CD did see the change, though:

```bash
kubectl get applications -n argocd
```

```text
NAME          SYNC STATUS   HEALTH STATUS
ciel          OutOfSync     Healthy
reservation   OutOfSync     Healthy
```

It reports the gap, and it leaves it.

## 📚 Exercise 4: read the gap

Ask Argo CD for the details:

```bash
kubectl describe application reservation -n argocd
```

The output is long. Look for the `Resources:` part, the list of objects the
Application follows (excerpt):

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

**Question:** answer with what you have already read. How many copies does
the repository ask for? How many run? And what will Argo CD do?

**Answer:** the repository asks for 3 (your commit of exercise 2), the
cluster runs 5, and only the Deployment differs. Argo CD will do nothing:
automated sync applies **new commits**, not changes made by hand. A gap born
outside Git is called a **drift**.

## 📚 Exercise 5: turn on the correction of gaps

The setting that corrects drifts goes in the Application, under
`syncPolicy.automated`. Display the manifest:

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

The cluster carries the documentation of the fields of an Application. Read
the one for the `automated` block:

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

**Your turn:** find the field that brings a resource changed in the cluster
back to its desired state. Add it to `~/argocd/reservation.yaml` with nano,
under `enabled: true` and at the same indentation, with the value `true`.
Then apply the file with `kubectl apply -f`.

**Answer:** it is `selfHeal`. The block becomes:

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

Do not run anything else. Display the Deployment after a few seconds:

```bash
kubectl get deployment reservation -n reservation
```

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   3/3     3            3           6m14s
```

Argo CD went back to 3 in less than five seconds, without a new commit: it
corrected the gap that was already there. Run the `kubectl scale` of
exercise 3 again with 5, then read the Deployment again: it went back to 3
almost at once. To change the number of copies, you now have to go through
Git.

## 📚 Exercise 6: undo with a commit

Three copies is too many after all. The team goes back to two. It types no
command on the cluster, and it does not rewrite history: it undoes its
commit with a new commit.

**Your turn:** the `git revert` command creates a commit that does the
opposite of a given commit. Compose it to undo the last commit (`HEAD`),
without opening an editor for the message (option `--no-edit`), then send the
result to the repository.

**Answer:**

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

Read the history again:

```bash
git log --oneline
```

```text
7604f04 Revert "reservation : 3 exemplaires pour les soirées"
6afa15d reservation : 3 exemplaires pour les soirées
947363e ciel : l'éclipse est passée, on retire l'annonce
006b46f planétarium : réservation et carte du ciel
```

Nothing is erased: you read the mistake, then its undoing. Wait for Argo CD
to come by, running `kubectl get deployment reservation -n reservation`
again. Here, it took two and a half minutes to go back to two:

```text
NAME          READY   UP-TO-DATE   AVAILABLE   AGE
reservation   2/2     2            2           8m51s
```

## 📚 Exercise 7: remove a file from the repository

The evening show is over, the announcement has no reason to stay. It is in
the cluster, as a ConfigMap:

```bash
kubectl get configmaps -n reservation
```

```text
NAME               DATA   AGE
annonce-soiree     1      8m51s
kube-root-ca.crt   1      8m51s
page-reservation   1      8m51s
```

**Your turn:** remove `reservation/annonce.yaml` from the repository with
`git rm`, make a commit, and push it.

**Predict:** after Argo CD comes by, will the `annonce-soiree` ConfigMap
still be there?

Wait four to five minutes, then read the ConfigMaps again:

```text
NAME               DATA   AGE
annonce-soiree     1      15m
kube-root-ca.crt   1      15m
page-reservation   1      15m
```

**Answer:** it is still there, even with `selfHeal`. The Application is
`OutOfSync`, and the `Resources:` part of `kubectl describe application`
says so:

```text
    Kind:              ConfigMap
    Name:              annonce-soiree
    Namespace:         reservation
    Requires Pruning:  true
    Status:            OutOfSync
```

`Requires Pruning`: the object is no longer in the repository and it would
have to be deleted. Argo CD does not delete on its own what left the
repository, and it is a safety: a file deleted by mistake does not take down
what runs.

**Your turn:** read the `kubectl explain` output of exercise 5 again. Find
the field that allows this deletion, add it to `~/argocd/reservation.yaml`
under `selfHeal: true`, then apply the file.

**Answer:** it is `prune`.

```yaml
    automated:
      enabled: true
      selfHeal: true
      prune: true
```

A few seconds after `kubectl apply -f ~/argocd/reservation.yaml`, the
announcement is gone:

```text
NAME               DATA   AGE
kube-root-ca.crt   1      16m
page-reservation   1      16m
```

And `kubectl get applications -n argocd` shows `reservation` back to
`Synced`.

## 🧹 Cleanup

The `reservation` application does not count for the check: you can leave it
as it is. The challenge is about `ciel`, which you did not touch. To replay
the course from the start, bring everything back to the starting state:

```bash
dsoxlab reset k8s-gitops-corriger-un-ecart
```

## 🎯 The challenge

The `ciel` application no longer matches its repository, and nobody can say
how. Find the gaps, then bring it back to what the statement asks, through
Git and through the settings of its Application. The statement is in
[`challenge/README.md`](challenge/README.md).
