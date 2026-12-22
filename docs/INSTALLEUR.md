# Envoyer Cadence à quelqu'un

Un seul fichier à transmettre : **`Cadence-Installeur.exe`**. La personne qui le
reçoit n'a rien à installer, rien à configurer, et n'a pas besoin de droits
administrateur. Elle double-clique, attend, et Cadence s'ouvre dans son
navigateur.

## Fabriquer le fichier

```
python build-installer.py
```

Le résultat est dans `.build/Cadence-Installeur.exe` (environ 11 Mo). C'est ce
fichier, et lui seul, que vous envoyez.

À ne pas confondre avec `build-exe.py`, qui produit `Cadence.exe` : celui-là est
le lanceur de développement et suppose Python et FFmpeg déjà installés.

## Ce que vit la personne qui le reçoit

1. Elle double-clique sur `Cadence-Installeur.exe`.
2. Une fenêtre noire s'ouvre et annonce ce qu'elle va faire : le dossier créé,
   ce qui va être téléchargé, le poids, la durée, comment tout retirer. Rien
   n'est écrit tant qu'elle n'a pas répondu **oui**.
3. Elle répond `O`, et la fenêtre égrène les étapes.
4. Au bout de quelques minutes, son navigateur s'ouvre sur Cadence.
5. Un raccourci **Cadence** apparaît sur son Bureau et dans le menu Démarrer.

La question n'est posée qu'à la première ouverture : ensuite il n'y a plus rien
à installer, seulement l'application à démarrer. Répondre `n` n'installe rien
et referme la fenêtre.

Les fois suivantes, elle clique sur ce raccourci : plus rien n'est téléchargé,
Cadence démarre en quelques secondes.

### La première fois seulement

| Étape | Taille | D'où |
| --- | --- | --- |
| Code de l'application | 2 Mo | embarqué dans l'exe |
| Interpréteur Python 3.12 | 30 Mo | github.com/astral-sh/python-build-standalone |
| FFmpeg | 80 Mo | gyan.dev (ou BtbN en secours) |
| Bibliothèques Python | ~300 Mo | PyPI |
| Modèle de transcription « Rapide » | 150 Mo | Hugging Face |

Soit **environ 550 Mo** et, selon la connexion, cinq à quinze minutes. Une
connexion Internet est nécessaire — de toute façon, Cadence télécharge les
vidéos YouTube, donc elle l'est aussi à l'usage.

Si le téléchargement est coupé en route, il suffit de relancer : les étapes déjà
terminées sont reconnues et reprises telles quelles.

### Où tout cela s'installe

Dans le profil de l'utilisateur, jamais dans `Program Files` :

```
%LOCALAPPDATA%\Cadence\
    Cadence.exe        la copie installée, visée par les raccourcis
    app\               le code, et app\data\ pour les projets
    runtime\python\    l'interpréteur et les bibliothèques
    runtime\ffmpeg\    ffmpeg.exe et ffprobe.exe
```

Rien n'est écrit ailleurs : pas de base de registre, pas de PATH système, pas de
Python installé sur la machine. Le FFmpeg et le Python de Cadence ne servent
qu'à Cadence et n'interfèrent avec aucun autre logiciel déjà présent.

## L'avertissement de Windows

L'exe n'est pas signé par un certificat payant. Au premier lancement, Windows
affiche donc **« Windows a protégé votre ordinateur »**. Prévenez la personne,
sinon elle n'ira pas plus loin :

> Cliquez sur **Informations complémentaires**, puis sur **Exécuter quand même**.

C'est le prix d'un exe non signé, quel qu'en soit le contenu. Pour le faire
disparaître, il faut un certificat de signature de code (Authenticode), de
l'ordre de 200 à 400 € par an.

Certains antivirus regardent aussi de travers les exécutables « onefile », qui se
décompressent dans `%TEMP%` à chaque lancement. C'est inhérent au fait de
n'envoyer qu'un seul fichier.

## Si l'exe refuse de démarrer

```
[PYI-xxxxx:ERROR] Could not create temporary directory!
```

L'exe se décompresse dans un dossier temporaire avant de s'exécuter, et quelque
chose le lui interdit : un antivirus, une stratégie d'entreprise, ou les droits
du dossier depuis lequel il est lancé. **Copiez-le ailleurs** — Bureau,
Téléchargements, Documents — et relancez-le de là.

C'est notamment le cas pour l'exe fraîchement fabriqué dans `.build\` : copiez-le
hors du dossier du projet avant de l'essayer.

## Options

Normalement inutiles, mais pratiques pour dépanner à distance. Depuis une
invite de commandes, dans le dossier où se trouve l'exe :

| Option | Effet |
| --- | --- |
| `--reparer` | revérifie et refait les étapes abîmées, sans toucher aux projets |
| `--desinstaller` | supprime l'installation, après confirmation |
| `--sans-modele` | n'installe pas le modèle de transcription (150 Mo de moins) |
| `--sans-navigateur` | démarre sans ouvrir le navigateur |
| `--oui` | accepte la première installation sans poser la question |

La variable `CADENCE_PORT` change le port si 7860 est déjà pris — mais
l'installeur cherche de lui-même le premier port libre, elle sert rarement.

## Mettre à jour les destinataires

Vous n'avez rien à leur renvoyer. À chaque démarrage, Cadence regarde si une
version plus récente a été **publiée** sur
[github.com/bakeze/cadence](https://github.com/bakeze/cadence) et la propose :

```
  [4/7] Mise a jour
        Version installee : 1.1.0
        Version publiee   : 1.2.0

        Nouveautes :
          - Export en 4K
          - Correction du recadrage sur les vidéos verticales

        Installer cette mise a jour maintenant ? [O/n]
```

Un « oui » télécharge **2,6 Mo** — le code seul. L'interpréteur Python, FFmpeg,
les bibliothèques et le modèle ne bougent pas, et les projets de `app\data\`
non plus. L'opération prend quelques secondes.

Un « non » reporte : cette version-là ne sera plus proposée. Pour revenir
dessus : relancer avec `--maj`.

### Publier une version

Pousser du code ne dérange personne. Tant qu'aucune release n'est créée, les
installations ne voient rien — vous pouvez committer et pousser librement.

```powershell
git push                  # autant de fois que vous voulez, personne n'est notifié
python release.py 1.2.0   # c'est ceci qui propose la mise à jour à tout le monde
```

`release.py` enchaîne tout : il vérifie que l'arbre est propre et que le tag est
libre, écrit `VERSION`, commite, tague, pousse, fabrique l'exe et `payload.zip`,
puis crée la release GitHub avec les deux fichiers. Les notes de version sont
par défaut la liste des commits depuis le tag précédent — `-m "…"` les remplace.

| Commande | Effet |
| --- | --- |
| `python release.py` | affiche la version locale et la dernière publiée |
| `python release.py 1.2.0` | publie, après confirmation |
| `python release.py 1.2.0 -m "Export 4K"` | idem, avec vos propres notes |
| `python release.py 1.2.0 --brouillon` | prépare la release sans la publier |

Le numéro doit être **supérieur** à celui de `VERSION`, sinon rien ne serait
proposé et la commande refuse. La comparaison se fait nombre par nombre :
`1.10.0` est bien postérieure à `1.9.0`.

### Les deux fichiers de la release

| Fichier | Pour qui |
| --- | --- |
| `payload.zip` (2,6 Mo) | les installations existantes, qui se mettent à jour seules |
| `Cadence-Installeur.exe` (11,9 Mo) | les **nouveaux** venus, à qui vous envoyez le fichier |

Un exe envoyé il y a six mois reste valable : à l'ouverture il installe son code
d'époque, constate qu'une version plus récente existe et propose de passer
directement à la dernière. Il ne réinstalle jamais son vieux code par-dessus une
installation plus récente.

### Ce qui n'est pas mis à jour ainsi

Le **lanceur lui-même** (`installer/cadence_setup.py`, compilé dans l'exe). Si
vous en changez — nouvelle étape d'installation, nouvelle option — les
installations existantes gardent l'ancien lanceur. Il faut alors leur renvoyer
l'exe. Le code de l'application, lui, n'a jamais besoin d'être renvoyé.
