# Cadence — Studio de sous-titres local

**Cadence** transforme une vidéo en vidéo sous-titrée, sans compte, sans cloud et sans envoyer vos fichiers ailleurs. L’interface reprend celle d’AutoSubtitles : la vidéo au centre, la timeline en bas, les styles à droite et un rail d’onglets pour tout régler. Les sous-titres s’affichent mot par mot, avec le mot prononcé surligné.

![Aperçu de Cadence](docs/apercu.png)

## Télécharger

Choisissez ce dont vous avez besoin, téléchargez le fichier, double-cliquez.
**Rien d’autre à installer** : ni Python, ni FFmpeg, ni droits administrateur.

| | Pour quoi faire | Téléchargement |
| --- | --- | --- |
| **Éditeur** | Sous-titrer une vidéo | [Cadence-Editeur.exe](https://github.com/bakeze/cadence/releases/latest/download/Cadence-Editeur.exe) |
| **Clips** | Découper une vidéo longue en Shorts verticaux | [Cadence-Clips.exe](https://github.com/bakeze/cadence/releases/latest/download/Cadence-Clips.exe) |
| **YouTube Automate** | Programmer la publication sur YouTube | [YoutubeAutomate.exe](https://github.com/bakeze/cadence/releases/latest/download/YoutubeAutomate.exe) |
| **Suite** | Les trois | [Cadence-Suite.exe](https://github.com/bakeze/cadence/releases/latest/download/Cadence-Suite.exe) |

Les quatre partagent une même installation : en prendre un deuxième plus tard
n’installe que ce qui manque.

### À l’installation

Windows affiche **« Windows a protégé votre ordinateur »** — le programme n’est
pas signé. Cliquez sur **Informations complémentaires**, puis sur **Exécuter
quand même**.

Une fenêtre noire s’ouvre et **commence par expliquer ce qu’elle va faire** :
le dossier créé, ce qui va être téléchargé, le poids, la durée, et comment tout
retirer. Rien n’est installé avant que vous ayez répondu **oui** à
« Installer maintenant ? ». Répondre **n** ne touche à rien.

Après le oui, l’installation prend 5 à 15 min la première fois, puis votre
navigateur s’ouvre et un raccourci apparaît sur le Bureau.
**Cette fenêtre noire est l’application : la fermer arrête tout.**

Il faut Windows 64 bits, une connexion Internet et environ 1,5 Go d’espace
disque (moins pour l’éditeur seul, bien moins pour YouTube Automate).

### Mises à jour

Automatiques. À chaque démarrage, l’application propose la dernière version
publiée et ne télécharge que le code — quelques mégaoctets, quelques secondes.

## Ce que fait l’application

- **Import vidéo** : MP4, MOV, MKV, WEBM, AVI, M4V, MPEG — jusqu’à 4 Go.
- **Transcription locale** avec Whisper (`faster-whisper`) :
  - détection automatique de la langue ou choix manuel parmi 15 langues ;
  - deux modèles : **Rapide** (base) et **Précis** (small) ;
  - progression en direct et possibilité de relancer.
- **Sous-titres animés mot par mot** :
  - 1 à 8 mots affichés à la fois, au rythme de la voix ;
  - surbrillance du mot prononcé en **bloc coloré** ou en **couleur de texte** ;
  - animations du mot actif : pop, rebond, fondu, glissé, secousse ;
  - minutage précis fourni par Whisper, estimé pour les fichiers SRT importés.
- **13 styles prêts à l’emploi** (voir plus bas), appliqués en un clic.
- **9 polices « display » livrées avec l’application** : Lilita One, Anton, Bangers, Luckiest Guy, Archivo Black, Poppins, Montserrat, Permanent Marker, Bebas Neue — plus les polices du système. Les mêmes fichiers servent à l’aperçu du navigateur et au rendu FFmpeg : **la vidéo exportée est identique à l’aperçu** (voir plus bas).
- **Réglages fins** : taille, couleur, contour et sa couleur, ombre, lueur néon, interlettrage, gras/italique/majuscules, fond opaque, position (haut, milieu, bas, libre), marge et **largeur du bloc de texte** (qui décide des retours à la ligne).
- **Édition directe sur la vidéo** : calque sélectionnable, déplacement à la souris, poignées de redimensionnement et barre d’outils flottante (taille, **liste déroulante des polices**, couleur, position, styles, animation).
- **Timeline** : blocs de sous-titres cliquables, waveform, zoom (`Ctrl + molette` ou les loupes), lecture au ralenti ou accélérée.
- **Liste des sous-titres** : recherche, édition du texte et des timecodes, ajout, duplication, suppression, import **SRT/VTT** et téléchargement du **.SRT**.
- **Annuler / Rétablir** sur le style, les effets et les sous-titres.
- **Effets d’image** : original, noir & blanc, sépia, cinéma, froid, chaud.
- **Export MP4 fidèle** : définition, cadence, rapport d’image, profondeur et colorimétrie de la source conservés ; piste audio recopiée sans ré-encodage quand le format le permet ; quatre niveaux de qualité, dont **Maximale** (CRF 14).
- **Projets récents** sauvegardés localement, avec vignette et waveform.
- **Clips viraux** (voir plus bas) : coller le lien d'une vidéo longue, laisser
  l'application noter les passages, les découper en Shorts verticaux sous-titrés
  avec le visage suivi, puis les programmer sur YouTube.
- **100 % local** : le serveur écoute uniquement sur `127.0.0.1`. La seule
  exception est facultative et déclenchée par vous : l'affinage des clips par
  Claude, qui n'envoie que le texte du transcript.

## Les styles

| Style | Police | Signature |
| --- | --- | --- |
| **AutoSubtitles** | Lilita One | Blanc, gros contour noir, bloc rose sur le mot dit (style par défaut) |
| **Bangers** | Bangers | Jaune italique, contour noir, mot actif en blanc |
| **Street** | Anton | Blanc condensé, ombre portée, mot actif en jaune |
| **Beast** | Luckiest Guy | Jaune cartoon italique, rebond sur le mot actif |
| **Clean** | Poppins | Blanc sobre, sans contour, 4 mots à la fois |
| **Highlight** | Montserrat | Bloc orange derrière le mot dit |
| **Fire** | Anton | Rouge, contour sombre, secousse sur le mot actif |
| **Neon** | Poppins | Turquoise avec halo lumineux |
| **Hype** | Archivo Black | Blanc contourné, bloc rose, rebond |
| **Corporate** | Montserrat | Bloc bleu, fondu, 5 mots à la fois |
| **Karaoke** | Montserrat | Bandeau noir, texte jaune, mot dit en blanc |
| **Marker** | Permanent Marker | Manuscrit, bloc jaune et texte sombre |
| **Impact** | Bebas Neue | Très grand, condensé, bloc jaune |
| **Creator** | Inter | Blanc serré sur deux lignes, mots mis en valeur en rose et en serif italique |

Chaque style reste modifiable : les onglets **Police**, **Animer**, **Mise en page** et **Fond** changent le détail sans perdre le reste.

### Mettre un mot en valeur

Dans le texte d'un sous-titre, trois marqueurs changent l'allure d'un mot sans toucher au reste de la phrase :

| Écrire | Effet |
| --- | --- |
| `*mot*` | le mot prend la couleur d'accent (rose par défaut) |
| `**mot**` | le mot est agrandi |
| `_mot_` | le mot passe en serif italique, dans la couleur d'accent |

Les marqueurs peuvent encadrer plusieurs mots (`*deux mots*`) et n'apparaissent ni dans l'aperçu, ni dans la vidéo, ni dans le fichier SRT. La couleur d'accent et le grossissement se règlent dans l'onglet **Police**.

## L’interface

![Écran d’accueil](docs/accueil.png)

- **Barre du haut** : projet en cours, annuler/rétablir, **Générer** (transcription) et **Exporter**.
- **Centre** : la vidéo, la barre d’outils flottante du calque de texte, la timeline et les commandes de lecture.
- **Panneau de droite** : le contenu de l’onglet actif.
- **Rail de droite** : Sous-titres · Styles · IA · Animer · Police · Mise en page · Fond · Export.

![Onglet Police](docs/police.png)

![Fenêtre d’export](docs/export.png)

## Clips viraux — une vidéo longue, plusieurs Shorts

`http://127.0.0.1:7860/clips.html` (carte **Clips viraux** du hub, touche `2`)

C'est l'équivalent local d'OpusClip. Vous collez un lien, l'application trouve
les passages qui ont le plus de chances de marcher, les découpe en Shorts
verticaux sous-titrés, puis les dépose programmés dans YouTube Automate.

### Les quatre étapes

1. **La vidéo** — un lien YouTube, Vimeo, Twitch, Dailymotion… (tout ce que gère
   `yt-dlp`), ou un fichier de votre disque. Le bouton **Vérifier le lien** lit
   le titre et la durée sans rien télécharger.
   Seule la **bande son** est récupérée d'abord — six mégaoctets au lieu de
   soixante — et l'image se télécharge en tâche de fond pendant que vous triez
   les passages. Si la vidéo porte déjà des sous-titres (c'est le cas de la
   quasi-totalité de YouTube), ils sont repris avec leur **minutage au mot** :
   la transcription n'a pas lieu du tout.
2. **Ce que vous cherchez** — le palier de durée (moins de 30 s, 30 à 60 s,
   60 à 90 s, plus de 90 s, ou automatique), le nombre de passages à proposer,
   et un **angle** facultatif : quelques mots-clés qui font remonter les passages
   qui en parlent, et redescendre les autres.
3. **Les passages retenus** — chacun avec sa **note de viralité sur 99** et ses
   quatre sous-notes. Le titre, les hashtags et la sélection se modifient sur
   place ; **Revoir ce passage** le relit dans la vidéo d'origine avant de
   découper.
4. **Programmer la publication** — les clips sont exportés avec leurs
   sous-titres incrustés, copiés dans le dossier `videos/` de YouTube Automate,
   et leurs dates de publication sont calculées à partir de la première date,
   de l'heure et du **rythme** que vous choisissez.

### Le rythme de publication

Deux champs, qui se combinent :

| Champ | Ce qu'il règle |
| --- | --- |
| **Clips par jour** | combien de clips partent dans la même journée (1 à 10) |
| **Tous les … jours** | l'écart entre deux journées de publication (1 à 30) |

« 3 clips par jour » et « tous les 2 jours » donnent donc trois Shorts le lundi,
trois le mercredi, et ainsi de suite. Laisser **1** dans les deux champs revient
au comportement d'avant : un clip par jour.

Quand plusieurs clips partagent une journée, ils sont **étalés entre l'heure
choisie et 21 h**, sans jamais se suivre à moins d'une demi-heure : à partir de
8 h 30, trois clips sortent à 8 h 30, 14 h 45 et 21 h. Si l'heure de départ est
déjà tardive, l'écart retombe à trente minutes et la série déborde sur la
soirée.

La ligne sous les champs annonce les heures exactes et la durée que le lot
occupera — inutile de deviner ce que le réglage va produire.

La découpe sort **deux fichiers par clip, en un seul passage FFmpeg** :

* le **Short fini**, sous-titres incrustés en **Bebas Neue**, directement
  regardable avec le bouton ▶ **Voir** et publiable tel quel ;
* le clip recadré **sans sous-titres**, qui reste la source éditable.

Les deux partagent le décodage et le recadrage ; seul l'encodage est fait deux
fois. Chaque clip est un **projet Cadence à part entière** : le bouton
**Éditer** l'ouvre dans l'éditeur habituel, où la police, les couleurs,
l'animation et le texte se retouchent comme sur n'importe quelle vidéo.

### Les sous-titres des clips

Ils reprennent les couleurs et l'animation du style de la vidéo source, avec une
géométrie et une police choisies pour le 9:16 :

| Réglage | Valeur | Pourquoi |
| --- | --- | --- |
| Police | **Bebas Neue** | Condensée à capitales : elle tient beaucoup plus de mots par ligne qu'une grasse arrondie, ce qui compte sur une image deux fois moins large que haute. |
| Taille | 68 | `build_ass` raisonne dans un repère de 1080 pixels de haut : le réglage du format paysage donnerait des mots deux fois trop gros sur une image verticale. |
| Largeur du bloc | 84 % | |
| Marge basse | 300 | Place le texte à 28 % du bas, au-dessus de l'interface de YouTube. |

Tout cela se change clip par clip dans l'éditeur, ou pour tous les clips à venir
en modifiant `VERTICAL_STYLE_OVERRIDES` dans `app.py`.

### Comment un passage est noté

La note vient de quatre mesures, pondérées comme chez OpusClip — l'accroche
compte plus que tout le reste :

| Sous-note | Ce qu'elle mesure | Poids |
| --- | --- | --- |
| **Accroche** | les trois premières secondes : question directe, impératif, chiffre, négation universelle, adresse au spectateur, énergie de la voix. Une ouverture molle (« donc… », « et puis… ») est pénalisée. | 36 % |
| **Rythme** | débit de parole (2,3 à 3,6 mots par seconde en français), silences internes, fin sur une phrase terminée, variation d'énergie. | 24 % |
| **Valeur** | densité de mots porteurs, diversité lexicale, marqueurs d'explication (« parce que », « voici », chiffres), moins les tics de langage. | 20 % |
| **Sujet** | thèmes qui portent sur les formats courts, adresse directe, et vos mots-clés s'il y en a. | 20 % |

Les bornes d'un clip tombent toujours sur une **frontière de phrase**, élargie
vers le silence le plus proche : un clip ne commence ni ne finit au milieu d'un
mot. Les passages qui se recouvrent sont écartés, le meilleur l'emporte.

> Les lexiques sont écrits pour le **français**, avec les tournures anglaises les
> plus courantes en complément. Sur une vidéo dans une autre langue, le
> classement reste utilisable mais les titres générés valent moins : c'est
> précisément ce que l'affinage par l'IA corrige.

### Affiner avec l'IA (facultatif)

Le bouton **Affiner avec l'IA** envoie le **texte** des passages — jamais la
vidéo, jamais l'audio, jamais un fichier — à Claude, qui les renote et réécrit
les titres, les descriptions et les hashtags, avec une phrase expliquant
pourquoi un passage marche ou non.

Il faut pour cela deux choses, et l'interface dit toujours laquelle manque.

**1. Le paquet Python**, une fois pour toutes :

```powershell
python -m pip install "anthropic>=0.70"
```

**2. Une clé d'API**, à coller dans le bouton **Réglages** en haut de la page.
Elle est enregistrée dans `data/settings.json` — un dossier déjà exclu de Git —
et survit aux redémarrages. Le champ affiche ensuite la clé masquée
(`sk-ant-api…0000`) et un bouton **Effacer**.

La clé s'obtient sur **[console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys)**.
Attention : il s'agit d'un compte **Console** avec des crédits, **distinct d'un
abonnement Claude Pro ou Max** — un abonnement claude.ai ne donne pas accès à
l'API et ne fournit pas de clé.

Si vous préférez ne rien écrire sur le disque, la variable d'environnement
`ANTHROPIC_API_KEY` et le profil créé par `ant auth login` restent reconnus. La
clé des réglages l'emporte quand les deux existent, et l'interface indique
laquelle sert.

Sans clé ni paquet, le bouton reste grisé et affiche ce qui manque : **tout le
reste de l'application fonctionne sans rien envoyer nulle part.**

### Le fichier de réglages

```json
{
  "anthropic_api_key": "sk-ant-...",
  "refine_model": "claude-opus-5"
}
```

`data/settings.json` est écrit par l'interface, mais reste modifiable à la main.
`refine_model` n'a pas de contrôle dédié : changez-le ici pour utiliser un autre
modèle. Le fichier n'est jamais envoyé nulle part et n'est pas suivi par Git.

### Le format vertical

| Mode | Ce qu'il fait |
| --- | --- |
| **Automatique** *(par défaut)* | Décide passage par passage, en trois temps. **Du texte à l'image** (diapositive, partage d'écran) → image entière : un cadre 9:16 y couperait les mots. **Un visage bien présent** → recadrage qui suit la personne. **Ni l'un ni l'autre, mais du mouvement** → recadrage sur ce qui bouge, c'est quelqu'un de trop loin pour être détecté. Le texte l'emporte sur le visage, sauf quand celui-ci occupe plus de la moitié du passage : perdre des mots est irréparable, une image entière n'est que moins percutante. |
| **Suivi du visage** | OpenCV repère le visage trois fois par seconde, la trajectoire est lissée puis traduite en panoramiques pour FFmpeg. Le cadre se verrouille tant que la personne ne sort pas d'une zone morte de 6 %, ce qui évite le tremblement. |
| **Recadrage centré** | fenêtre 9:16 fixe au centre de l'image. |
| **Entier sur fond flou** | l'image entière est réduite et posée sur une copie agrandie et floutée d'elle-même. Pour forcer ce rendu sur tout le clip. |
| **Format d'origine** | aucun recadrage : le clip garde le format de la source. |

Les clips sortent en **1080 × 1920**. Les sous-titres reprennent le style de la
vidéo source, avec une géométrie adaptée au 9:16 : taille réduite de moitié —
`build_ass` raisonne dans un repère de 1080 pixels de haut, donc le même nombre
donnerait des mots deux fois trop gros sur une image verticale — et bloc de
texte remonté à 28 % du bas, au-dessus de l'interface de YouTube.

### Durée des clips

Les Shorts, Reels et TikTok sont taillés pour **15 à 60 secondes**. Les paliers
« 60 à 90 s » et « plus de 90 s » existent pour d'autres usages, mais ils
produisent des clips que l'audience abandonne, et leur découpe prend
proportionnellement plus longtemps : une vingtaine de clips de 80 secondes
représentent près d'une demi-heure d'encodage. L'interface le signale quand vous
choisissez un de ces paliers.

### Vitesse

Trois choses déterminent le temps que ça prend :

| Étape | Ce qui la rend rapide |
| --- | --- |
| Transcription | Les **sous-titres déjà publiés** avec la vidéo, repris tels quels avec leur minutage au mot. Sur une conférence de 41 minutes : 11 secondes, contre une dizaine de minutes pour Whisper — et le texte est plus propre. Whisper ne sert que si la vidéo n'a aucun sous-titre, ou pour un fichier local. |
| Téléchargement | L'audio d'abord, l'image en parallèle. Les passages s'affichent sans attendre la fin. |
| Encodage | L'**encodeur matériel** de la machine (Intel Quick Sync, NVIDIA NVENC ou AMD AMF), détecté au démarrage par un test réel — FFmpeg annonce les trois même quand le matériel est absent. Environ deux fois plus rapide que le processeur. L'encodeur retenu est affiché dans l'atelier. À défaut, `libx264` prend le relais. |

### Ce que ça demande

- **yt-dlp à jour** : YouTube change ses protections souvent. Une version de
  plus de quelques mois échoue avec `HTTP Error 403: Forbidden`. Le remède est
  toujours le même : `python -m pip install -U yt-dlp`.
- **OpenCV** pour le suivi du visage. Sans lui, le recadrage est centré et
  l'interface le dit.
- **YouTube Automate démarré et connecté** pour l'étape 4. L'état du service est
  affiché en haut de l'étape, avec la raison exacte quand quelque chose manque.

## Les deux outils

Le même lanceur démarre deux applications indépendantes :

| Outil | Adresse par défaut | Rôle |
| --- | --- | --- |
| **Cadence** | `http://127.0.0.1:7860` | Studio de sous-titres (ce dossier) |
| **YouTube Automate** | `http://127.0.0.1:8787` | File d’attente et programmation des Shorts |

YouTube Automate vit dans son propre dossier (`%USERPROFILE%\Youtube_Automate`) avec ses propres dépendances : FastAPI et les bibliothèques Google, là où Cadence utilise Flask et `faster-whisper`. Ces deux jeux de dépendances sont souvent installés sur des Python différents, le lanceur choisit donc **un interpréteur par service**.

Si le dossier est absent ou si aucun Python n’a ses dépendances, Cadence démarre seul et la carte YouTube Automate est affichée en grisé avec la raison.

Variables d’environnement reconnues par le lanceur, toutes optionnelles :

| Variable | Effet |
| --- | --- |
| `CADENCE_YT_DIR` | Dossier de YouTube Automate si ce n’est pas `%USERPROFILE%\Youtube_Automate` |
| `CADENCE_PORT` / `CADENCE_YT_PORT` | Ports souhaités (défaut `7860` et `8787`) |
| `CADENCE_NO_YT` | Ne démarre que Cadence |
| `CADENCE_NO_BROWSER` | N’ouvre pas le navigateur |

Pour arrêter les deux services, fermez la fenêtre noire ou faites `Ctrl+C`.

> Le premier lancement d’une transcription peut télécharger le modèle Whisper depuis Hugging Face (environ 145 Mo pour `base`, 484 Mo pour `small`). Une connexion est nécessaire uniquement pour ce téléchargement. Sur cette machine, les deux modèles sont déjà en cache.

## Utilisation

1. **Importer** — cliquez sur la carte d’import ou glissez-déposez une vidéo.
2. **Transcrire** — onglet **IA** : choisissez la langue, le modèle et le nombre de mots affichés, puis **Générer les sous-titres**. Le bouton **Générer** de la barre du haut fait la même chose.
3. **Styliser** — onglet **Styles** : un clic sur une carte applique police, couleurs, contour et surbrillance. Affinez ensuite dans **Police**, **Animer**, **Mise en page** et **Fond**.
4. **Éditer** — onglet **Sous-titres** : corrigez le texte et les timecodes, ajoutez ou supprimez des segments, importez un SRT existant.
5. **Exporter** — onglet **Export** ou bouton **Exporter**, choisissez la qualité, puis téléchargez le MP4 une fois le rendu terminé.

### Raccourcis clavier

| Raccourci | Action |
| --- | --- |
| `Espace` | Lecture / pause |
| `←` / `→` | Reculer / avancer de 5 secondes |
| `Ctrl+Z` / `Ctrl+Y` | Annuler / rétablir |
| `Ctrl+E` | Ouvrir l’export |
| `N` | Ajouter un sous-titre au timecode courant |
| `Ctrl + molette` | Zoomer la timeline |
| `Échap` | Fermer une fenêtre |

## Fichiers et confidentialité

Tout est stocké dans le dossier `data/` :

```text
data/
├── settings.json        (clé d'API, modèle d'affinage)
└── projects/
    └── <identifiant>/
        ├── source.mp4
        ├── audio.wav
        ├── thumbnail.jpg
        ├── waveform.png
        ├── subtitles.ass
        ├── fonts/            (la police du projet, copiée pour FFmpeg)
        ├── project.json
        └── exports/
```

- Aucun fichier n’est envoyé vers un serveur distant.
- Les modèles Whisper sont exécutés sur le processeur local.
- La suppression d’un projet depuis l’accueil efface son dossier et ses exports.
- Pour sauvegarder un projet, copiez son dossier ou téléchargez la vidéo exportée.

## Pourquoi l’export est identique à l’aperçu

L’aperçu est dessiné par le navigateur, l’export par FFmpeg/libass : quatre détails les font diverger si on n’y prend pas garde. Cadence les traite tous.

1. **Les polices livrées portent un nom unique** (`Cadence Lilita One`, `Cadence Montserrat`…). Sans ce préfixe, FFmpeg charge la police du même nom **installée sur la machine** — un Montserrat Regular au lieu du Montserrat ExtraBold livré — et l’export change de graisse et de largeur. Les noms affichés dans l’interface restent les noms usuels.
2. **La taille est convertie.** Le navigateur dimensionne une police par son cadratin ; libass la dimensionne pour que `usWinAscent + usWinDescent` occupe la taille demandée. Selon la police, l’écart va de 10 % à 40 %. Cadence lit ces métriques dans le fichier de police et corrige la taille écrite dans le fichier ASS.
3. **La position est explicite.** Chaque ligne est posée avec `\an5\pos(x, y)` calculé comme le fait le calque HTML (boîte de 1,17 em, marge depuis le bas), au lieu de laisser libass appliquer sa propre interligne.
4. **La surbrillance n’est pas calculée.** Cadence écrit deux lignes ASS jumelles — même police, même taille, mêmes marges, même animation. La première ne porte que la boîte (`BorderStyle=3`, invisible sauf derrière le mot actif), la seconde porte le texte. C’est donc libass qui place la boîte, exactement là où il dessine le mot, même pendant une animation. Une troisième ligne, floutée, sert de halo pour la lueur néon.

Résultat mesuré sur l’image : même police, même graisse, largeur à 3 % près, position verticale à 7 px près sur une image de 1080 pixels de haut.

> Si vous ajoutez une police dans `web/fonts/`, renommez sa famille interne (préfixe `Cadence`) pour éviter toute collision avec une police installée, puis ajoutez-la à la liste `FONTS` de `app.py` et un `@font-face` dans `web/styles.css`.

## Modèles Whisper

Cadence cherche les modèles dans cet ordre :

1. `models/faster-whisper-base` ou `models/faster-whisper-small` dans le dossier de l’application ;
2. le cache Hugging Face (`%USERPROFILE%\.cache\huggingface\hub`) ;
3. un téléchargement automatique via `faster-whisper`.

Pour utiliser un dossier de modèles personnalisé :

```powershell
$env:CADENCE_MODEL_DIR = "D:\mes-modeles"
```

Le dossier doit contenir `faster-whisper-base` ou `faster-whisper-small` avec les fichiers `model.bin`, `config.json`, `tokenizer.json`, etc.

Si le téléchargement automatique est bloqué, téléchargez le modèle manuellement :

```powershell
huggingface-cli download Systran/faster-whisper-base --local-dir models/faster-whisper-base
```

## Dépannage

| Problème | Solution |
| --- | --- |
| `No module named faster_whisper` | Utilisez Python 3.11/3.12 et `pip install -r requirements.txt`. |
| `FFmpeg introuvable` | Installez FFmpeg et vérifiez `ffmpeg -version` dans un nouveau terminal. |
| La transcription reste sur « Préparation » | Le modèle est probablement en cours de téléchargement, ou le réseau est bloqué. Essayez le modèle `base`. |
| Aucun sous-titre détecté | Vérifiez que la vidéo a bien une piste audio et que le volume n’est pas muet. |
| La police n’apparaît pas dans l’export | Vérifiez que le fichier existe dans `web/fonts/` : c’est lui qui est copié dans `data/projects/<id>/fonts/` pour FFmpeg. |
| L’export ne ressemble pas à l’aperçu | Rouvrez le projet : les anciens projets sont migrés vers les polices renommées au premier enregistrement. |
| L’export est long | L’encodage CPU dépend de la durée et de la résolution. Choisissez la qualité **Rapide** pour aller plus vite. |
| Le port est occupé | Cadence choisit automatiquement un port voisin et l’affiche dans la console. |
| `HTTP Error 403: Forbidden` au téléchargement d’un lien | `yt-dlp` est trop ancien. `python -m pip install -U yt-dlp`, puis relancez. |
| « Aucun passage assez autonome n’a été trouvé » | La vidéo est trop courte pour le palier demandé, ou les mots-clés ne correspondent à rien. Prenez un palier plus court ou videz le champ **Angle**. |
| Les clips durent plus d’une minute | Vous avez choisi un palier long. Reprenez l’analyse avec « Moins de 30 s » ou « 30 à 60 s ». |
| Le texte d’une diapositive est coupé | Vous êtes en mode **Suivi du visage**. Repassez en **Automatique**, qui détecte le texte à l’image et montre alors le plan entier. |
| L’orateur est minuscule dans le cadre | Le passage a été classé « texte à l’écran ». Forcez **Suivi du visage** pour ce lot de clips. |
| Le recadrage ne suit personne | OpenCV est absent (`python -m pip install opencv-python`), ou aucun visage n’est détecté de face dans le passage. Le cadre reste alors centré. |
| **Affiner avec l’IA** est grisé | Le libellé sous le bouton dit ce qui manque : le paquet `anthropic` à mettre à jour, ou la clé d’API à coller dans **Réglages**. |
| « Une clé Anthropic commence par sk-ant- » | La clé a été tronquée au copier-coller, ou vient d’un autre fournisseur. Recopiez-la entière depuis [console.anthropic.com](https://console.anthropic.com/settings/keys). |
| « YouTube Automate répond, mais signale une erreur » | Son interface affichera la cause. Un redémarrage du service règle le plus souvent un `token.json` verrouillé. |
| `Cadence.exe` ne démarre pas | Vérifiez que le dossier `.cadence` est bien à côté de l’exe ; sinon relancez `python build-exe.py`. |
| La vidéo ne se lit pas | Le navigateur doit prendre en charge le codec. Convertissez la vidéo en H.264/AAC avec FFmpeg. |

## Développement

### Installer les sources

```powershell
winget install Gyan.FFmpeg          # si `ffmpeg -version` ne répond pas
python -m pip install -r requirements-clips.txt
python app.py --port 7860
```

Python **3.11 ou 3.12**. Python 3.14 ne convient pas encore : certaines
dépendances de `faster-whisper` n'ont pas de roue pour cette version.

`requirements.txt` est le socle (éditeur) ; `requirements-clips.txt` y ajoute
OpenCV et yt-dlp ; `youtube/requirements.txt` est celui de YouTube Automate.

### Publier une version

```powershell
python release.py            # affiche la version locale et la dernière publiée
python release.py 1.2.0      # tag, push, fabrique les 4 exe, crée la release
```

Pousser du code ne déclenche rien chez les utilisateurs — seule une release le
fait. Détails dans [`docs/INSTALLEUR.md`](docs/INSTALLEUR.md).

### Les fichiers

```text
VERSION                version courante : source unique, comparée aux releases
installer/             installeur autonome : Python, FFmpeg, mise à jour, 4 éditions
build-installer.py     fabrique les 4 exe (.build/)
release.py             publie une version : tag, release GitHub, mise à jour des postes
Cadence.exe            lanceur de développement (+ dossier .cadence)
launcher.py            source de ce lanceur
build-exe.py           fabrique Cadence.exe
app.py                 API Flask, transcription, génération ASS, rendu FFmpeg
config.py              réglages persistants (clé d'API) dans data/settings.json
encoder.py             détection de l'encodeur matériel (Quick Sync, NVENC, AMF)
viral.py               détection et notation des passages viraux
reframe.py             suivi du visage et recadrage 9:16
pipeline.py            téléchargement par lien (yt-dlp), découpe des clips
publish.py             pont vers YouTube Automate
web/hub.html           page de choix entre les outils
web/index.html         interface de l'éditeur
web/styles.css         design de l'éditeur
web/app.js             interactions de l'éditeur
web/clips.html         atelier de clips viraux
web/clips.css          design de l'atelier
web/clips.js           interactions de l'atelier
web/fonts/             polices display livrées (aperçu + export)
web/favicon.svg        icône
youtube/               YouTube Automate (FastAPI, OAuth Google, file d’attente)
demo/                  vidéo de démonstration + SRT d’exemple
data/                  projets et exports (créé au lancement)
```

YouTube Automate embarque son propre identifiant OAuth : l’utilisateur clique
sur **Connecter**, autorise dans la fenêtre Google, et c’est tout — plus de
projet Google Cloud à créer. L’identifiant est injecté à la compilation
(`YTA_CLIENT_ID` / `YTA_CLIENT_SECRET`, `youtube/client_app.json` ou les
constantes de `youtube/config.py`) et n’est pas dans le dépôt ; voir « Pour qui
compile l’application » dans `youtube/README.md`. Qui préfère son propre projet
dépose son `client_secret.json` depuis l’interface : il prend alors le pas sur
l’identifiant embarqué.

Reconstruire le lanceur après une modification de `launcher.py` :

```powershell
python build-exe.py
```

PyInstaller refuse de tourner dans l’Anaconda de cette machine (le paquet obsolète `pathlib` y est installé). Le build se fait donc depuis un environnement isolé, créé une fois pour toutes :

```powershell
python -m venv .build\venv
.build\venv\Scripts\python.exe -m pip install pyinstaller pillow
.build\venv\Scripts\python.exe build-exe.py
```

L’exe ne contient pas l’application : il appelle `app.py` avec le Python de la machine, donc il n’est pas à refaire quand le code de Cadence change. Il est construit en mode « dossier » (`Cadence.exe` + `.cadence/`) car un exe auto-extractible se décompresse dans `%TEMP%` à chaque lancement, ce que l’antivirus de Windows bloque sur cette machine.

L’application n’a pas de build front-end : le HTML/CSS/JS est servi directement par Flask, ce qui évite Node.js et garde le lancement simple.

## Démo incluse

Le dossier `demo/` contient :

- `cadence-demo.mp4` : une vidéo d’exemple de 23 secondes, avec une voix off française ;
- `sous-titres-exemple.srt` : les sous-titres correspondants, à importer pour tester l’éditeur.

## Licence

Le code de Cadence est fourni sous licence MIT. Les modèles Whisper et FFmpeg conservent leurs licences respectives. Les polices livrées dans `web/fonts/` proviennent de Google Fonts et sont distribuées sous **SIL Open Font License 1.1**.
