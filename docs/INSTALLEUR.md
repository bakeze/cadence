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
2. Une fenêtre noire s'ouvre et égrène six étapes.
3. Au bout de quelques minutes, son navigateur s'ouvre sur Cadence.
4. Un raccourci **Cadence** apparaît sur son Bureau et dans le menu Démarrer.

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

La variable `CADENCE_PORT` change le port si 7860 est déjà pris — mais
l'installeur cherche de lui-même le premier port libre, elle sert rarement.

## Mettre à jour les destinataires

Refabriquez l'exe et renvoyez-le. À l'ouverture, il reconnaît l'installation
existante, remplace le code et garde tout le reste : les projets dans
`app\data\`, la clé d'API, l'interpréteur, FFmpeg et le modèle ne sont pas
retéléchargés. Une mise à jour prend quelques secondes.
