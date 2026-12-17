# Car Rental Service

API Spring Boot de gestion de voitures de location. Les données restent en
mémoire, mais le service appelle désormais `pricing-service` pour calculer un
devis.

## Prérequis

- JDK 17 ou supérieur ; le bytecode produit cible Java 17
- le wrapper Gradle fourni avec le projet

## Tests

Sous Linux ou macOS :

```bash
./gradlew clean test
```

Sous Windows :

```powershell
.\gradlew.bat clean test
```

## Qualité

```bash
./gradlew checkstyleMain checkstyleTest
```

Les rapports HTML sont écrits dans `build/reports/checkstyle/`.

## Lancement

```bash
./gradlew bootRun
```

Endpoints principaux :

- `GET /health`
- `GET /cars`
- `GET /cars/{plateNumber}`
- `GET /cars/{plateNumber}/quote?days=3`
- `PUT /cars/{plateNumber}?rent=true|false`

En exécution locale, le client de tarification utilise
`http://localhost:8000`. La variable `PRICING_SERVICE_URL` remplace cette valeur
dans Docker Compose ou un autre environnement.

## Limites intentionnelles

- état non persistant ;
- aucune base de données ;
- aucun retry ni circuit breaker ;
- aucune authentification.
