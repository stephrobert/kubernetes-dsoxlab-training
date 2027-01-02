# Analyse a Dockerfile before building the image

The lesson shows how `trivy config` reads a Dockerfile and says, finding by
finding, what to fix. This course adds what you need to use it day to day:
analyse a Kubernetes manifest with the same tool, keep only the serious
findings, make a CI pipeline fail through the exit code, and set a finding
aside in a visible way.

You work in the `~/essai-recette` folder, with a Python recipe and a Pod
manifest. The challenge targets another Dockerfile: you will do it on your
own, at the end.

Related page: [Secure the supply chain](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/kubernetes/securiser/supply-chain-security/) (in French).

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run cks-dockerfile-static-analysis
```

You are now logged into `k8s-cp.lab`, the node that drives the kubeadm cluster
(the control plane). `trivy` is installed on it. Check its version:

```bash
trivy --version
```

```text
Version: 0.74.0
```

The outputs in this course come from this version.

Create the test folder:

```bash
mkdir -p ~/essai-recette
```

Open the Dockerfile in an editor, for example `nano ~/essai-recette/Dockerfile`,
and write this recipe:

```dockerfile
FROM python:3.13
RUN pip install flask
COPY app.py /app.py
CMD python /app.py
```

Save, then open `~/essai-recette/pod.yaml` the same way and write this
privileged Pod manifest:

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

## 📄 Exercise 1: the same analysis, on a Kubernetes manifest

`trivy config` does not only read Dockerfiles: it also recognises Kubernetes
manifests, and analyses them with its own rules. Run it on the folder:

```bash
trivy config --quiet ~/essai-recette
```

The output is long. It starts with a summary table, then details each file.
Here is how it begins:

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

Scroll down to the `pod.yaml (kubernetes)` part. It reports
`Failures: 17 (UNKNOWN: 0, LOW: 11, MEDIUM: 3, HIGH: 3, CRITICAL: 0)`, then
each finding with the manifest lines it points at.

Two files, two families of findings. Those of the Dockerfile start with
`DS-`, those of the manifest with `KSV-`. The Pod piles up 17: no non-root
user, no resource limits, privileged container… A single tool thus covers the
recipe of the image and the way it will be started.

## 🎯 Exercise 2: keep only the serious ones

17 findings at once drown what matters. `--severity` filters by severity:

```bash
trivy config --quiet --severity HIGH,CRITICAL ~/essai-recette
```

In the output, pick out the finding lines:

```text
DS-0002 (HIGH): Specify at least 1 USER command in Dockerfile with non-root user as argument
KSV-0014 (HIGH): Container 'app' of Pod 'recette' should set 'securityContext.readOnlyRootFilesystem' to true
KSV-0017 (HIGH): Container 'app' of Pod 'recette' should set 'securityContext.privileged' to false
KSV-0118 (HIGH): pod recette in default namespace is using the default security context, which allows root privileges
```

One high finding is left on the Dockerfile (no non-root `USER`) and three on
the manifest, including the privileged container. The summary table says so
too: 1 for the Dockerfile, 3 for `pod.yaml`. That is where to start. Note the
ID of the Dockerfile finding, `DS-0002`: you will use it again in exercise 4.

## 🚦 Exercise 3: make a CI pipeline fail

By default, `trivy config` exits with 0 even when it finds something: it
informs, it blocks nothing. `--exit-code 1` makes it exit with 1 as soon as a
finding of the requested level remains. Try the "critical" threshold first:

```bash
trivy config --quiet --severity CRITICAL --exit-code 1 ~/essai-recette
```

The summary table shows 0 for both files. Read the exit code of the command:

```bash
echo $?
```

```text
0
```

Do it again with the "high" threshold:

```bash
trivy config --quiet --severity HIGH --exit-code 1 ~/essai-recette
```

```bash
echo $?
```

```text
1
```

No critical finding, so code 0. At least one high finding, so code 1: a CI
pipeline that runs this command stops there. Each team picks its threshold,
and raises it as the fixes come in.

## 🙈 Exercise 4: set a finding aside, and say so

A finding you accept goes into a `.trivyignore` file, one ID per line, rather
than lowering the threshold for everyone. Set aside `DS-0002`, noted in
exercise 2. Move into the folder:

```bash
cd ~/essai-recette
```

Open `.trivyignore` in your editor (`nano .trivyignore`) and write a single
line in it:

```text
DS-0002
```

Run the analysis again on the current folder:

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

The Dockerfile drops to 0: `DS-0002` no longer shows up. Watch out: trivy
reads `.trivyignore` from the **current directory**, not from the analysed
folder. Go back to your home folder and run the same analysis:

```bash
cd ~
trivy config --quiet --severity HIGH,CRITICAL ~/essai-recette
```

The table shows 1 for the Dockerfile again, and `DS-0002` is back. The file
stays in the repository, next to the Dockerfile: anyone who reads it sees what
was set aside. Setting a finding aside is not fixing it, and it is not what
the challenge asks.

## 🧹 Clean-up

Delete the test folder:

```bash
rm -rf ~/essai-recette
```

The command prints nothing.

Then leave the machine and reset the lab. `dsoxlab reset` replays the lab's
clean-up then its preparation: you get back exactly the starting state of the
challenge. It asks you to confirm: answer `y`.

```bash
exit
dsoxlab reset cks-dockerfile-static-analysis
dsoxlab check cks-dockerfile-static-analysis
```

```text
╭─ Result: cks-dockerfile-static-analysis ─╮
│  0 / 100 pts                             │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests         │
╰──────────────────────────────────────────╯
```

0 out of 5: that is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: a Node Dockerfile the analysis holds five
findings against, to fix them all without changing what the image does.

```bash
dsoxlab run cks-dockerfile-static-analysis
dsoxlab challenge cks-dockerfile-static-analysis
```
