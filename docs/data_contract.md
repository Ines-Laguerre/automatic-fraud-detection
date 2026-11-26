# Contrat de données — transactions temps réel

Ce contrat décrit ce que l'API doit envoyer et ce que le pipeline en garde. Il est appliqué par la classe `Transaction` (`src/automatic_fraud_detection/contract.py`) à chaque transaction reçue.

## Source

- Endpoint : `GET https://sdacelo-real-time-fraud-detection.hf.space/current-transactions`.
- Une transaction par appel, nouvelle à chaque appel ; quota de 5 appels par minute.
- Le corps est une chaîne JSON contenant elle-même du JSON (double encodage), au format « split » de pandas : `columns`, `index`, `data`. L'absence d'une de ces trois clés fait échouer l'extraction.
- L'`index` est le numéro de ligne de la transaction dans le dataset source ; il est conservé sous le nom `api_index`.

## Champs

Validation stricte : aucun type n'est converti (un montant envoyé en texte est rejeté). Une colonne supplémentaire est ignorée ; une colonne attendue absente ou invalide entraîne le rejet.

| Champ | Type | Règle | Stocké | Donnée personnelle |
|---|---|---|---|---|
| `api_index` | entier | ≥ 0 | oui | non |
| `trans_num` | texte | 32 caractères hexadécimaux ; clé unique | oui | non |
| `current_time` | entier | > 0 ; timestamp Unix en millisecondes, UTC | oui (`event_time`) | non |
| `amt` | décimal | > 0 | oui | non |
| `category` | texte | une des 14 catégories connues | oui | non |
| `merchant` | texte | non vide | oui | non |
| `state` | texte | 2 lettres majuscules | oui | non |
| `is_fraud` | entier | 0 ou 1 | oui | non |
| `cc_num` | entier | — | non | oui |
| `first`, `last` | texte | — | non | oui |
| `gender` | texte | — | non | oui |
| `street`, `city`, `zip` | texte, texte, entier | — | non | oui |
| `lat`, `long` | décimal | — | non | oui |
| `city_pop` | entier | — | non | indirecte |
| `job` | texte | — | non | oui |
| `dob` | texte | date `AAAA-MM-JJ` | non | oui |
| `merch_lat`, `merch_long` | décimal | — | non | non |

Catégories connues : `entertainment`, `food_dining`, `gas_transport`, `grocery_net`, `grocery_pos`, `health_fitness`, `home`, `kids_pets`, `misc_net`, `misc_pos`, `personal_care`, `shopping_net`, `shopping_pos`, `travel`.

## Clé et horodatage

- `trans_num` identifie une transaction : une transaction déjà stockée n'est pas insérée une seconde fois.
- `current_time` est l'heure à laquelle l'API a servi la transaction (pas son heure d'origine). C'est l'horodatage de référence du pipeline, notamment pour le rapport de la veille.

## Rejets

- Une transaction non conforme est écrite en quarantaine avec la raison du rejet (nom du champ et règle non respectée). La raison ne recopie jamais la valeur reçue.
- Seules les colonnes non personnelles et la liste des colonnes reçues sont conservées en quarantaine.
- Un rejet ne fait pas échouer le run ; il est compté dans les métriques du run.

## Minimisation

Les données personnelles sont exigées par le contrat (leur disparition signalerait un changement de l'API) mais ne sont jamais stockées : seules les colonnes marquées « oui » dans la colonne « Stocké » sont écrites en base.

La transaction est réduite à ses champs non personnels dès la fin de la validation, dans la tâche d'ingestion : les données personnelles ne transitent pas non plus par les XCom d'Airflow, qui sont conservés dans sa base de métadonnées.
