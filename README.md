# Actions Aziz

Suivi de portefeuille, Bourse de Casablanca : application Android et web.

| Dossier | Rôle |
|---|---|
| `feed/casa_feed.py` | Extrait les cours depuis la page officielle *Live Market* de la Bourse de Casablanca |
| `app/` | L'application (HTML autonome, fonctionne hors ligne avec les derniers cours connus) |
| `.github/workflows/cours.yml` | Toutes les 10 min en séance : extrait les cours, publie l'app, `cours.json` et `intraday.json` sur GitHub Pages ; enregistre la clôture du jour dans `data/history.json` |
| `data/history.json` | Historique des cours de clôture (toutes les valeurs), complété automatiquement |
| `.github/workflows/apk.yml` | Compile l'APK Android (Capacitor) et le publie dans les *Releases* |

## Mise en route (une seule fois)

1. Créer le dépôt **public** nommé exactement `actions-aziz` sur le compte `aelhajir65`.
2. Y déposer tout le contenu de ce dossier, y compris le dossier `.github`.
3. **Settings → Pages → Build and deployment → Source : GitHub Actions**.
4. Onglet **Actions** : autoriser les workflows si GitHub le demande, puis lancer **Cours Bourse de Casablanca** (*Run workflow*).
5. Vérifier : `https://aelhajir65.github.io/actions-aziz/cours.json` affiche les cours ; `https://aelhajir65.github.io/actions-aziz/` ouvre l'app.
6. Lancer **Construire l'APK**, puis télécharger `ActionsAziz.apk` depuis **Releases**, sur le téléphone.

## Installer l'APK

Ouvrir le fichier sur le téléphone, puis autoriser l'installation depuis cette source si Android le demande. L'APK est signé avec une clé de débogage : il convient pour un usage personnel, pas pour le Play Store.

## Données : ce qui est réel, ce qui ne l'est pas

| Élément | Statut |
|---|---|
| Cours, variation du jour, valeur des positions, plus-values | **Réels** (flux de la Bourse, éventuellement différés) |
| Plus fortes hausses et baisses, hausses/baisses, volume du jour | **Réels** (calculés sur toutes les valeurs du flux) |
| Courbe 1J | **Réelle** : un point toutes les 10 min pendant la séance (`intraday.json`) |
| Courbes 1S / 1M / 3M | **Réelles** dès 2 séances enregistrées : clôtures ajoutées chaque jour dans `data/history.json` ; simulées (et signalées) avant |
| Indice MASI | **Simulé** (indiqué comme tel dans l'app) |
| Dividendes | Estimations saisies dans le code, à vérifier |
| Quantités et PRU | Saisis dans l'app (bouton *Modifier*), stockés **uniquement sur le téléphone** |

## Limites connues

- Le flux n'est pas une API officielle : une refonte du site peut le casser. Le workflow republie alors les derniers cours connus et signale l'échec dans l'onglet Actions.
- Délai total possible : délai du site, plus jusqu'à 10 min de planification GitHub, plus jusqu'à 10 min de cache GitHub Pages.
- Les alertes ne fonctionnent que lorsque l'app est ouverte (pas de notification en arrière-plan dans cette version).
- GitHub suspend les tâches planifiées d'un dépôt public sans activité depuis 60 jours : il envoie un e-mail, et un clic suffit pour les réactiver.

## Licence

© 2026 Aziz El Hajir. Tous droits réservés. Le code est consultable, mais aucune autorisation de réutilisation, de modification ou de redistribution n'est accordée.
Composants tiers et données de marché : voir `THIRD_PARTY_NOTICES.md`.
