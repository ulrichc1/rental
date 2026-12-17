# Checkpoint 03 : communication inter-services

## Intention pédagogique

Ce checkpoint transforme deux services autonomes en un système distribué
minimal. Les étudiants doivent relier le contrat HTTP, la configuration réseau,
le comportement en cas de panne et les preuves produites par les tests.

## Contenu

- appel synchrone du service Java vers le service Python avec `RestClient` ;
- contrat de devis fondé sur la catégorie du véhicule et la durée ;
- adresse du service et délais configurables par variables d'environnement ;
- résolution de `pricing-service` par le DNS interne de Docker Compose ;
- attente du `healthcheck` Python avant le démarrage du service Java ;
- traduction des erreurs distantes en HTTP 503 ;
- tests du client HTTP avec `MockRestServiceServer` ;
- tests MVC du nouveau point d'entrée ;
- tests boîte noire contre les deux conteneurs ;
- scénario dégradé avec arrêt volontaire du service Python ;
- job CI dédié et conservation des journaux Compose.

## Critères d'acceptation

En local :

```bash
python scripts/course.py verify
python scripts/course.py compose-test
```

Sur une pull request, le contrôle `Inter-service integration` doit réussir. Il
doit démontrer le chemin nominal et la réponse HTTP 503 en mode dégradé. Les
journaux Compose restent téléchargeables, y compris en cas d'échec.

## Progression Git

Le point de départ étudiant est le tag `checkpoint/02-supply-chain`. Après
validation, le résultat sera publié sous `checkpoint/03-inter-services`.

## Dette volontaire

- état des locations toujours en mémoire ;
- aucune persistance ni migration de schéma ;
- aucun volume applicatif ;
- aucun retry ou circuit breaker ;
- aucun traçage distribué ;
- aucun déploiement Kind ou test E2E distant.

Le checkpoint suivant pourra se concentrer sur PostgreSQL, les migrations et
les volumes, sans revenir sur le contrat inter-services.
