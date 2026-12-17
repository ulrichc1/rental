# Checkpoint 04 — persistance et migrations

## Intention pédagogique

Jusqu'au checkpoint 03, l'état du service Java vit dans la mémoire du processus :
un redémarrage efface les locations. Ce checkpoint déplace cet état dans
PostgreSQL, fait évoluer le schéma par des migrations versionnées et vérifie le
comportement contre une vraie base plutôt que contre une simulation.

## Contenu

- `Car` est une entité JPA (`cars`) ; `CarRepository` remplace la liste en mémoire ;
- Flyway applique `V1__create_cars.sql` (schéma, contrainte sur la catégorie) puis
  `V2__seed_sample_cars.sql` ; Hibernate est en mode `validate` : il ne modifie
  jamais le schéma ;
- une colonne `version` (verrou optimiste) : deux locations simultanées de la même
  voiture ne peuvent pas réussir toutes les deux ;
- tests Java contre un vrai PostgreSQL (Testcontainers, image épinglée par digest) :
  migrations, contrainte de catégorie, écriture périmée, concurrence ;
- Compose : service `postgres` (image épinglée, volume nommé `postgres-data`,
  `healthcheck`), service Java attendant la base saine ;
- identifiants de base lus dans l'environnement ; défaut de développement
  documenté, surcharge par `.env` (modèle : `.env.example`, jamais commité) ;
- ports publiés sur `127.0.0.1` uniquement ; `CAR_RENTAL_PORT` et `PRICING_PORT`
  les rendent configurables ;
- `python scripts/course.py persistence-check` loue une voiture, redémarre le
  conteneur Java et vérifie que l'état a survécu ;
- `supply-chain-policy` exige aussi un digest sur chaque `image:` de Compose ;
  Dependabot suit cette image (versions majeures exclues) ;
- `course.py` accepte `CAR_RENTAL_URL` et `PRICING_URL` et attend correctement un
  service en cours de démarrage.

## Critères d'acceptation

```bash
python scripts/course.py verify
python scripts/course.py compose-up
python scripts/course.py smoke
python scripts/course.py persistence-check
python scripts/course.py compose-down
```

Ensuite :

- `docker compose down` puis `up` conserve l'état des locations ;
- `docker compose down -v` le remet à l'état initial (trois voitures libres) ;
- modifier `V1__create_cars.sql` après son application fait échouer le démarrage
  (somme de contrôle Flyway) ;
- `verify` exige Docker, car les tests Java démarrent PostgreSQL.

## Dette volontaire

- le mot de passe de développement par défaut n'est acceptable qu'en local ;
- aucune sauvegarde ni restauration de la base ;
- pas de pool de connexions ajusté, ni de supervision de la base ;
- pas de migration « sans interruption » (expand/contract) ;
- le service Python reste sans état ;
- ni Kind, ni manifestes Kubernetes, ni test E2E en environnement éphémère.
