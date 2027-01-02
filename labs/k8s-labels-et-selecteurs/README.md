# Label and select Pods

In the lesson, you set and removed labels on Pods, compared the `=`, `!=`,
`in`, `notin` and `!key` selectors, wrote a lasting label into the Pod
template with `kubectl patch`, and saw that an annotation cannot be filtered.
This course has you redo these moves on **Deployments**, working out part of
the commands yourself. It adds three things the lesson does not show:

- checking a delete by selector with a dry run, before a negation takes one
  object too many;
- the Pod template label you cannot change: the one the Deployment's selector
  reads;
- reading an object's labels and annotations with `--list`.

You work in a scratch namespace, `essai-labels`, with three Deployments,
`panier`, `stock` and `journal`. The challenge will ask you for the same kind
of work on other objects: you will do it on your own, at the end.

Related page: [Kubernetes labels and annotations: kubectl label and annotate](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/kubectl-label-and-annotate/).

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run k8s-labels-et-selecteurs
```

You are now connected to the `k8s-kind.lab` machine. The kind cluster
`boutique` runs there, and your kubectl already targets it.

Create the scratch namespace and its three Deployments. These commands set the
stage, they are not the exercise:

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

## 📚 Exercise 1: label several Deployments at once

In the lesson, `-l app=web` picked the Pods of a single application. Here, you
want to set `equipe=ventes` on `panier` **and** `stock` with a single command.
The `in` selector picks the objects whose value is part of a list:

```bash
kubectl label deployments -n essai-labels -l "app in (panier,stock)" equipe=ventes
```

```text
deployment.apps/panier labeled
deployment.apps/stock labeled
```

Two lines: one object touched per line. `journal` is not in the list, it got
nothing.

Your turn: set `equipe=exploitation` on `journal`. You know the object's name,
so you do not need a selector. Then list the three Deployments with an
`EQUIPE` column: the lesson gives the option that turns a label into a column.

Answer:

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

The `READY` column may still show `0/2`: the Pods are starting. The labels are
already set.

## 📚 Exercise 2: check a delete by selector with a dry run

First remove the `equipe` label from `journal`. The lesson shows the move: a
dash right after the key.

Answer:

```bash
kubectl label deployment journal -n essai-labels equipe-
```

```text
deployment.apps/journal unlabeled
```

Now imagine you are asked to delete the Deployments of teams other than
`ventes`. A colleague suggests `-l "equipe!=ventes"`. Before running anything,
**predict**: which Deployment would this command delete?

Do not run it as is. The `--dry-run=server` option has the cluster check the
request and shows what would be deleted, without deleting anything:

```bash
kubectl delete deployments -n essai-labels -l "equipe!=ventes" --dry-run=server
```

```text
deployment.apps "journal" deleted from essai-labels namespace (server dry run)
```

`journal` would be deleted, although it belongs to no team. A negation also
keeps the objects that do not have the key at all.

Fix the selector so that it only targets the Deployments that **have** an
`equipe` key, with a value other than `ventes`. The lesson gives the form: two
conditions separated by a comma. Run the dry run again.

Answer:

```bash
kubectl delete deployments -n essai-labels -l "equipe,equipe!=ventes" --dry-run=server
```

```text
No resources found
```

No object: that is right, no Deployment has a team other than `ventes` any
more.

One last check, before running: does `"equipe notin (ventes)"` return
`journal`? And `'!equipe'`? Run both with `kubectl get deployments`. The
second one goes in single quotes: inside double quotes, an interactive bash
takes `!equipe` as a history recall, answers
`bash: !equipe: event not found` and runs nothing.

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

Both return `journal`. `notin` behaves like `!=`: it keeps the objects without
the key. `!equipe` picks **only** the objects without the key.

## 📚 Exercise 3: the template label you cannot change

Do the Pods of `stock` carry `equipe=ventes`? Predict, then look:

```bash
kubectl get pods -n essai-labels -l app=stock --show-labels
```

```text
NAME                     READY   STATUS    RESTARTS   AGE   LABELS
stock-565d974c88-968vm   1/1     Running   0          2s    app=stock,pod-template-hash=565d974c88
stock-565d974c88-kxs22   1/1     Running   0          2s    app=stock,pod-template-hash=565d974c88
```

No. `kubectl describe` shows the two places where a Deployment keeps labels,
without writing any jsonpath:

```bash
kubectl describe deployment stock -n essai-labels
```

```text title="Excerpt of the output"
Labels:                 app=stock
                        equipe=ventes
Selector:               app=stock
Pod Template:
  Labels:  app=stock
```

`Labels` are those of the Deployment itself. `Pod Template` / `Labels` are
those every new Pod gets. `Selector` says how the Deployment finds its Pods.

Add `niveau=critique` to the Pod template of `stock`. Complete the command:
replace `____` with the Pod template field, the same as in the lesson.

```bash
kubectl patch deployment stock -n essai-labels -p '{"spec":{"____":{"metadata":{"labels":{"niveau":"critique"}}}}}'
```

Answer: `template`. Then wait for the Pods to be replaced, and look them up by
this label:

```bash
kubectl patch deployment stock -n essai-labels -p '{"spec":{"template":{"metadata":{"labels":{"niveau":"critique"}}}}}'
kubectl rollout status deployment/stock -n essai-labels --timeout=120s
kubectl get pods -n essai-labels -l niveau=critique
```

```text title="Excerpt of the output"
deployment.apps/stock patched
deployment "stock" successfully rolled out
NAME                    READY   STATUS    RESTARTS   AGE
stock-6bb545dd4-jwzzf   1/1     Running   0          1s
stock-6bb545dd4-xs57j   1/1     Running   0          2s
```

The Pod names changed: changing the template replaces the Pods.

Here is the case the lesson does not show. Take the same command, but this time
change the value of `app` in the template: `app` set to `entrepot` instead of
`niveau` set to `critique`. Run it and read the error.

Answer:

```bash
kubectl patch deployment stock -n essai-labels -p '{"spec":{"template":{"metadata":{"labels":{"app":"entrepot"}}}}}'
```

```text
The Deployment "stock" is invalid: spec.template.metadata.labels: Invalid value: {"app":"entrepot","niveau":"critique"}: `selector` does not match template `labels`
```

The cluster refuses. The selector of `stock` is `app=stock`: a Pod created
with `app=entrepot` would no longer be found by its own Deployment. You can
**add** labels to the template, not change the ones the selector reads.

## 📚 Exercise 4: annotate by selector and read back with `--list`

With a single command, annotate the Deployments of the `ventes` team with a
`revue` annotation set to `à relire avant la mise en production` (to be
reviewed before going to production). Start from the command of exercise 1:
change the verb, the selector and the `key=value` pair. The value contains
spaces, put it in quotes.

Answer:

```bash
kubectl annotate deployments -n essai-labels -l equipe=ventes revue="à relire avant la mise en production"
```

```text
deployment.apps/panier annotated
deployment.apps/stock annotated
```

The `kubectl get` table does not show annotations. They appear in
`kubectl get -o yaml`, under `metadata.annotations`, among everything else.
The `--list` option of `kubectl annotate` shows them alone, for one object,
one per line:

```bash
kubectl annotate deployment panier -n essai-labels --list
```

```text
revue=à relire avant la mise en production
deployment.kubernetes.io/revision=1
```

The second line was set by the Deployment controller, not by you.
`kubectl label` has the same option: show the labels of `panier` the same way.

Answer:

```bash
kubectl label deployment panier -n essai-labels --list
```

```text
app=panier
equipe=ventes
```

Last question: can you pick Deployments by the `revue` annotation? Try with
`-l revue`.

```bash
kubectl get deployments -n essai-labels -l revue
```

```text
No resources found in essai-labels namespace.
```

Nothing: a selector only reads labels, never annotations.

## 🧹 Clean-up

First delete what you created during the exercises: the scratch namespace,
with its three Deployments.

```bash
kubectl delete namespace essai-labels
```

```text
namespace "essai-labels" deleted
```

Then leave the machine and reset the lab. `dsoxlab reset` replays the lab's
clean-up then its preparation: you get back exactly the starting state of the
challenge. It asks you to confirm: answer `y`.

```bash
exit
dsoxlab reset k8s-labels-et-selecteurs
dsoxlab check k8s-labels-et-selecteurs
```

```text title="Excerpt of the output"
╭─ Result: k8s-labels-et-selecteurs ─╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests   │
╰────────────────────────────────────╯
```

0 out of 4: that is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: label an application's Pods for good,
document its Deployment, and write a selector with a negation.

```bash
dsoxlab run k8s-labels-et-selecteurs
dsoxlab challenge k8s-labels-et-selecteurs
```
