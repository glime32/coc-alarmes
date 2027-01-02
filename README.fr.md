<p align="center"><img src="docs/banner-coc-alarmes.png" alt="CoC Alarmes" width="100%"></p>

<p align="center"><img src="https://img.shields.io/badge/platform-Linux%20%2B%20Android-000000?style=flat-square" alt="platform"> <img src="https://img.shields.io/badge/python-3-3776ab?style=flat-square" alt="python"> <img src="https://img.shields.io/badge/Qt-PyQt6-41cd52?style=flat-square" alt="Qt"> <img src="https://img.shields.io/badge/license-MIT-610089?style=flat-square" alt="license"></p>

<p align="center"><a href="README.md">🇬🇧 English version</a></p>

**Ne rate plus jamais la fin d'une amélioration Clash of Clans.** CoC Alarmes lit toutes les améliorations en cours de ton village et transforme chacune en alarme sur le téléphone (le jour) ou en rappel silencieux dans Google Agenda (la nuit), à la seconde près, boosts compris.

<p align="center"><img src="docs/coc-alarmes-accueil.png" width="100%" alt="accueil"></p>

## Ce que ça fait

- **Temps exacts** grâce à l'*export de données* officiel du jeu (Paramètres → Plus de paramètres → Export de données → Copier), lu directement dans le presse-papier du téléphone. Sinon, lecture de l'écran par OCR.
- **Boosts pris en compte** : potion d'ouvrier (×10), snack (×2), potions de recherche et d'animaux, tour de l'horloge, apprenti et assistant (+N sur une amélioration pendant 1 h).
- **Jour / nuit** : ce qui finit quand tu es réveillé devient une alarme dans l'Horloge Samsung, ce qui finit la nuit devient un rappel silencieux dans l'agenda (réglable).
- **Conseils** : te dit s'il vaut mieux boire une potion d'ouvrier maintenant (ou où mettre l'apprenti) pour que plus d'améliorations finissent pendant la journée, et combien de temps tu gagnes.
- **Max HDV** : la date où ton HDV sera au maximum, d'après l'export et les fichiers officiels du jeu, avec la date de fin des ouvriers, du labo et de l'animalerie, les potions que tu comptes boire, et le détail de chaque amélioration (niveaux, durée, date de fin).
- **Frise** des prochaines 48 h, nuits en orange.
- **Mode automatique** : toutes les N minutes (seulement si Clash of Clans est ouvert sur le village et que tu ne touches pas au téléphone), il copie l'export tout seul et met les alarmes à jour.
- Il ne tape jamais que sur un mot attendu, jamais sur « Supprimer », « Acheter », « Gemmes »…

<p align="center"><img src="docs/coc-alarmes-conseils.png" width="100%" alt="conseils"><br><sub>Page Conseils : quand boire une potion d'ouvrier</sub></p>

<p align="center"><img src="docs/coc-alarmes-max-hdv.png" width="100%" alt="max hdv"><br><sub>Page Max HDV : quand tout sera au maximum</sub></p>

## Il faut

- un PC Linux ou Windows. L'AppImage et le zip Windows contiennent tout ; depuis les sources il faut Python 3, `adb` (`android-tools`) et `scrcpy` : son serveur lit le presse-papier du téléphone et envoie l'écran en vidéo, bien plus vite qu'`adb screencap` (~1,2 s par capture), qui reste utilisé en secours ;
- un téléphone Android branché en USB, **débogage USB** activé. Les alarmes passent par l'intent standard `SET_ALARM` ; la suppression des anciennes est faite pour l'Horloge Samsung ;
- en option, Google Agenda (un client OAuth à créer une fois dans Google Cloud Console, l'appli explique comment) ou l'agenda du téléphone.

## Installation

**Télécharger** sur la [dernière version](https://github.com/glime32/coc-alarmes/releases/latest) :

- **Linux :** le fichier `.AppImage`. Rends-le exécutable et lance-le.
- **Windows :** le `windows-x64.zip`. Décompresse-le et lance `coc-alarmes.exe`. Ton téléphone peut demander le pilote USB de son fabricant.

Depuis les sources (Linux) :

```bash
git clone https://github.com/glime32/coc-alarmes
cd coc-alarmes
./install.sh          # crée .venv, installe les dépendances, ajoute un lanceur au menu
./coc-alarmes
```

<p align="center"><img src="docs/coc-alarmes-reglages.png" width="100%" alt="réglages"></p>

Outil de fan non officiel, ni affilié à Supercell ni approuvé par Supercell. Il lit seulement l'export officiel et l'écran, il ne joue jamais à ta place. Polices : Lilita One et Nunito (SIL Open Font License, voir `polices/`).
