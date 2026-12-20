# Create a multi-node kind cluster

kind creates a Kubernetes cluster on your machine. Each machine of the
cluster, called a **node**, is a Docker container there. The lesson shows how
to create, stop and delete a cluster. This course makes you meet the kind and
kubectl errors it does not show, and the failure of a node.

You work on scratch clusters, `kind`, `essai`, `duo` and `faux`. The challenge
will ask you for another cluster, `atelier`: you will build it on your own, at
the end.

In several exercises, you are asked to **predict** a result before you run the
command. Write your answer down, even in two words, then compare. The gap
between the two is what teaches you something.

Related page: [Create your first Kubernetes cluster](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/fundamentals/first-cluster/).

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run k8s-creer-un-cluster-kind
```

You are now connected to the `k8s-kind.lab` machine. Docker, kind and kubectl
are installed there. The lab installed kind for you: the lesson shows how to do
it while checking its fingerprint. To leave you enough memory, the lab deleted
the clusters of the other labs: no cluster is running. The challenge's
`~/atelier/` directory is empty.

## 📚 Exercise 1: create a cluster without a name or an image

The lesson always gives `--name` and `--image`. You are going to leave both
out.

**Predict** first: without `--name`, what name will kind give the cluster? And
what name will the kubectl context have? The lesson gives you the rule: the
context is `kind-` followed by the cluster name.

Run the command:

```bash
kind create cluster
```

```text title="Excerpt of the output"
Creating cluster "kind" ...
Set kubectl context to "kind-kind"
```

Without `--name`, the cluster is called `kind`, and the context `kind-kind`.
Between these two lines, kind displays its steps. One of them,
`Ensuring node image (kindest/node:v1.37.0)`, names the node image. Without `--image`, kind
takes the image set when the kind binary was built.

List the nodes of this cluster. Each one is a Docker container with the same
name:

```bash
kind get nodes
```

```text
kind-control-plane
```

The exact node image, with its digest, is read in the configuration of this
container:

```bash
docker inspect kind-control-plane --format '{{.Config.Image}}'
```

```text
kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5
```

Keep this line in sight: it is the image of the course, the one of the
challenge. It happens to be right here, but by chance: another kind binary
would have set another image, so another Kubernetes version. Delete this
cluster:

```bash
kind delete cluster
```

```text
Deleting cluster "kind" ...
Deleted nodes: ["kind-control-plane"]
```

Without `--name`, `kind delete cluster` also targets the `kind` cluster, and
deletes it without asking for confirmation.

## 📚 Exercise 2: create a cluster whose name is already taken

Write yourself the command that creates the **`essai`** cluster with the image
you read in exercise 1. You need two options: `--name` for the name, `--image`
for the image. Copy the image from your terminal, digest included.

Once the cluster is created, **predict**: if you run exactly the same command
again, will kind replace `essai` with a fresh cluster, or refuse?

Run it again (up arrow, then Enter):

```text title="End of the output"
ERROR: failed to create cluster: node(s) already exist for a cluster with the name "essai"
```

kind never replaces an existing cluster. To start from scratch, you must first
run `kind delete cluster --name essai`. Keep `essai`: you need it in the next
exercise.

## 📚 Exercise 3: check what survives a stop

The lesson states that a cluster stopped with `docker stop` keeps its objects.
Check it. First create a witness object: a **ConfigMap**, a small object that
stores settings.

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

Note its **uid**: it is the unique identifier Kubernetes gives an object when
it is created. A recreated object would have another uid.

The `essai` cluster has a single node, its control plane. Its container has the
name that `kind get nodes --name essai` displays. Stop it, then start it again:

```bash
docker stop essai-control-plane
docker start essai-control-plane
```

```text
essai-control-plane
essai-control-plane
```

**Predict**: when the cluster answers again, will the witness have the same
uid? Wait for the node to be ready:

```bash
kubectl wait --for=condition=Ready nodes --all --timeout=120s
```

```text
Error from server (Forbidden): nodes is forbidden: User "kubernetes-admin" cannot list resource "nodes" in API group "" at the cluster scope
```

The `Forbidden` refusal is temporary. The API server has just restarted: it
already answers, but it has not loaded yet the rules that say who may do what.
Depending on the moment, you may also see `connection refused`, or `condition
met` straight away. Wait a few seconds and run `kubectl wait` again until you
read `condition met`. Then read the witness again with the same
`kubectl get configmap temoin -o yaml` command, and compare the uid and the
value of `couleur` with your first reading.

Same uid, same value: it is the same object, it was not recreated. The data of
the cluster lives in the node's container, and `docker stop` does not delete
the container.

## 📚 Exercise 4: write a configuration file and read its error

A cluster of several nodes is described in a file. You are going to write
`~/essai/kind-duo.yaml` for one control plane and one **worker**, the node that
runs the applications. Create the directory:

```bash
mkdir -p ~/essai
```

Open the file with an editor, for example `nano ~/essai/kind-duo.yaml`, and
type this skeleton, replacing each `___`:

```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
    image: ___
  - role: ___
    image: ___
```

- Both `image:` lines get the image you read in exercise 1, digest included.
- The second `role:` is the one of a worker. Write it **wrong on purpose**,
  with a capital letter: `Worker`.

**Predict**: with this mistake, will kind create the control plane and then
fail on the worker, or refuse before creating anything?

```bash
kind create cluster --name duo --config ~/essai/kind-duo.yaml
kind get clusters
```

```text
ERROR: failed to create cluster: invalid configuration for node 1: "Worker" is not a valid node role
essai
```

kind reads the file before creating anything: no `duo` cluster exists. It
names the faulty node by its position in the list, counting from 0: node 1 is
the second one.

Open the file in the editor again and fix the mistake. Check both roles:

```bash
grep role ~/essai/kind-duo.yaml
```

```text
  - role: control-plane
  - role: worker
```

## 📚 Exercise 5: put the image in the file

Your file gives the image of each node with `image:`. So you no longer need
`--image`. Run the creation of `duo` again (up arrow, until the
`kind create cluster --name duo ...` command):

```text title="Excerpt of the output"
Creating cluster "duo" ...
Set kubectl context to "kind-duo"
```

Among the steps, `Joining worker nodes` attaches the worker to the control plane. List
the nodes of the `duo` cluster with the command of exercise 1, adding the
cluster name:

```bash
kind get nodes --name duo
```

```text
duo-control-plane
duo-worker
```

What if the image is given twice, in the file **and** with `--image`? You are
going to check it with a file that names an image that does not exist. Start
from a copy:

```bash
cp ~/essai/kind-duo.yaml ~/essai/kind-faux.yaml
```

In the editor, change `kind-faux.yaml`:

- delete the two lines of the worker, to keep only the control plane;
- replace its image with `kindest/node:v0.0.0-image-qui-n-existe-pas`.

**Predict**: if you create the `faux` cluster with this file **and** the
`--image` option of exercise 2, which image does its node start on? Or does the
creation fail?

Write the command: `--name faux`, `--config` pointing to this file, and
`--image` with the image of the course. Then read the node image:

```bash
docker inspect faux-control-plane --format '{{.Config.Image}}'
```

```text
kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5
```

The `faux` cluster started on the `--image` image: the one in the file was
never downloaded. `--image` wins, for every node. Both ways are therefore
valid: the image in the command, or node by node in the file. Delete `faux`,
then go back to `duo`:

```bash
kind delete cluster --name faux
kubectl config use-context kind-duo
```

```text
Deleting cluster "faux" ...
Deleted nodes: ["faux-control-plane"]
Switched to context "kind-duo".
```

## 📚 Exercise 6: watch a worker go down

Simulate a machine failure: **stop the container of the `duo` worker**. You
read its name in exercise 5, and the command in exercise 3.

**Predict**: right after the stop, which `STATUS` does `kubectl get nodes`
show for this worker? And one minute later? Look right away, then wait one
minute and look again:

```bash
kubectl get nodes
```

```text title="After one minute"
NAME                STATUS     ROLES           AGE   VERSION
duo-control-plane   Ready      control-plane   92s   v1.37.0
duo-worker          NotReady   <none>          82s   v1.37.0
```

Right after the stop, the worker is still `Ready`: the control plane does not
know yet that it went down. It turns `NotReady` after about one minute. Read
why, in the `Conditions` section of the node description:

```bash
kubectl describe node duo-worker
```

```text title="Excerpt of the output, Conditions section"
Conditions:
  Type             Status    LastHeartbeatTime                 LastTransitionTime                Reason              Message
  ----             ------    -----------------                 ------------------                ------              -------
  MemoryPressure   Unknown   Sun, 20 Dec 2026 16:01:02 +0000   Sun, 20 Dec 2026 16:02:00 +0000   NodeStatusUnknown   Kubelet stopped posting node status.
  DiskPressure     Unknown   Sun, 20 Dec 2026 16:01:02 +0000   Sun, 20 Dec 2026 16:02:00 +0000   NodeStatusUnknown   Kubelet stopped posting node status.
  PIDPressure      Unknown   Sun, 20 Dec 2026 16:01:02 +0000   Sun, 20 Dec 2026 16:02:00 +0000   NodeStatusUnknown   Kubelet stopped posting node status.
  Ready            Unknown   Sun, 20 Dec 2026 16:01:02 +0000   Sun, 20 Dec 2026 16:02:00 +0000   NodeStatusUnknown   Kubelet stopped posting node status.
```

The **kubelet** is the program that runs on each node and reports to the
control plane. Compare the two time columns: its last message
(`LastHeartbeatTime`) and the switch to `Unknown` (`LastTransitionTime`) are
about one minute apart. With no news during that delay, the control plane set every
condition to `Unknown`. It does not know what happened to the node: it only
knows the node no longer answers.

Start the worker again, then wait for it to be ready:

```bash
docker start duo-worker
kubectl wait --for=condition=Ready node/duo-worker --timeout=120s
```

```text
duo-worker
node/duo-worker condition met
```

## 📚 Exercise 7: delete the cluster you are working on

The active context is `kind-duo`. Check it, then delete this cluster:

```bash
kubectl config current-context
kind delete cluster --name duo
```

```text
kind-duo
Deleting cluster "duo" ...
Deleted nodes: ["duo-control-plane" "duo-worker"]
```

The `essai` cluster is still running. **Predict**: what will
`kubectl get nodes` answer now? The nodes of `essai`, an error, or something
else?

```bash
kubectl config current-context
kubectl get nodes
```

```text title="Excerpt of the output"
error: current-context is not set
The connection to the server localhost:8080 was refused - did you specify the right host or port?
```

kind removed the `kind-duo` context with the cluster. kubectl has no active
context any more, and it falls back to a default address, `localhost:8080`,
where nothing listens. Several `memcache.go` lines come before this message:
they say the same thing. A message that names `localhost:8080` therefore
points to a kubectl without an active context, even if your clusters are
running.

List the contexts that remain:

```bash
kubectl config get-contexts
```

```text
CURRENT   NAME         CLUSTER      AUTHINFO     NAMESPACE
          kind-essai   kind-essai   kind-essai
```

No star in the `CURRENT` column: no context is active. Activate the one of
`essai` by completing the command, then read the witness again:

```text
kubectl config use-context ___
kubectl get configmap temoin
```

```text
Switched to context "kind-essai".
NAME     DATA   AGE
temoin   1      2m40s
```

kubectl finds `essai` and its witness again.

## 🧹 Clean up

First delete what you created during the exercises: the `essai` cluster and
the `~/essai` directory.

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

Then leave the machine and reset the lab. `dsoxlab reset` replays the lab's
clean-up then its preparation: you get back exactly the starting state of the
challenge. It asks you to confirm: answer `y`.

```bash
exit
dsoxlab reset k8s-creer-un-cluster-kind
dsoxlab check k8s-creer-un-cluster-kind
```

```text
╭─ Result: k8s-creer-un-cluster-kind ─╮
│  0 / 100 pts                        │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests    │
╰─────────────────────────────────────╯
```

0 out of 4: that is the expected result. The challenge is waiting for you, untouched.

## 🎯 The challenge

Your turn, on your own this time: create the `atelier` cluster, described in
its own file, with one control plane and two workers.

```bash
dsoxlab run k8s-creer-un-cluster-kind
dsoxlab challenge k8s-creer-un-cluster-kind
```
