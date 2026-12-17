# Rental DevOps — checkpoint 04

Ce monorepo est le socle d'une formation DevOps pratique destinée à des
étudiants de master. Le checkpoint 04 stocke l'état du service Java dans
PostgreSQL, avec des migrations versionnées. Il conserve la communication HTTP
entre les services Java et Python (checkpoint 03) et les garanties de supply chain
du checkpoint 02.

## Architecture actuelle

| Service | Technologie | Port | Responsabilité |
|---|---|---:|---|
| `car-rental-service` | Java 17, Spring Boot, Gradle | 8080 | Gestion des voitures et locations, persistées dans PostgreSQL |
| `postgres` | PostgreSQL 16 | 5432 (interne) | Base du service Java, volume `postgres-data` |
| `pricing-service` | Python 3.12, FastAPI | 8000 | Calcul autonome des tarifs |

Les deux services partagent un réseau Docker. Le service Java résout
`pricing-service` par le DNS Compose et lui demande les devis.

## Prérequis

- Git ;
- JDK 17 ou supérieur ;
- Docker démarré, y compris pour les tests Java (Testcontainers) ;
- Python 3.12 ou une version compatible ;
- Docker avec Docker Compose.

Vérification rapide :

```bash
python scripts/course.py prerequisites
```

## Installation des dépendances Python

```bash
cd apps/pricing-service
python -m venv .venv
```

Activation sous Linux ou macOS :

```bash
source .venv/bin/activate
```

Activation sous PowerShell :

```powershell
.venv\Scripts\Activate.ps1
```

Puis :

```bash
python -m pip install -r requirements-dev.txt
cd ../..
```

## Vérification locale

Depuis la racine :

```bash
python scripts/course.py verify
```

Cette commande exécute les tests Gradle et Pytest, Checkstyle, Ruff, puis la
politique locale de chaîne logicielle.
Pour diagnostiquer une étape séparément, utiliser `test`, `lint`,
`test-java`, `test-python`, `lint-java`, `lint-python` ou
`supply-chain-policy`.

## Intégration continue

Chaque pull request vers `main` déclenche neuf contrôles lisibles :

- tests, qualité et construction de l'image pour le service Java ;
- tests, qualité et construction de l'image pour le service Python ;
- détection de secrets sur l'historique Git ;
- revue des dépendances ajoutées ou mises à jour ;
- intégration des deux services dans Docker Compose.

Les rapports de tests et de qualité sont conservés sept jours comme artefacts
GitHub Actions. Sur `main`, chaque image est publiée par digest dans GHCR, signée
avec Cosign, accompagnée d'un SBOM SPDX et de deux attestations GitHub, puis
analysée avec Trivy. Les workflows vérifient leurs propres preuves avant de se
terminer.

## Exécution avec Docker Compose

```bash
python scripts/course.py compose-up
python scripts/course.py integration
python scripts/course.py persistence-check
```

Endpoints utiles :

```text
GET  http://localhost:8080/health
GET  http://localhost:8080/cars
GET  http://localhost:8080/cars/ABC123/quote?days=3
GET  http://localhost:8000/health
POST http://localhost:8000/quotes
GET  http://localhost:8000/docs
```

Arrêt :

```bash
python scripts/course.py compose-down
```

## Organisation

```text
apps/                 Services applicatifs
archive/              Notes historiques conservées
course/               Présentation Quarto et travaux pratiques
docs/                 État de référence et checkpoints
infra/                Future infrastructure de test
scripts/              Commandes portables du cours
tests/                Tests d'intégration du graphe de services
.github/workflows/     Pipelines CI par service et sécurité du dépôt
```

Test complet, y compris l'arrêt volontaire du service Python :

```bash
python scripts/course.py compose-test
```

## Limites intentionnelles du checkpoint

- aucune sauvegarde de la base ni migration sans interruption ;
- mot de passe de développement par défaut, valable en local uniquement ;
- aucune nouvelle tentative ni coupe-circuit sur l'appel inter-services ;
- aucun test E2E dans un environnement éphémère ;
- aucun manifeste Kubernetes ou cluster Kind ;
- dépendances transitives applicatives non verrouillées par hash ;
- aucune vérification de signature à l'admission Kubernetes.

Voir [la fiche du checkpoint](docs/CHECKPOINT-04.md), le
[support de cours](course/slides/04-persistence.qmd) et le
[TP 04](course/labs/tp04.qmd).

Le point de départ étudiant reste disponible sous le tag
`checkpoint/00-starter`. Les étapes validées sont publiées sous
`checkpoint/01-ci`, `checkpoint/02-supply-chain`, `checkpoint/03-inter-services`. Le tag
`checkpoint/04-persistence` sera créé après validation de ce checkpoint.

L'état historique antérieur à la refonte reste disponible sous le tag
`legacy/v1-microservices`.
