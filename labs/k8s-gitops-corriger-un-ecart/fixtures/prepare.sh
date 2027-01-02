#!/usr/bin/env bash
# Pose la situation du lab k8s-gitops-corriger-un-ecart sur k8s-kind.lab,
# après le socle kind et Argo CD (setup.yaml) :
#
#   - un dépôt Git nu, /srv/git/planetarium.git, servi en SSH par le compte
#     git (git-shell) sur 172.18.0.1, l'adresse de la VM vue du réseau kind ;
#     un clone de travail en ~/planetarium ;
#   - deux dossiers dans ce dépôt, deux applications du planétarium servies
#     par Apache httpd, image épinglée par digest :
#       reservation : le cours. 2 exemplaires, une page, une annonce ;
#       ciel        : le challenge. Voir plus bas ;
#   - deux Applications Argo CD, dont les manifests sont aussi posés en
#     ~/argocd/ pour que l'apprenant les modifie et les applique.
#
# L'application reservation part synchronisée, avec la synchronisation
# automatique active et la correction des écarts (selfHeal) éteinte.
#
# L'application ciel part avec trois écarts, que l'énoncé ne nomme pas :
#   - sa synchronisation automatique a été retirée (l'agent est suspendu) ;
#   - quelqu'un l'a passée à 6 exemplaires à la main, Git en dit 2 ;
#   - un commit a retiré l'annonce de l'éclipse du dépôt, et il n'a jamais été
#     appliqué : le ConfigMap annonce-eclipse est toujours dans le cluster.
#
# Rejouable : tout ce que le lab pose est retiré puis reposé.
set -euo pipefail
exec > >(tee /var/log/dsoxlab-prepare.log) 2>&1
set -x

LAB_USER="${LAB_USER:-ansible}"
MAISON="$(getent passwd "$LAB_USER" | cut -d: -f6)"
HTTPD="httpd:2.4.72@sha256:1d8c9f08f254f0c26dd44956602919754ee47cc82290f6ab57ea8b89ee9490fc"
HOTE_GIT=172.18.0.1
DEPOT=/srv/git/planetarium.git
URL="ssh://git@${HOTE_GIT}${DEPOT}"
CLE_ARGO=/root/.lab-planetarium/argocd_ed25519

# ----------------------------------------------------------------------
# 0. Repartir de l'état d'origine
# ----------------------------------------------------------------------
kubectl -n argocd delete applications.argoproj.io reservation ciel --ignore-not-found --wait=true --timeout=120s
kubectl delete namespace reservation ciel --ignore-not-found --wait=true --timeout=180s
kubectl -n argocd delete secret depot-planetarium --ignore-not-found
rm -rf "$DEPOT" "$MAISON/planetarium" "$MAISON/argocd"

# ----------------------------------------------------------------------
# 1. Le dépôt Git, servi en SSH par le compte git
# ----------------------------------------------------------------------
getent group git > /dev/null || groupadd git
id git > /dev/null 2>&1 || useradd -m -d /srv/git -s /usr/bin/git-shell -g git git
install -d -o git -g git -m 0755 /srv/git
usermod -aG git "$LAB_USER"
git init --bare --shared=group -b main "$DEPOT"
git config --system --get-all safe.directory | grep -qx "$DEPOT" || git config --system --add safe.directory "$DEPOT"

T=$(mktemp -d)
git clone -q "$DEPOT" "$T/c"
ecrire_application() {
  # $1 : dossier et nom de l'application, $2 : titre de la page
  local app=$1 titre=$2
  mkdir -p "$T/c/$app"
  cat > "$T/c/$app/deployment.yaml" <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $app
spec:
  replicas: 2
  selector:
    matchLabels:
      app: $app
  template:
    metadata:
      labels:
        app: $app
    spec:
      containers:
        - name: httpd
          image: $HTTPD
          ports:
            - containerPort: 80
          volumeMounts:
            - name: page
              mountPath: /usr/local/apache2/htdocs
      volumes:
        - name: page
          configMap:
            name: page-$app
EOF
  cat > "$T/c/$app/service.yaml" <<EOF
apiVersion: v1
kind: Service
metadata:
  name: $app
spec:
  selector:
    app: $app
  ports:
    - port: 80
      targetPort: 80
EOF
  cat > "$T/c/$app/page.yaml" <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: page-$app
data:
  index.html: |
    <!doctype html>
    <html lang="fr">
    <head><meta charset="utf-8"><title>Planétarium</title></head>
    <body><h1>Planétarium</h1><p>$titre</p></body>
    </html>
EOF
}
ecrire_application reservation "Réservation des places"
ecrire_application ciel "La carte du ciel de ce soir"
cat > "$T/c/reservation/annonce.yaml" <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: annonce-soiree
data:
  texte: "Ce soir, pluie d'étoiles filantes : ouverture jusqu'à minuit."
EOF
cat > "$T/c/ciel/annonce-eclipse.yaml" <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: annonce-eclipse
data:
  texte: "Éclipse de Lune : séance spéciale à 21 h."
EOF
g() { git -C "$T/c" -c user.name=Plateforme -c user.email=plateforme@example.org "$@"; }
g add -A
g commit -q -m "planétarium : réservation et carte du ciel"
g push -q origin main
chown -R git:git "$DEPOT"
chmod -R g+rwX "$DEPOT"
find "$DEPOT" -type d -exec chmod g+s {} +

# ----------------------------------------------------------------------
# 2. Les accès d'Argo CD au dépôt. La clé d'hôte vient du setup.
# ----------------------------------------------------------------------
install -d -m 0700 "$(dirname "$CLE_ARGO")"
[[ -f "$CLE_ARGO" ]] || ssh-keygen -q -t ed25519 -N "" -C argocd-planetarium -f "$CLE_ARGO"
install -d -o git -g git -m 0700 /srv/git/.ssh
touch /srv/git/.ssh/authorized_keys
LIGNE="no-port-forwarding,no-X11-forwarding,no-agent-forwarding,no-pty $(cat "$CLE_ARGO.pub")"
grep -qxF "$LIGNE" /srv/git/.ssh/authorized_keys || printf '%s\n' "$LIGNE" >> /srv/git/.ssh/authorized_keys
chown git:git /srv/git/.ssh/authorized_keys
chmod 0600 /srv/git/.ssh/authorized_keys
kubectl -n argocd create secret generic depot-planetarium \
  --from-literal=type=git --from-literal=url="$URL" \
  --from-file=sshPrivateKey="$CLE_ARGO"
kubectl -n argocd label secret depot-planetarium argocd.argoproj.io/secret-type=repository

# ----------------------------------------------------------------------
# 3. Les Applications, écrites dans ~/argocd puis appliquées
# ----------------------------------------------------------------------
install -d -o "$LAB_USER" -g "$LAB_USER" "$MAISON/argocd"
ecrire_manifeste() {
  # $1 : application, $2 : bloc syncPolicy (déjà indenté), $3 : fichier
  cat > "$3" <<EOF
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: $1
  namespace: argocd
spec:
  project: default
  source:
    repoURL: $URL
    targetRevision: main
    path: $1
  destination:
    server: https://kubernetes.default.svc
    namespace: $1
$2
EOF
}
AUTO='  syncPolicy:
    automated:
      enabled: true
    syncOptions:
      - CreateNamespace=true'
MANUEL='  syncPolicy:
    syncOptions:
      - CreateNamespace=true'
ecrire_manifeste reservation "$AUTO" "$MAISON/argocd/reservation.yaml"
# ciel passe d'abord par la synchronisation automatique, pour que son premier
# commit soit appliqué, puis on la lui retire.
ecrire_manifeste ciel "$AUTO" "$T/ciel-auto.yaml"
ecrire_manifeste ciel "$MANUEL" "$MAISON/argocd/ciel.yaml"
kubectl apply -f "$MAISON/argocd/reservation.yaml" -f "$T/ciel-auto.yaml"

attendre_synchro() {
  # $1 : application, $2 : révision attendue. Synced et Healthy sur cette révision.
  local app=$1 rev=$2 i
  for i in $(seq 1 90); do
    kubectl -n argocd annotate applications.argoproj.io "$app" argocd.argoproj.io/refresh=normal --overwrite > /dev/null
    if [[ "$(kubectl -n argocd get applications.argoproj.io "$app" -o jsonpath='{.status.sync.status}/{.status.health.status}/{.status.operationState.syncResult.revision}')" == "Synced/Healthy/$rev" ]]; then
      return 0
    fi
    sleep 4
  done
  kubectl -n argocd get applications.argoproj.io "$app" -o yaml
  return 1
}
PREMIER=$(git -C "$T/c" rev-parse HEAD)
attendre_synchro reservation "$PREMIER"
attendre_synchro ciel "$PREMIER"
kubectl -n reservation rollout status deployment/reservation --timeout=180s
kubectl -n ciel rollout status deployment/ciel --timeout=180s

# ----------------------------------------------------------------------
# 4. Les écarts de ciel, posés dans cet ordre
# ----------------------------------------------------------------------
kubectl apply -f "$MAISON/argocd/ciel.yaml"
kubectl -n ciel scale deployment/ciel --replicas=6
g rm -q ciel/annonce-eclipse.yaml
g commit -q -m "ciel : l'éclipse est passée, on retire l'annonce"
g push -q origin main
rm -rf "$T"

# ----------------------------------------------------------------------
# 5. Le clone de travail de l'apprenant
# ----------------------------------------------------------------------
sudo -u "$LAB_USER" git clone -q "$DEPOT" "$MAISON/planetarium"
sudo -u "$LAB_USER" git -C "$MAISON/planetarium" config user.name "$LAB_USER"
sudo -u "$LAB_USER" git -C "$MAISON/planetarium" config user.email "$LAB_USER@k8s-kind.lab"
chown -R "$LAB_USER:$LAB_USER" "$MAISON/argocd" "$MAISON/planetarium"
kubectl -n ciel rollout status deployment/ciel --timeout=180s
echo "Situation posee : depot $URL, applications reservation et ciel."
