# Atteindre une application depuis la machine

Une application qui tourne dans le cluster n'est pas joignable directement
depuis votre machine : les adresses des Pods et des Services n'existent qu'à
l'intérieur du cluster. Pour l'essayer quand même, kubectl ouvre des
**tunnels** : `kubectl port-forward` relie un port de votre machine à un Pod ou
à un Service, et `kubectl proxy` ouvre un accès à l'API du cluster. La leçon
montre ces trois commandes quand tout marche. Ce cours vous fait lire leurs
messages quand quelque chose cloche : un Service au mauvais port cible, un
port local déjà pris, un Service sans Pod.

Vous travaillez dans un namespace d'essai, `essai-acces`, avec une application
`miroir`. Le challenge vous demandera le même travail sur une autre
application : vous le ferez seul, à la fin.

Page associée : [kubectl expose, port-forward et proxy](https://www.stephane-robert.info/docs/conteneurs/orchestrateurs/outils/kubectl-expose-port-forward-proxy/).

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run k8s-atteindre-une-application
```

Vous êtes maintenant connecté à la machine `k8s-kind.lab`. Le cluster kind
`boutique` y tourne, et votre kubectl le vise déjà.

Les sorties de ce cours viennent de kind 0.33.0 et de Kubernetes 1.37.0.
Les noms de Pods et les adresses changent d'un cluster à l'autre : les vôtres
seront différents.

## 📚 Exercice 1 : une application sans Service

Créez le namespace d'essai :

```bash
kubectl create namespace essai-acces
```

```text
namespace/essai-acces created
```

Créez l'application `miroir` : deux Pods agnhost, un petit serveur de test,
qui écoutent sur le port 9090. Sur le chemin `/hostname`, chaque Pod répond
son propre nom.

```bash
kubectl create deployment miroir \
  --image=registry.k8s.io/e2e-test-images/agnhost:2.61@sha256:101f3357d1ad890c3090e78ea6c6a47dc5137cbe19836796e13d5dcb2b84d2e6 \
  --replicas=2 -n essai-acces -- /agnhost netexec --http-port=9090
```

```text
deployment.apps/miroir created
```

Attendez que les deux Pods soient prêts :

```bash
kubectl rollout status deployment/miroir -n essai-acces --timeout=180s
```

```text
Waiting for deployment "miroir" rollout to finish: 0 out of 2 new replicas have been updated...
Waiting for deployment "miroir" rollout to finish: 0 of 2 updated replicas are available...
Waiting for deployment "miroir" rollout to finish: 1 of 2 updated replicas are available...
deployment "miroir" successfully rolled out
```

Listez-les :

```bash
kubectl get pods -n essai-acces
```

```text
NAME                      READY   STATUS    RESTARTS   AGE
miroir-78b9b787d7-5nhhb   1/1     Running   0          1s
miroir-78b9b787d7-k6pdc   1/1     Running   0          1s
```

## 📚 Exercice 2 : un tunnel vers un Service au mauvais port

`kubectl expose` choisit des valeurs sans vous le dire. `--dry-run=client -o
yaml` montre le manifeste qu'il écrirait, sans rien créer :

```bash
kubectl expose deployment miroir --port=80 -n essai-acces --dry-run=client -o yaml
```

```text title="Extrait de la sortie"
spec:
  ports:
  - port: 80
    protocol: TCP
    targetPort: 80
  selector:
    app: miroir
```

Sans `--target-port`, il reprend la valeur de `--port` : `targetPort: 80`. Or
les Pods écoutent sur 9090. Créez ce Service fautif pour de bon :

```bash
kubectl expose deployment miroir --port=80 -n essai-acces
```

```text
service/miroir exposed
```

Regardez ce qu'il a trouvé :

```bash
kubectl get endpointslices -n essai-acces -l kubernetes.io/service-name=miroir
```

```text
NAME           ADDRESSTYPE   PORTS   ENDPOINTS                 AGE
miroir-gbl4p   IPv4          80      10.244.0.31,10.244.0.32   2s
```

Les deux Pods sont là : le sélecteur est bon. La colonne `PORTS` dit `80`, le
port où le Service enverra les requêtes.

Ouvrez maintenant un tunnel vers ce Service. `kubectl port-forward` tourne tant
que la commande tourne : lancez-le en arrière-plan avec le `&` final, et
envoyez ses messages dans un journal pour qu'ils ne se mêlent pas à votre
terminal. Les ports se lisent « local, puis distant » : `19090:80` relie le
port 19090 de la machine au port 80 du Service.

```bash
kubectl port-forward service/miroir 19090:80 -n essai-acces > /tmp/tunnel-faux.log 2>&1 &
```

Le shell affiche le numéro de la tâche entre crochets, `[1]`, puis rend la
main. Laissez au tunnel deux secondes pour s'ouvrir :

```bash
sleep 2
```

Interrogez l'application par le tunnel. `-s` retire la barre de progression,
`-m 3` abandonne au bout de 3 secondes :

```bash
curl -s -m 3 http://127.0.0.1:19090/hostname
```

Rien ne s'affiche. Lisez le code de retour de `curl` :

```bash
echo $?
```

```text
52
```

Le code 52 veut dire : la connexion s'est ouverte, puis fermée sans réponse.
Le journal du tunnel dit pourquoi :

```bash
cat /tmp/tunnel-faux.log
```

```text
Forwarding from 127.0.0.1:19090 -> 80
Forwarding from [::1]:19090 -> 80
Handling connection for 19090
E0102 16:59:07.705635   34861 portforward.go:549] "An error occurred forwarding" err="error forwarding port 80 to pod 0d8fdbfb938d47d81bedf6400795577094d92ba89ca2dbf3681410335f8439f1, uid : failed to execute portforward in network namespace \"/var/run/netns/cni-71fae7ca-b90a-e737-7aba-1f6033e87910\": failed to connect to localhost:80 inside namespace \"0d8fdbfb938d47d81bedf6400795577094d92ba89ca2dbf3681410335f8439f1\", IPv4: dial tcp4 127.0.0.1:80: connect: connection refused IPv6 dial tcp6 [::1]:80: connect: connection refused " localPort=19090 remotePort=80
error: lost connection to pod
```

Lisez la longue ligne d'erreur : `failed to connect to localhost:80 inside
namespace ... connection refused`. Le tunnel est arrivé dans le Pod, sur le
port 80, et rien n'y écoute. La dernière ligne, `lost connection to pod`, dit
que le tunnel s'est arrêté de lui-même. Le shell vous le signale aussi, à
l'invite suivante, par une ligne qui commence par `[1]+  Exit 1`.

Supprimez le Service fautif :

```bash
kubectl delete service miroir -n essai-acces
```

```text
service "miroir" deleted from essai-acces namespace
```

Recréez-le avec le bon port cible :

```bash
kubectl expose deployment miroir --port=80 --target-port=9090 -n essai-acces
```

```text
service/miroir exposed
```

Regardez de nouveau ses endpoints :

```bash
kubectl get endpointslices -n essai-acces -l kubernetes.io/service-name=miroir
```

```text
NAME           ADDRESSTYPE   PORTS   ENDPOINTS                 AGE
miroir-g8hvc   IPv4          9090    10.244.0.31,10.244.0.32   2s
```

La colonne `PORTS` dit maintenant `9090`, le port où les Pods écoutent.

## 📚 Exercice 3 : un tunnel vers le Service ne répartit pas

Ouvrez un tunnel vers le Service corrigé, sur le port local 19091 :

```bash
kubectl port-forward service/miroir 19091:80 -n essai-acces > /tmp/tunnel-svc.log 2>&1 &
```

```bash
sleep 2
```

Envoyez une requête. `-w '\n'` ajoute le retour à la ligne que la réponse n'a
pas :

```bash
curl -s -w '\n' http://127.0.0.1:19091/hostname
```

```text
miroir-78b9b787d7-5nhhb
```

Rappelez la même commande avec la flèche du haut, et relancez-la trois fois.
La réponse ne change pas :

```text
miroir-78b9b787d7-5nhhb
miroir-78b9b787d7-5nhhb
miroir-78b9b787d7-5nhhb
```

Lisez le journal du tunnel :

```bash
cat /tmp/tunnel-svc.log
```

```text
Forwarding from 127.0.0.1:19091 -> 9090
Forwarding from [::1]:19091 -> 9090
Handling connection for 19091
Handling connection for 19091
Handling connection for 19091
Handling connection for 19091
```

Quatre fois le même Pod. Un tunnel vers un Service ne répartit **pas** les
requêtes : au lancement, kubectl choisit **un** Pod du Service, et tout le
tunnel mène à lui. Le journal le confirme : `-> 9090`, le port du Pod, et non
80, celui du Service. Fermez ce tunnel en arrêtant la tâche numéro 1 :

```bash
kill %1
```

## 📚 Exercice 4 : le tunnel meurt avec son processus

Ouvrez un nouveau tunnel, sur le port 19092 :

```bash
kubectl port-forward service/miroir 19092:80 -n essai-acces > /tmp/tunnel-2.log 2>&1 &
```

```bash
sleep 2
```

Vérifiez qu'il répond :

```bash
curl -s -w '\n' http://127.0.0.1:19092/hostname
```

```text
miroir-78b9b787d7-5nhhb
```

Fermez-le :

```bash
kill %1
```

Interrogez-le de nouveau :

```bash
curl -s -m 2 http://127.0.0.1:19092/hostname
```

Rien ne s'affiche. Lisez le code de retour :

```bash
echo $?
```

```text
7
```

Le code 7 veut dire : connexion refusée. Un tunnel n'est pas un objet du
cluster, comme un Service : c'est un **processus** sur votre machine. Le
processus arrêté, le port local ne mène plus nulle part. Si vous fermez votre
session SSH, vos tunnels s'arrêtent avec elle.

## 📚 Exercice 5 : un port local déjà pris

Un port local ne sert qu'à un tunnel à la fois. Ouvrez un tunnel sur 19093 :

```bash
kubectl port-forward service/miroir 19093:80 -n essai-acces > /tmp/tunnel-a.log 2>&1 &
```

```bash
sleep 2
```

Essayez d'en ouvrir un second sur le même port, au premier plan cette fois :

```bash
kubectl port-forward service/miroir 19093:80 -n essai-acces
```

```text
Unable to listen on port 19093: Listeners failed to create with the following errors: [unable to create listener: Error listen tcp4 127.0.0.1:19093: bind: address already in use unable to create listener: Error listen tcp6 [::1]:19093: bind: address already in use]
error: unable to listen on any of the requested ports: [{19093 9090}]
```

La commande rend la main tout de suite. Lisez son code de retour :

```bash
echo $?
```

```text
1
```

Refusé : `address already in use`. Sans le `sleep 2`, le second tunnel
pourrait démarrer avant le premier et prendre le port à sa place. Si un tunnel
refuse de démarrer, cherchez d'abord un ancien tunnel resté ouvert sur le même
port. Fermez le premier :

```bash
kill %1
```

## 📚 Exercice 6 : passer par l'API avec kubectl proxy

`kubectl proxy` ouvre un accès local à l'**API du cluster**, avec vos droits
kubectl. Par l'API, on atteint aussi un Service, à une adresse longue mais
régulière :
`/api/v1/namespaces/<namespace>/services/<service>:<port>/proxy/<chemin>`.

Lancez le proxy en arrière-plan :

```bash
kubectl proxy --port=8001 > /tmp/proxy.log 2>&1 &
```

```bash
sleep 2
```

```bash
cat /tmp/proxy.log
```

```text
Starting to serve on 127.0.0.1:8001
```

Interrogez `miroir` par l'API, avec le chemin `/hostname` :

```bash
curl -s -w '\n' http://127.0.0.1:8001/api/v1/namespaces/essai-acces/services/miroir:80/proxy/hostname
```

```text
miroir-78b9b787d7-k6pdc
```

La requête est passée par l'API, puis par le Service, jusqu'à un Pod.
Interrogez maintenant la même adresse sans rien après `proxy`. Ici, `-o
/dev/null` jette la réponse, et `-w` affiche le code HTTP et l'adresse de
redirection :

```bash
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' http://127.0.0.1:8001/api/v1/namespaces/essai-acces/services/miroir:80/proxy
```

```text
301 http://127.0.0.1:8001/api/v1/namespaces/essai-acces/services/miroir:80/proxy/
```

Un code `301` : l'API renvoie vers la même adresse terminée par une barre
oblique. Un navigateur suit ce renvoi tout seul, `curl` non.

Passez maintenant `miroir` à zéro Pod :

```bash
kubectl scale deployment miroir --replicas=0 -n essai-acces
```

```text
deployment.apps/miroir scaled
```

Attendez que les Pods disparaissent :

```bash
kubectl wait --for=delete pod -l app=miroir -n essai-acces --timeout=60s
```

```text
pod/miroir-78b9b787d7-5nhhb condition met
pod/miroir-78b9b787d7-k6pdc condition met
```

Interrogez de nouveau, en affichant le code HTTP sous la réponse :

```bash
curl -s -w '\ncode HTTP %{http_code}\n' http://127.0.0.1:8001/api/v1/namespaces/essai-acces/services/miroir:80/proxy/hostname
```

```text
{
  "kind": "Status",
  "apiVersion": "v1",
  "metadata": {},
  "status": "Failure",
  "message": "no endpoints available for service \"miroir\"",
  "reason": "ServiceUnavailable",
  "code": 503
}
code HTTP 503
```

Par l'API, la panne est dite en clair : `no endpoints available`, avec le code
503. Remettez deux Pods :

```bash
kubectl scale deployment miroir --replicas=2 -n essai-acces
```

```text
deployment.apps/miroir scaled
```

```bash
kubectl rollout status deployment/miroir -n essai-acces --timeout=120s
```

```text
Waiting for deployment "miroir" rollout to finish: 0 out of 2 new replicas have been updated...
Waiting for deployment "miroir" rollout to finish: 0 of 2 updated replicas are available...
Waiting for deployment "miroir" rollout to finish: 1 of 2 updated replicas are available...
deployment "miroir" successfully rolled out
```

Vérifiez que le Service répond de nouveau :

```bash
curl -s -w '\n' http://127.0.0.1:8001/api/v1/namespaces/essai-acces/services/miroir:80/proxy/hostname
```

```text
miroir-78b9b787d7-wzq5j
```

Un nouveau Pod répond, sans rien relancer côté proxy. À la différence de
`port-forward`, le proxy ne s'attache à aucun Pod, et un seul proxy donne
accès à tous les Services du cluster. Fermez-le :

```bash
kill %1
```

## 🧹 Nettoyage

Supprimez d'abord ce que vous avez créé pendant les exercices : le namespace
d'essai, avec tout ce qu'il contient.

```bash
kubectl delete namespace essai-acces
```

```text
namespace "essai-acces" deleted
```

Puis les journaux des tunnels :

```bash
rm -f /tmp/tunnel-*.log /tmp/proxy.log
```

Quittez ensuite la machine et remettez le lab à zéro. `dsoxlab reset` rejoue
le nettoyage puis la préparation du lab : vous retrouvez exactement l'état de
départ du challenge. Il vous demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset k8s-atteindre-une-application
dsoxlab check k8s-atteindre-une-application
```

```text
╭─ Résultat : k8s-atteindre-une-application ─╮
│  0 / 100 pts                               │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests           │
╰────────────────────────────────────────────╯
```

0 sur 4 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : exposer une application par un Service, puis ouvrir
un tunnel vers lui et noter le Pod qui vous répond.

```bash
dsoxlab run k8s-atteindre-une-application
dsoxlab challenge k8s-atteindre-une-application
```
