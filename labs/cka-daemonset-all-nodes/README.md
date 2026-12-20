# An agent on every node, including the control plane

The lesson shows a DaemonSet that places one Pod on every node. Agents run
this way (monitoring, logs, networking) often touch the node itself. This
course adds cases the lesson does not show: a port opened on every node with
`hostPort`, two DaemonSets fighting over that port, an agent that shares the
node's network without losing the cluster's DNS, and draining a node that
carries DaemonSet Pods.

You work in a scratch namespace, `essai-ds`, with two scratch DaemonSets,
`sentinelle` and `doublon` ("sentinel" and "duplicate"), and a Pod
`sonde-hote` ("host probe"). The challenge is about other objects: you will
do it on your own, at the end.

Related page: [DaemonSets](https://www.stephane-robert.info/en/docs/conteneurs/orchestrateurs/kubernetes/daemonsets/).

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run cka-daemonset-all-nodes
```

You are now connected to `k8s-cp.lab`, the node that runs the kubeadm cluster
(the control plane). Your kubectl already targets it. The cluster has two
nodes: `k8s-cp.lab` and the worker `k8s-w1.lab`.

In this course, you write the manifests in files, with the editor of your
choice (`nano` or `vim`), then apply them with `kubectl apply -f`.

## 🔌 Exercise 1: a port opened on every node

With `hostPort`, a container port also opens on the address of the node that
carries the Pod. Create the scratch namespace:

```bash
kubectl create namespace essai-ds
```

Write this DaemonSet in `sentinelle.yaml`. Its agent answers its Pod name on
port 9376, published on port 19376 of the node:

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

Apply it, wait for the rollout to finish, then look at where the Pods are:

```bash
kubectl apply -n essai-ds -f sentinelle.yaml
kubectl rollout status daemonset/sentinelle -n essai-ds --timeout=120s
kubectl get pods -n essai-ds -o wide
```

```text
NAME               READY   STATUS    RESTARTS   AGE   IP             NODE         NOMINATED NODE   READINESS GATES
sentinelle-qkcwc   1/1     Running   0          1s    10.244.38.68   k8s-w1.lab   <none>           <none>
```

A single Pod, on `k8s-w1.lab`. Note the address of each node, in the
`INTERNAL-IP` column:

```bash
kubectl get nodes -o wide
```

```text
NAME         STATUS   ROLES           AGE   VERSION   INTERNAL-IP   ...
k8s-cp.lab   Ready    control-plane   69m   v1.37.4   10.10.50.11   ...
k8s-w1.lab   Ready    <none>          67m   v1.37.4   10.10.50.12   ...
```

Call port 19376 of the worker:

```bash
curl -s -m 3 http://10.10.50.12:19376
```

```text
sentinelle-qkcwc
```

**Your turn:** predict what the control plane answers, then check with `curl`
on its address.

**Answer:** nothing. `curl` prints nothing, and `echo $?` gives `7`:
connection refused. The control plane has no `sentinelle` Pod. It carries a
taint that keeps away the Pods that do not tolerate it, DaemonSet Pods
included. That is exactly what the challenge is about.

## ⚔️ Exercise 2: two DaemonSets want the same port

**Your turn:** create `doublon.yaml`, a second DaemonSet identical to
`sentinelle`, which also asks for port 19376 of the node. Copy the file, then
replace `sentinelle` with `doublon` in the three places where it appears: the
name, the selector and the template label.

```bash
cp sentinelle.yaml doublon.yaml
```

Before applying it, predict: what state will its Pod be in?

```bash
kubectl apply -n essai-ds -f doublon.yaml
kubectl get pods -n essai-ds -l app=doublon
```

**Answer:** it stays `Pending`:

```text
NAME            READY   STATUS    RESTARTS   AGE
doublon-p8gbn   0/1     Pending   0          10s
```

**Your turn:** find the reason given by the scheduler. It is in the events of
the Pod, at the bottom of the `kubectl describe` output.

**Answer:**

```bash
kubectl describe pod -n essai-ds -l app=doublon
```

```text
Events:
  Type     Reason            Age   From               Message
  ----     ------            ----  ----               -------
  Warning  FailedScheduling  10s   default-scheduler  0/2 nodes are available: 1 node(s) didn't have free ports for the requested pod ports, 1 node(s) didn't satisfy plugin(s) [NodeAffinity]. preemption: 0/2 nodes are available: 1 No preemption victims found for incoming pod, 1 Preemption is not helpful for scheduling.
```

Two reasons, one per node. On the worker, port 19376 is already taken by
`sentinelle` (`didn't have free ports`). The other node is refused by
`NodeAffinity`: each DaemonSet Pod is bound to one specific node, and cannot
go anywhere else. Two agents that publish the same `hostPort` therefore
cannot share a node. Delete `doublon`:

```bash
kubectl delete daemonset doublon -n essai-ds
```

## 🏠 Exercise 3: share the node's network without losing the cluster's DNS

A network agent often runs with `hostNetwork`. Write this Pod in
`sonde-hote.yaml`:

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

Apply it and wait until it is ready:

```bash
kubectl apply -n essai-ds -f sonde-hote.yaml
kubectl wait --for=condition=Ready pod/sonde-hote -n essai-ds --timeout=120s
```

**Your turn:** from this Pod, does the name of the `kubernetes` Service
resolve? Predict, then check:

```bash
kubectl exec sonde-hote -n essai-ds -- nslookup -timeout=3 kubernetes.default.svc.cluster.local
```

**Answer:** no.

```text
;; connection timed out; no servers could be reached

command terminated with exit code 1
```

With `hostNetwork`, the default DNS policy (`ClusterFirst`) gives the Pod the
node's DNS, which does not know the cluster names. The policy that keeps the
cluster DNS is called `ClusterFirstWithHostNet`.

**Your turn:** add the `dnsPolicy` field with this value to `sonde-hote.yaml`,
at the same level as `hostNetwork`. Predict: does `kubectl apply` update the
Pod?

**Answer:** no, the API refuses:

```text
The Pod "sonde-hote" is invalid: spec: Forbidden: pod updates may not change fields other than `spec.containers[*].image`, ...
```

Most fields of a Pod no longer change after it is created. Delete the Pod,
apply the file, wait until it is ready, then run `nslookup` again.

**Answer:**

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

The name resolves. An agent with `hostNetwork` that must reach Services by
name needs this policy.

## 🚧 Exercise 4: drain a node that carries DaemonSet Pods

`kubectl drain` empties a node before maintenance. With `--dry-run=server`,
the API checks everything, but nothing is moved.

**Your turn:** the worker carries `sentinelle` and `sonde-hote`. Predict: does
the drain go through? Check:

```bash
kubectl drain k8s-w1.lab --dry-run=server
```

**Answer:** no, two blockers:

```text
node/k8s-w1.lab cordoned (server dry run)
error: unable to drain node "k8s-w1.lab" due to error: [cannot delete DaemonSet-managed Pods (use --ignore-daemonsets to ignore): calico-system/calico-node-wxskl, calico-system/csi-node-driver-j5zd7, essai-ds/sentinelle-qkcwc, kube-system/kube-proxy-m8hb4, cannot delete Pods that declare no controller (use --force to override): essai-ds/sonde-hote], continuing command...
There are pending nodes to be drained:
 k8s-w1.lab
cannot delete DaemonSet-managed Pods (use --ignore-daemonsets to ignore): calico-system/calico-node-wxskl, calico-system/csi-node-driver-j5zd7, essai-ds/sentinelle-qkcwc, kube-system/kube-proxy-m8hb4
cannot delete Pods that declare no controller (use --force to override): essai-ds/sonde-hote
```

DaemonSet Pods cannot be evicted: the DaemonSet would recreate them at once
on the same node. And `sonde-hote`, created without a controller, would be
lost for good.

**Your turn:** remove both blockers. The message gives the option for the
DaemonSet Pods. For `sonde-hote`, do not force: delete it yourself, then run
the dry-run drain again.

**Answer:**

```bash
kubectl delete pod sonde-hote -n essai-ds
kubectl drain k8s-w1.lab --dry-run=server --ignore-daemonsets
```

```text
node/k8s-w1.lab cordoned (server dry run)
Warning: ignoring DaemonSet-managed Pods: calico-system/calico-node-wxskl, calico-system/csi-node-driver-j5zd7, essai-ds/sentinelle-qkcwc, kube-system/kube-proxy-m8hb4
node/k8s-w1.lab drained (server dry run)
```

The drain goes through: the DaemonSet Pods stay on the node, and nothing else
is left to evict. The node has not moved, since everything was a dry run:

```bash
kubectl get nodes
```

```text
NAME         STATUS   ROLES           AGE   VERSION
k8s-cp.lab   Ready    control-plane   71m   v1.37.4
k8s-w1.lab   Ready    <none>          68m   v1.37.4
```

## 🧹 Clean-up

Delete the scratch namespace:

```bash
kubectl delete namespace essai-ds
```

```text
namespace "essai-ds" deleted
```

Then leave the machine and reset the lab. `dsoxlab reset` replays the lab's
clean-up then its preparation: you get back exactly the starting state of the
challenge. It asks you to confirm: answer `y`.

```bash
exit
dsoxlab reset cka-daemonset-all-nodes
dsoxlab check cka-daemonset-all-nodes
```

```text
╭─ Result: cka-daemonset-all-nodes ─╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests  │
╰───────────────────────────────────╯
```

0 out of 5: that is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: an agent on every node, the control plane
included, without removing its taint.

```bash
dsoxlab run cka-daemonset-all-nodes
dsoxlab challenge cka-daemonset-all-nodes
```
