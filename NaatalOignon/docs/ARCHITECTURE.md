# Architecture — NaatalOignon

## Principes
- Frontend React/TypeScript consommant une API Django REST.
- PostgreSQL comme source de vérité.
- Les rôles ne suffisent pas seuls : chaque requête doit aussi vérifier l'appartenance de l'utilisateur à la ressource demandée.
- Les données d'exploitation (champs, magasins, sites d'activité, véhicules) sont des entités séparées du compte utilisateur afin qu'un compte gère plusieurs entités.
- Les mouvements de stock sont distincts des réservations : réservation ≠ dépôt physique.
- Les récoltes prévisionnelles sont séparées des lots réellement disponibles.

## Six rôles
1. Producteur
2. Grossiste
3. Agent relais
4. Responsable stockage
5. Transporteur
6. Administrateur

Les comptes agent relais et administrateur devront être créés ou activés par un processus contrôlé, pas par une inscription publique libre.

## Commission stockage
- Valeur : 25 FCFA par sac.
- Événement déclencheur : confirmation du dépôt physique.
- Unicité : une seule commission par sac et par dépôt confirmé.
- Pas de commission sur réservation.
- Le dépôt et l'écriture de commission doivent être atomiques et idempotents côté serveur.

## À développer dans les prochaines étapes
- Authentification API, vérification téléphone/e-mail, récupération sécurisée.
- Modèles agriculture, lots, stockage, transport, missions, réservations et ledger financier.
- Permissions objet par objet, tests anti-IDOR.
- Flux de confirmation dépôt/retrait et calcul de commission sans double facturation.
- Notifications, SMS/WhatsApp optionnel, voix wolof validée par locuteurs.
- Tests automatisés, déploiement, HTTPS, secrets, sauvegardes et audit.


## Module assistant vocal wolof (prototype v0.5)

Flux : microphone React (WebM/Opus, 20 s max) → `POST /api/voice/message/` authentifié → conversion ffmpeg mono WAV 16 kHz → transcription Soynade Oolel Speech (`wo`) → réponse conversationnelle Claude (Anthropic) → synthèse Soynade Oolel Voices v3 (`wo`) → lecture audio dans la PWA.

Les secrets `SOYNADE_API_KEY`, `ANTHROPIC_API_KEY` et `ANTHROPIC_MODEL` sont injectés au conteneur backend via `.env`. Le module ne persiste pas les fichiers audio. À ce stade, la réponse est générale et n'interroge pas encore les données métier : aucune disponibilité, réservation ou opération ne doit être annoncée comme confirmée.
