# NaatalOignon — socle applicatif

Première livraison du socle technique : PWA React/TypeScript, API Django REST Framework, PostgreSQL et Docker Compose.

## Prérequis
- Docker Desktop + Docker Compose
- (Optionnel, sans Docker) Node.js 20+ et Python 3.12+

## Démarrage avec Docker
```bash
docker compose up --build
```
- Frontend : http://localhost:5173
- API Django : http://localhost:8000/api/health/
- Admin Django : http://localhost:8000/admin/

La base est initialisée au démarrage. Créer le premier administrateur avec :
```bash
docker compose exec backend python manage.py createsuperuser
```

## Déploiement de test sur Render

Le fichier `render.yaml` déclare trois services : une API Django (Docker) et une base PostgreSQL dans la région de Francfort, plus un site React distribué par le CDN de Render. Les URL du site et de l’API ainsi que l’URL de la base sont transmises automatiquement.

1. Poussez le dossier `NaatalOignon` dans un dépôt GitHub/GitLab et vérifiez que `render.yaml` se trouve à la racine du dépôt connecté.
2. Dans Render, choisissez **New + → Blueprint**, connectez le dépôt et appliquez le Blueprint. Le premier déploiement construit les trois services et lance les migrations.
3. Lors de la création du Blueprint, renseignez les trois secrets demandés pour le compte administrateur de test. Le hook initial crée ce compte avec le rôle administrateur; supprimez ensuite `DJANGO_SUPERUSER_PASSWORD` des variables du service API.
4. Ouvrez l’URL du site statique, puis connectez-vous avec ce compte. L’administration Django est accessible à l’adresse `/admin/` du service API.
5. Si vous testez l’assistant vocal, ajoutez `SOYNADE_API_KEY`, `ANTHROPIC_API_KEY` et `ANTHROPIC_MODEL` aux variables d’environnement du service API, puis redéployez-le. Sans ces clés, les autres écrans restent disponibles mais la fonction vocale renvoie `503`.

Les services Render gratuits conviennent aux essais ponctuels : ils peuvent s’endormir après inactivité et la base gratuite a une durée de vie limitée. Utilisez des données fictives, ne réutilisez pas de mots de passe personnels et ne considérez pas cette configuration comme prête pour la production.

## Démarrage local sans Docker
Backend :
```bash
cd backend
python -m venv .venv
# Windows : .venv\Scripts\activate
# Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
Frontend :
```bash
cd frontend
npm install
npm run dev
```

## État réel de cette livraison
- Le frontend est une première interface React navigable et responsive.
- Le logo officiel fourni est intégré.
- Les six profils sont affichés comme profils de démonstration.
- L'API Django expose un endpoint de santé et possède un modèle utilisateur personnalisé avec rôle.
- PostgreSQL est configuré.
- Les écrans métier, les opérations réelles, les notifications, l'authentification complète et les flux financiers restent à développer et tester avant toute utilisation réelle.

## Règle commission
La règle métier à implémenter : 25 FCFA par sac, une seule fois, au dépôt physiquement confirmé. Une réservation seule ne déclenche rien. Les mouvements et commissions doivent être enregistrés transactionnellement et ne pas être facturés deux fois pour le même dépôt.

## Sécurité
Ce socle n'est pas une certification de sécurité. Avant production : configurer des secrets forts, HTTPS, CORS/CSRF, sauvegardes, stockage privé, limitation de débit, vérification SMS/e-mail, journalisation, tests d'autorisation et audit indépendant. Ne jamais utiliser DEBUG=True en production.

## Module commissions — v0.2
Trois commissions indépendantes sont définies côté serveur :
- Vente : `200 FCFA × nombre de sacs vendus`, à appeler uniquement après confirmation de la vente effective (`record_sale_commission`).
- Stockage : `25 FCFA × nombre de sacs`, à appeler uniquement après confirmation du dépôt physique (`record_storage_commission`). Une réservation ne déclenche rien.
- Transport : `5 % × montant effectivement payé`, à appeler uniquement après confirmation du paiement (`record_transport_commission`).

Chaque écriture est identifiée par le couple (service, référence d'événement), avec contrainte d'unicité en base pour éviter un double prélèvement. Les événements de vente et de stockage sont indépendants : un lot stocké puis vendu peut donc produire les deux écritures; une vente directe ne produit que la commission de vente. Les annulations/remboursements passent par `reverse_commission`, qui conserve la trace au lieu de supprimer l'écriture.

L'écran « Commissions » et les simulateurs du frontend sont des aperçus de calcul, pas des transactions ni des paiements. Le résumé réel est disponible sur `GET /api/admin/commissions/summary/` pour un compte Django administrateur connecté. Les fonctions de service doivent être appelées par les futurs workflows métier après validation serveur de l'événement. Les écrans de vente, de dépôt, de paiement et l'intégration d'un prestataire de paiement ne sont pas encore développés : aucune commission réelle n'est actuellement prélevée.

## Déclenchement des commissions (backend)

Les commissions sont créées dans la même transaction SQL que l'événement métier, avec une clé unique `(service, reference_id)` pour empêcher les doublons.

- `POST /api/events/sales/confirm/` — session/API authentifiée; rôles `producer`, `wholesaler` ou `admin`; JSON `{"reference_id":"SALE-001","bags_sold":100}`. Déclenche 20 000 FCFA.
- `POST /api/events/storage/deposit-confirm/` — session/API authentifiée; rôles `storage_manager` ou `admin`; JSON `{"reference_id":"DEPOT-001","bags_deposited":100}`. À appeler seulement après constat physique du dépôt; déclenche 2 500 FCFA.
- `POST /api/events/transport/payment-verify/` — réservé au personnel (`is_staff`) jusqu'à l'intégration d'un prestataire de paiement; JSON `{"reference_id":"PAY-001","amount_paid_fcfa":100000}`. Déclenche 5 000 FCFA uniquement après vérification du paiement.
- `GET /api/admin/commissions/summary/` — résumé réservé au personnel.

Les références sont idempotentes : renvoyer la même référence avec les mêmes données ne crée pas une deuxième commission; la même référence avec des données différentes renvoie un conflit. Les opérations et le registre des commissions sont persistés séparément. Le statut `pending` signifie commission à recouvrer, pas paiement encaissé.

### Limites actuelles à ne pas confondre avec une intégration de production

Les écrans de vente, de dépôt et de transport complets ainsi que les passerelles de paiement ne sont pas encore développés. Les endpoints ci-dessus constituent les points de raccordement backend et sécurisent l'enregistrement des événements; le paiement transport doit rester désactivé côté utilisateurs tant qu'un webhook ou une vérification réelle du prestataire n'est pas connecté. L'authentification doit être configurée pour le déploiement (sessions HTTPS ou jetons) et les tests doivent être exécutés sur PostgreSQL.

## Parcours de confirmation des commissions (v0.4)

Les écrans Commercialisation, Stockage et Transport appellent désormais les endpoints du backend. Les commissions sont calculées côté serveur et inscrites dans `CommissionEntry` avec une contrainte d'unicité par service et référence.

- Vente : `POST /api/events/sales/confirm/` avec `reference_id` et `bags_sold`. Autorisé aux rôles producteur, grossiste et administrateur. Déclenche 200 FCFA par sac.
- Dépôt : `POST /api/events/storage/deposit-confirm/` avec `reference_id` et `bags_deposited`. Autorisé au responsable stockage et administrateur. Déclenche 25 FCFA par sac au dépôt physique confirmé.
- Transport : `POST /api/events/transport/payment-verify/` avec `reference_id` et `amount_paid_fcfa`. Réservé au personnel `is_staff`; cette vérification est manuelle jusqu'à l'intégration d'un prestataire de paiement. Déclenche 5 % du montant vérifié.
- Synthèse administrateur : `GET /api/admin/commissions/summary/`.

### Authentification de l'interface

`POST /api/auth/login/` reçoit `username` et `password` et renvoie un jeton DRF. Le frontend le transmet dans `Authorization: Token <jeton>`. `GET /api/auth/me/` renvoie le profil authentifié. Les rôles affichés par l'interface proviennent désormais du compte serveur; il n'y a plus de sélecteur de rôle fictif.

Les comptes doivent être créés par l'administrateur Django. Après installation des dépendances, exécuter `python manage.py migrate` (cela installe aussi les tables des jetons DRF), puis créer un compte administrateur avec `python manage.py createsuperuser`. Le rôle `admin` doit également être `is_staff=True` pour accéder à l'administration et à la synthèse.

### Configuration frontend / CORS

Définir `VITE_API_URL` au moment du build frontend si l'API n'est pas sur `http://localhost:8000`. Définir `CORS_ALLOWED_ORIGINS` côté backend avec les origines exactes du frontend, séparées par des virgules.

### Limites à connaître

Ces écrans enregistrent les confirmations d'événements et les commissions correspondantes; ils ne constituent pas encore les modules complets de publication/recherche de lots, de réservation de magasin, de suivi de véhicule ou de paiement mobile money. Le transport est confirmé manuellement par le personnel autorisé tant qu'aucun prestataire de paiement n'est branché. Ne confirmez jamais un dépôt, une vente ou un paiement qui n'a pas réellement eu lieu.


## Assistant vocal wolof — module initial v0.5 (prototype)

Le module ajoute un écran « Assistant Wolof » et une API authentifiée `POST /api/voice/message/`. Le navigateur enregistre un court audio WebM, Django le convertit en WAV avec ffmpeg, le fait transcrire par Soynade, demande une réponse courte à Claude via l'API Anthropic, puis génère l'audio wolof avec Oolel Voices v3.

### Configuration des clés API

1. Copier `.env.example` vers `.env` à la racine du projet.
2. Renseigner `SOYNADE_API_KEY`, `ANTHROPIC_API_KEY` et `ANTHROPIC_MODEL` avec les identifiants de vos propres comptes. Le nom du modèle Anthropic doit correspondre à un modèle disponible sur votre compte.
3. Ne jamais envoyer le fichier `.env` par messagerie ni l'ajouter à Git.
4. Reconstruire le backend : `docker compose up --build`.

Sans ces clés, l'écran s'affiche mais l'API renvoie `503 VOICE_NOT_CONFIGURED`. La reconnaissance et la synthèse sont facturées selon les tarifs des fournisseurs.

### Limites actuelles à connaître

- Prototype de conversation vocale, pas encore assistant métier connecté aux données réelles.
- L'assistant ne consulte pas encore les lots, stocks des magasins ou transporteurs. Il ne doit pas annoncer de disponibilité ni confirmer une opération.
- Aucun ordre de vente, réservation, paiement ou dépôt n'est exécuté par la voix.
- L'audio est traité en mémoire et n'est pas enregistré dans PostgreSQL.
- Enregistrement limité à 20 secondes côté interface et 8 Mo côté serveur.
- Le microphone nécessite une origine sécurisée (HTTPS en production ; localhost pour les tests).
- Tester la qualité des transcriptions et des réponses avec des locuteurs wolof avant toute démonstration publique.

### Configuration technique

Le backend requiert `ffmpeg` (installé dans l'image Docker) et le paquet Python `requests`. Les clés sont lues uniquement dans les variables d'environnement du backend. Le modèle Anthropic est configurable via `ANTHROPIC_MODEL`.
