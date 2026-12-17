# Checkpoint 05 — Kind et tests de bout en bout

## Intention pédagogique

Compose prouve que les services se parlent sur un poste. Ce checkpoint déploie le
même système dans un cluster Kubernetes jetable et vérifie son comportement
quand des pods sont remplacés ou manquent.

## Contenu

- cluster Kind à un nœud, image de nœud épinglée par digest
  (`infra/kind/cluster.yaml`) ;
- manifestes Kustomize (`infra/k8s/`) : namespace `rental`, PostgreSQL en
  StatefulSet avec volume persistant, deux Deployments ;
- sondes de démarrage, de disponibilité et de vivacité ; demandes et limites de
  ressources ; conteneurs non root, sans capacités Linux ;
- mot de passe de base généré au déploiement dans un Secret, jamais commité ;
- images applicatives construites localement et chargées avec `kind load` ;
- tests E2E (`tests/e2e/test_kind.py`) : contrat inter-services, état conservé
  après remplacement des pods Java et PostgreSQL, panne puis retour du service
  de tarification ;
- workflow `ci-e2e.yml` : binaire Kind vérifié par somme SHA-256, journaux du
  cluster conservés en cas d'échec ;
- `supply-chain-policy` exige un digest sur les images externes des manifestes.

## Prérequis

Docker, `kubectl` et [Kind](https://kind.sigs.k8s.io/) 0.33.

## Critères d'acceptation

```bash
python scripts/course.py verify
python scripts/course.py kind-deploy
python scripts/course.py e2e
python scripts/course.py kind-down
```

`python scripts/course.py kind-test` enchaîne les trois dernières commandes et
affiche l'état du cluster en cas d'échec.

## Leçon rencontrée : le service `postgres` n'est pas headless

Avec `clusterIP: None`, le nom `postgres` désigne directement l'IP du pod. Après
son remplacement, le service Java continuait à appeler l'ancienne adresse (cache
DNS de la JVM) et les requêtes expiraient. Une IP virtuelle stable règle le
problème.

## Dette volontaire

- aucun Ingress : l'accès passe par `kubectl port-forward` ;
- un seul réplica par service, un seul nœud ;
- aucune NetworkPolicy ;
- `/health` du service Java ne vérifie pas la base ;
- aucune image publiée n'est déployée : le cluster teste le code local ;
- ni Helm, ni déploiement continu vers un environnement distant.
