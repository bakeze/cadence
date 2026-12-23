# YouTube Automate

Envoyer et programmer des Shorts sur YouTube depuis une interface simple, sur votre machine.

---

## Démarrage

### 1. Récupérer le projet

Il faut [Python 3.10 ou plus](https://www.python.org/downloads/) et [Git](https://git-scm.com/downloads).

```bash
git clone https://github.com/<votre-compte>/Youtube_Automate.git
cd Youtube_Automate
pip install -r requirements.txt
```

### 2. Lancer

```bash
python app.py
```

Le navigateur s'ouvre automatiquement sur <http://127.0.0.1:8787>.
Pour arrêter : `Ctrl+C` dans le terminal.

> Sous Windows, vous pouvez aussi faire un clic droit sur `start.ps1` →
> **Exécuter avec PowerShell**.

### 3. Connecter sa chaîne

Cliquez sur **Connecter mon compte YouTube**. Une fenêtre Google s'ouvre, vous
choisissez votre compte, vous autorisez, elle se referme toute seule. **Il n'y a
rien à configurer** : l'application est déjà déclarée auprès de Google.

L'application est validée par Google : aucun écran d'avertissement, aucune
adresse à inscrire quelque part au préalable. Vous n'autorisez que l'envoi de
vidéos sur **votre** chaîne, et vous pouvez retirer cette autorisation à tout
moment depuis [votre compte Google](https://myaccount.google.com/permissions).

### 4. (Facultatif) Utiliser votre propre projet Google

Tous les utilisateurs partagent le même identifiant d'application, donc la même
**limite d'envois quotidienne** fixée par Google. Si vous la rencontrez
régulièrement, créez votre propre projet : vous disposez alors de votre propre
limite.

Sous le bouton de connexion, cliquez sur **Utiliser mon propre projet Google** :
l'assistant déroule les cinq étapes, une par une.

1. Ouvrez [console.cloud.google.com](https://console.cloud.google.com/) et connectez-vous
   avec le compte Google **propriétaire de la chaîne YouTube**.
2. En haut, créez un projet (nom libre, par exemple `youtube-automate`).
3. Activez l'API : cherchez **YouTube Data API v3** dans la barre de recherche, ouvrez-la,
   cliquez sur **Activer**.
4. Menu de gauche → **API et services** → **Écran de consentement OAuth**
   (parfois appelé *Google Auth Platform*) :
   - type d'utilisateur : **Externe**, puis **Créer** ;
   - remplissez le nom de l'application et votre e-mail, enregistrez ;
   - dans **Audience** (ou *Utilisateurs test*), cliquez **Ajouter des utilisateurs** et
     saisissez votre propre adresse Gmail. ⚠️ Sans cela, la connexion sera refusée.
5. Menu de gauche → **Identifiants** → **Créer des identifiants** →
   **ID client OAuth** → type d'application : **Application de bureau** → **Créer**.
6. Cliquez sur **Télécharger le JSON** et déposez le fichier dans l'assistant.

Pour revenir à l'identifiant de l'application, supprimez
`client_secret.json` du dossier du projet, ou utilisez **Réglages →
Déconnecter** puis le bouton prévu.

---

## Utiliser l'application

| | |
|---|---|
| **Ajouter des vidéos** | Glissez vos fichiers sur la zone de dépôt. Ils sont copiés dans `videos/`. |
| **Tout programmer d'un coup** | Réglez la première publication, l'heure et l'intervalle, puis **Appliquer à la file**. |
| **Ajuster une vidéo** | Changez sa date et son heure directement sur sa ligne. Glissez les lignes pour changer l'ordre. |
| **Modifier le titre** | Cliquez dans le titre pour l'écrire vous-même, ou sur ↻ pour en générer un autre. |
| **Description et tags** | La flèche ⌄ à droite ouvre les champs détaillés. |
| **Exclure une vidéo** | Décochez-la : elle reste dans la liste mais ne sera pas envoyée. |
| **Envoyer** | Bouton bleu en bas. Les vidéos partent en privé, YouTube les publie tout seul aux dates prévues. |

Par défaut, **le fichier local est supprimé dès que YouTube a accusé réception** : la vidéo
est hébergée chez YouTube, le fichier ne sert plus à rien et l'espace disque est libéré
immédiatement. Un envoi qui échoue ne supprime rien et la vidéo reste dans la file pour
être réessayée. L'interrupteur se trouve dans **Réglages → Supprimer les fichiers après
envoi**.

L'onglet **Historique** liste tout ce qui a été envoyé, avec un lien vers YouTube Studio.
L'onglet **Réglages** contient les valeurs par défaut (heure, intervalle, tags, description…).

---

## Mise en ligne sur un serveur

L'application est prévue pour tourner sur votre poste. Pour l'héberger, le point délicat
est le retour de Google après autorisation : il doit revenir **sur le serveur**, pas sur
le navigateur qui a ouvert la fenêtre. Deux approches.

### Option A — Tunnel SSH (aucune configuration)

Le plus simple : l'application reste en écoute locale sur le serveur, et vous y accédez
par un tunnel depuis votre poste. Tout se comporte comme en local, y compris la connexion
Google, et rien n'est exposé sur Internet.

Sur le serveur :

```bash
YTA_NO_BROWSER=1 python app.py
```

Depuis votre poste :

```bash
ssh -L 8787:localhost:8787 utilisateur@mon-serveur
```

Puis ouvrez <http://localhost:8787>. L'identifiant embarqué dans l'application
convient tel quel, comme un `client_secret.json` de type **Application de
bureau** si vous en avez déposé un.

### Option B — Exposition publique en HTTPS

Nécessaire si vous voulez y accéder sans tunnel. Il faut un nom de domaine et un
certificat : **Google refuse une adresse de retour en `http://` en dehors de localhost.**

1. **Créer un identifiant OAuth de type « Application Web »** (et non « Application de
   bureau ») dans Google Cloud Console, avec comme URI de redirection autorisée exactement
   `https://votre-domaine.fr/oauth/callback`. Téléchargez-le comme `client_secret.json`.
2. **Mettre un reverse proxy HTTPS devant l'application** (Caddy, ou nginx + certbot) qui
   transmet vers `127.0.0.1:8787`.
3. **Lancer l'application** avec ces variables :

```bash
export YTA_HOST=127.0.0.1                        # le proxy s'occupe de l'extérieur
export YTA_PORT=8787
export YTA_PASSWORD='un-mot-de-passe-solide'     # protège l'interface
export YTA_PUBLIC_URL='https://votre-domaine.fr' # adresse de retour OAuth
export YTA_NO_BROWSER=1
python app.py
```

L'application **refuse de démarrer** si elle écoute au-delà de `localhost` sans mot de
passe ou sans adresse publique en HTTPS, et explique ce qui manque.

### Service systemd

```ini
[Unit]
Description=YouTube Automate
After=network.target

[Service]
WorkingDirectory=/opt/youtube-automate
Environment=YTA_PASSWORD=un-mot-de-passe-solide
Environment=YTA_PUBLIC_URL=https://votre-domaine.fr
Environment=YTA_NO_BROWSER=1
ExecStart=/usr/bin/python3 app.py
Restart=on-failure
User=youtube

[Install]
WantedBy=multi-user.target
```

### Variables d'environnement

| Variable | Défaut | Rôle |
|---|---|---|
| `YTA_HOST` | `127.0.0.1` | interface d'écoute |
| `YTA_PORT` | `8787` | port d'écoute |
| `YTA_PASSWORD` | *(vide)* | mot de passe de l'interface ; obligatoire hors localhost |
| `YTA_PUBLIC_URL` | *(vide)* | adresse publique https, pour le retour OAuth |
| `YTA_NO_BROWSER` | *(vide)* | n'ouvre pas de navigateur au démarrage |
| `YTA_CLIENT_ID` | *(vide)* | identifiant OAuth de l'application (voir plus bas) |
| `YTA_CLIENT_SECRET` | *(vide)* | secret OAuth associé |

> Les vidéos transitent par votre connexion **deux fois** : de votre poste vers le serveur,
> puis du serveur vers YouTube. Si vos fichiers sont volumineux, déposez-les directement
> dans le dossier `videos/` du serveur (par `scp` ou `rsync`) et utilisez **Rafraîchir**
> dans l'interface.

---

## Questions fréquentes

**Google me redemande de me connecter au bout de quelques jours.**
Cela n'arrive qu'avec votre propre projet Google laissé en mode *Test* :
l'autorisation y expire après 7 jours. Recliquez sur **Connecter**, ou passez le
projet en *Production* dans l'écran de consentement OAuth.

**« Limite d'envois quotidienne atteinte ».**
Google plafonne le nombre d'envois par projet et par jour. Avec l'identifiant de
l'application, ce plafond est **partagé entre tous ses utilisateurs** et repart à
zéro à 9 h (heure de Paris). Pour en avoir un rien qu'à vous, passez sur votre
propre projet Google (étape 4 du démarrage).

**« Le fichier client_secret.json est absent ».**
Cette version a été compilée sans identifiant d'application : il faut alors passer
par votre propre projet Google (étape 4). Si vous avez déposé un fichier, il doit
être directement dans le dossier du projet, à côté de `app.py`, avec exactement ce
nom.

**« Accès bloqué : cette application n'a pas terminé la procédure de validation ».**
Cela ne concerne que votre propre projet Google : votre adresse Gmail n'est pas
dans la liste des utilisateurs test (étape 4.4). L'identifiant de l'application,
lui, est validé par Google et n'affiche pas cet écran.

**Le port 8787 est déjà utilisé.**
Lancez avec un autre port : `YTA_PORT=8788 python app.py`
(sous PowerShell : `$env:YTA_PORT=8788; python app.py`).

**J'ai perdu mes fichiers vidéo après un envoi.**
C'est le comportement par défaut : ils sont supprimés une fois reçus par YouTube pour
libérer l'espace. Gardez une copie ailleurs si vous en avez besoin, ou décochez
**Réglages → Supprimer les fichiers après envoi**.

**Quota d'upload atteint.**
YouTube limite le nombre d'envois quotidiens par projet. Réessayez le lendemain.

**Je reprends le projet de quelqu'un d'autre et l'historique n'est pas le mien.**
`uploads_history.json` sert à ne jamais renvoyer deux fois la même vidéo. Pour repartir
de zéro, remplacez son contenu par `{}`.

**Puis-je utiliser plusieurs chaînes ?**
Oui, l'une après l'autre : Réglages → **Déconnecter**, puis reconnectez-vous avec l'autre
compte.

---

## À savoir

- **Heures** : vous saisissez l'heure de votre pays ; elle est convertie en UTC pour
  YouTube. Une vidéo réglée sur 08h30 est bien publiée à 08h30 chez vous.
- **Rien n'est partagé** : tout tourne sur votre machine. Vos vidéos ne passent
  que par vous et YouTube ; `token.json` — l'autorisation que Google vous a
  délivrée — ne quitte jamais votre disque et est exclu de Git.
- **Ce que l'identifiant embarqué ne donne pas** : il désigne l'application
  auprès de Google, rien de plus. Il n'ouvre aucun accès à votre chaîne tant que
  vous n'avez pas autorisé vous-même dans la fenêtre Google, et cette
  autorisation reste sur votre machine.
- **Pas de doublon** : une vidéo déjà envoyée est mémorisée dans `uploads_history.json`
  et ne repartira pas une seconde fois.

## Structure du projet

```
app.py              serveur et interface
youtube_client.py   connexion Google et envoi des vidéos
queue_manager.py    file d'attente et calcul des dates
titles.py           génération des titres
config.py           réglages et chemins
static/             interface web (HTML, CSS, JS)
videos/             vos vidéos à envoyer
upload_shorts.py    ancien script en ligne de commande (conservé)
```

Fichiers créés automatiquement, à ne pas partager : `token.json`, `.session_secret`,
`settings.json`, `queue_draft.json`.

---

## Pour qui compile l'application

Pour que « Connecter » fonctionne sans rien demander à l'utilisateur,
l'application doit embarquer **un** identifiant OAuth, créé une seule fois.

1. Dans Google Cloud Console, un projet, **YouTube Data API v3** activée, puis un
   **ID client OAuth** de type **Application de bureau**.
2. Écran de consentement : scope `youtube.upload` (plus `youtube.readonly` si
   vous laissez l'option « afficher ma chaîne »), état **En production** — en
   mode *Test* l'autorisation de chaque utilisateur expirerait au bout de 7 jours.
3. `youtube.upload` est un scope **sensible** : l'application doit être validée
   par Google, sans quoi elle plafonne à 100 utilisateurs et affiche un écran
   d'avertissement. **C'est fait pour celle-ci.** Un nouvel identifiant
   repasserait par là : page d'accueil, politique de confidentialité sur un
   domaine à vous, vidéo de démonstration.
4. Renseignez l'identifiant, au choix :
   - `YTA_CLIENT_ID` / `YTA_CLIENT_SECRET` dans l'environnement ;
   - un fichier `client_app.json` à côté de `config.py` (ignoré par Git) ;
   - `BUILTIN_CLIENT_ID` / `BUILTIN_CLIENT_SECRET` dans `config.py`.

Le secret d'un client « Application de bureau » n'est pas confidentiel au sens de
Google : il est distribué avec le programme et n'importe qui peut l'en extraire.
C'est **PKCE** et le retour sur un port loopback qui protègent l'échange — tous
deux déjà actifs ici. Ce qui se partage réellement, c'est le **quota d'envois
quotidien du projet** : il vaut pour tous les utilisateurs à la fois. Au-delà,
demandez une extension de quota à Google, ou laissez vos utilisateurs passer sur
leur propre projet.
