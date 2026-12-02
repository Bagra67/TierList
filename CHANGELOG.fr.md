# Journal des modifications

[English](CHANGELOG.md) | Français

Tous les changements notables du projet sont consignés dans ce fichier.
Les versions suivent le [Semantic Versioning](https://semver.org/lang/fr/) : voir [docs/technical/releasing.md](docs/technical/releasing.md).

## [1.5.0] - 2026-12-02

### Fonctionnalités

- backend : comptage des redépôts pendant les manches (#555)
- backend : statistiques des parties dans les résultats (#556)
- backend : placements des manches dans l'export des données du compte (#558)
- backend : changements d'avis, temps de décision et redépôts dans le jeu de données (#559)
- frontend : onglet Statistiques sur la page des résultats (#560)

### Corrections

- frontend : explication d'une limite de requêtes renvoyée par l'hébergeur (#548)

### Documentation

- règle de limitation des requêtes de Cloudflare (#549)
- renforcement de la sécurité de PostgreSQL (#551)
- statistiques des parties (#561)

### Maintenance

- PostgreSQL 17 en local et en CI, comme en production (#552)
- deps : 2 mises à jour du groupe backend-minor-patch (#553)
- deps : 18 mises à jour du groupe frontend-minor-patch (#554)

## [1.4.0] - 2026-12-02

### Fonctionnalités

- backend : modèles officiels détenus par le site, avec un verrou temporaire pour les modifier (#506)
- seed : modèles officiels, dont un mis en avant (#507)
- frontend : création, modification, publication et mise en avant des modèles officiels (#509)
- frontend : les choix de TierList mis en avant sur l'accueil et les modèles publics (#510)
- deploy : changement de version sans fermer le port (#513)
- backend : modèles publics gardés en favoris (#516)
- frontend : mise en favori des modèles publics et liste des favoris (#517)
- backend : copie des modèles publics avec mention de leur filiation (#520)
- frontend : copie des modèles publics et affichage de leur filiation (#521)
- backend : le nom d'un ancêtre retiré par la modération est masqué (#532)
- backend : nombre limité de modèles créés par heure et par compte (#533)
- frontend : libellé neutre de filiation et erreur de limite de création de modèles (#535)
- backend : export des données du compte dans un fichier JSON (#537)
- frontend : téléchargement de mes données depuis le panneau des réglages (#538)

### Build & CI

- tests de bout en bout dans l'image Playwright officielle (#505)
- l'image SeaweedFS indiquée dans compose.yaml est démarrée dans le job de bout en bout (#512)
- ajout d'un check e2e qui résume les trois navigateurs (#545)

### Documentation

- documentation des modèles officiels et des choix de TierList (#511)
- déploiement sans interruption (#514)
- favoris des modèles publics (#518)
- copies de modèles et filiation (#522)
- modération de la filiation et limite de création de modèles (#536)
- export des données du compte (#539)
- liens vers les issues du backlog depuis la liste TODO (#544)

### Maintenance

- deps : 5 mises à jour du groupe backend-minor-patch (#499)
- deps : 13 mises à jour du groupe frontend-minor-patch (#500)
- deps : chrislusf/seaweedfs passe de 4.53 à 4.54 (#498)
- deps : react-i18next passe de 17.1.13 à 18.0.2 (#501)
- deps : astral-sh/setup-uv passe de 10.3.3 à 10.4.0 (#526)
- deps : chrislusf/seaweedfs passe de 4.54 à 4.55 (#525)
- deps : 13 mises à jour du groupe frontend-minor-patch (#528)
- deps : 2 mises à jour du groupe backend-minor-patch (#527)
- deps-dev : @testing-library/jest-dom passe de 7.0.1 à 8.0.0 (#529)

## [1.3.0] - 2026-11-20

### Fonctionnalités

- backend : lecture des « j'aime » d'une page de cartes du marketplace (#481)
- frontend : « j'aime » sur les modèles publics depuis les cartes du marketplace (#482)
- backend : liste, restauration et suppression définitive des modèles supprimés (#494)
- frontend : consultation, restauration et suppression définitive des modèles supprimés (#495)

### Corrections

- backend : robots.txt et le sitemap ne restent que cinq minutes en cache (#502)

### Documentation

- « j'aime » depuis les cartes du marketplace et aperçu sur l'accueil connecté (#483)
- agents : une maquette challengée avant tout changement d'interface (#493)
- modèles supprimés de l'espace de modération (#496)

## [1.2.1] - 2026-11-19

### Corrections

- backend : les robots d'indexation lisent l'API dont les pages ont besoin pour s'afficher (#486)

### Documentation

- pourquoi robots.txt ne bloque plus l'API (#487)

## [1.2.0] - 2026-11-18

### Fonctionnalités

- backend : envoi des erreurs à Sentry (#402)
- frontend : envoi des erreurs à Sentry (#404)
- backend : chargement des salles allégé, images masquées par lots et heure du serveur (#417)
- backend : le propriétaire rend un modèle public ou privé (#429)
- seed : quelques modèles publics dans le jeu de données (#430)
- frontend : choix de la visibilité d'un modèle dans l'éditeur (#431)
- backend : ajout des étiquettes de modèle (#450)
- frontend : modification des étiquettes d'un modèle (#451)
- backend : ouverture des pages de modèles publics (#454)
- frontend : page d'un modèle public (#455)
- backend : balises pour les moteurs de recherche, robots.txt et sitemap.xml (#459)
- frontend : un titre pour chaque page et des images d'aperçu des liens (#460)
- backend : créer une salle avec un modèle public (#463)
- seed : salles créées sur les modèles publics d'autres comptes (#464)
- frontend : créer une salle depuis la page d'un modèle public (#465)
- backend : « J'aime » sur les modèles publics (#468)
- backend : pagination de « Mes modèles » (#469)
- backend : liste, recherche et tri du marketplace (#470)
- seed : « J'aime » sur les modèles publics du jeu de données (#471)
- frontend : aimer un modèle public (#472)
- frontend : « Voir plus » sur « Mes modèles » (#473)
- frontend : parcourir les modèles publics (#474)

### Corrections

- frontend : retouches trouvées en testant l'app dans un navigateur (#384)
- salles : distinguer un spectateur sans place d'une salle inconnue (#385)
- frontend : dire tout de suite qu'une salle n'existe pas (#386)
- auth : réponse 204 à un rafraîchissement sans cookie de session (#389)
- frontend : console silencieuse pour les réponses attendues (#390)
- frontend : garder son propre placement quand un événement plus récent de la salle arrive avant (#396)
- backend : présence dans les salles, parties abandonnées et comptes qui partent (#407)
- frontend : canal de la salle maintenu ouvert et deux bugs des fenêtres de jeu corrigés (#408)
- frontend : caches des modèles, cas limites de session et erreurs périmées (#411)
- backend : taille des images envoyées, concurrence de la file des signalements et restes de Sentry (#414)
- frontend : minuteur sur l'horloge du serveur, images masquées par lots, retouches finales allégées (#418)
- frontend : petits bugs d'état et trois manques d'accessibilité (#424)
- frontend : bandeau de l'e-mail masqué quand l'e-mail est confirmé ailleurs (#434)
- frontend : décalage de l'horloge du serveur remis exactement à zéro entre les tests (#448)

### Refactorisation

- backend : nettoyage des fabriques d'erreurs, des constantes et des frontières des services (#421)
- frontend : nettoyage de la couche API et de petits composants (#425)
- frontend : fenêtre de confirmation, listes paginées et lignes de plateau partagées (#426)

### Build & CI

- docs-sync : les tests de bout en bout comptent comme des fichiers de test (#394)
- tests de bout en bout sur Chromium, Firefox et WebKit (#398)
- réglages Sentry transmis aux pods et au build du bundle (#403)

### Documentation

- description des serveurs MCP de la configuration Claude Code (#380)
- seed : bons noms pour les comptes bannis du jeu de données (#383)
- salles : description de room_not_joined à la lecture d'une salle (#387)
- auth : description du 204 d'un rafraîchissement sans cookie de session (#391)
- todo : étapes manuelles mises à jour (#393)
- description des tests de bout en bout (#399)
- description du suivi des erreurs avec Sentry (#405)
- description de la clôture des parties abandonnées, des comptes qui partent et des sockets des bannis (#409)
- description des caches des modèles, des erreurs sans code et des cas limites de session (#412)
- description du contrôle de taille des images et des restes de Sentry (#415)
- description de l'horloge du serveur, des lots de masquage et du chargement allégé des salles (#419)
- liste de tous les codes d'erreur dans le README du backend (#422)
- description des composants partagés du frontend et des petites corrections du lot 6 (#427)
- description de la visibilité des modèles (#432)
- seuls les README restent bilingues (#437)
- le guide des tests ne liste plus chaque test (#438)
- api : description des routes et des schémas dans le schéma OpenAPI (#439)
- décision sur la recherche, le tri et la pagination du marketplace (#449)
- documentation des étiquettes de modèle (#452)
- documentation de la page d'un modèle public (#456)
- documentation de l'indexation par les moteurs de recherche et des aperçus de liens (#461)
- documentation de la création d'une salle avec un modèle public (#466)
- documentation des « J'aime », de la pagination de « Mes modèles » et du marketplace (#475)

### Tests

- frontend : mise en place de Playwright pour les tests de bout en bout et parcours d'un compte (#395)
- frontend : éditeur, partie en direct et petits écrans couverts de bout en bout (#397)
- e2e : le tier glissé est lâché loin du bord de la liste des tiers (#477)

### Maintenance

- claude : ajout des serveurs MCP context7 et playwright (#379)
- deps : astral-sh/setup-uv passe de 10.3.2 à 10.3.3 dans le groupe actions-minor-patch (#371)
- deps : 3 mises à jour du groupe backend-minor-patch (#372)
- deps : 18 mises à jour du groupe frontend-minor-patch (#382)
- deps : 3 mises à jour du groupe backend-minor-patch (#441)
- deps : react-i18next passe de 17.1.12 à 17.1.13 (#444)
- deps : 10 mises à jour du groupe frontend-minor-patch (#442)
- deps : i18next passe de 26.7.1 à 27.1.0 (#445)
- deps : chrislusf/seaweedfs passe de 4.50 à 4.53 (#440)
- claude : ajout d'un skill dependabot-review (#447)
- deps-dev : jsdom passe de 30.1.3 à 31.0.0 (#443)

## [1.1.0] - 2026-11-03

### Fonctionnalités

- backend : ajout du rôle super admin et de son autorisation (#286)
- backend : ajout d'une commande pour donner ou retirer le rôle super admin (#287)
- frontend : ajout de l'espace de modération pour les super admins (#288)
- backend : enregistrement des actions de modération dans un journal (#291)
- backend : liste du journal de modération pour les super admins (#292)
- frontend : affichage du journal de modération (#293)
- backend : ajout d'un script de jeu de données de test réaliste (#297)
- backend : journalisation de chaque étape du jeu de données et de sa progression (#301)
- backend : masquer, réafficher ou supprimer une image en tant que super admin (#307)
- backend : images masquées et supprimées dans le jeu de données (#308)
- frontend : affichage des images retirées (#309)
- backend : liste des derniers envois pour les super admins (#312)
- backend : envois du jeu de données répartis sur 30 jours (#313)
- frontend : revue des derniers envois (#314)
- backend : masquer, réafficher ou supprimer un modèle en tant que super admin (#317)
- backend : modèle masqué dans le jeu de données (#318)
- frontend : affichage des modèles masqués par la modération (#319)
- backend : consultation d'un compte en tant que super admin (#322)
- backend : bannissement temporaire ou définitif d'un compte (#323)
- backend : comptes bannis dans le jeu de données (#324)
- frontend : modération d'un compte depuis sa page (#325)
- frontend : bannissement d'un compte, expliqué à la connexion (#326)
- backend : liste des bannissements passés d'un compte (#344)
- backend : compte au bannissement levé dans le jeu de données (#345)
- frontend : affichage des bannissements passés sur la page d'un compte (#346)
- backend : signalement de contenu depuis un compte ou un navigateur (#349)
- backend : signalements ouverts dans le jeu de données (#350)
- frontend : signalement de contenu depuis les résultats et la salle (#351)
- backend : liste et classement sans suite des signalements ouverts (#354)
- backend : retrait d'un pseudo signalé ou masquage d'une partie (#355)
- backend : signalements fermés et partie masquée dans le jeu de données (#356)
- frontend : traitement des signalements dans l'espace de modération (#357)
- backend : lecture d'un modèle en tant que super admin (#361)
- frontend : affichage d'un modèle depuis la page d'un compte (#362)
- backend : le propriétaire voit les décisions de modération sur son contenu (#365)
- frontend : le propriétaire voit les décisions de modération sur son contenu (#366)

### Corrections

- backend : personne n'est compté absent quand les votes absents sont décochés (#343)

### Performances

- backend : utilisation des apports de Python 3.15 (boto3 paresseux, PKCE sans remplissage) (#264)
- backend : jeu de données de staging avec cinq fois moins de requêtes (#304)

### Refactorisation

- backend : retrait des commentaires qui répètent le code (#332)
- retrait des commentaires qui répètent le code dans les scripts et la CI (#333)
- frontend : retrait des commentaires qui répètent le code (#335)
- backend : dire dans le code ce que disaient les commentaires (#338)
- frontend : dire dans le code ce que disaient les commentaires (#339)
- retrait des derniers commentaires sans justification (#341)

### Build & CI

- remplissage de la base de staging par un workflow manuel (#298)
- docs : skills et agents de Claude Code exclus de la synchro des docs (#374)

### Documentation

- le contenu public passe avant le mode à l'aveugle dans la roadmap (#265)
- produit : conception du jalon 2 (stories, domaine, cycles de vie) (#266)
- documentation de l'identité visuelle Le Plateau (#281)
- produit : écrans du jalon 1 redessinés sur l'identité visuelle (#282)
- vocabulaire validé sur les maquettes du jalon 2 (#283)
- produit : écrans du jalon 2 dessinés sur l'identité visuelle (#284)
- agents : plans avec livrable, PR par couche et passage en « ready » (#285)
- documentation du rôle super admin (#289)
- documentation du journal de modération (#294)
- documentation du jeu de données (#299)
- description des journaux de progression du jeu de données (#302)
- explication des écritures directes du jeu de données (#305)
- documentation de la modération des images (#310)
- documentation de la revue des derniers envois (#315)
- documentation de la modération des modèles (#320)
- documentation de la modération des comptes (#327)
- agents : aucun commentaire par défaut (#331)
- correction des affirmations contredites par le code (#342)
- description des bannissements passés sur la page d'un compte (#347)
- description des signalements de contenu (#352)
- description de la file des signalements (#358)
- description de la page d'un modèle dans l'espace de modération (#363)
- description des décisions de modération montrées au propriétaire (#367)
- description de la configuration Claude Code partagée (#376)

### Tests

- backend : retrait des commentaires qui répètent les tests (#334)
- frontend : retrait des commentaires qui répètent les tests (#336)
- fixer dans les tests ce que disaient les commentaires (#340)

### Maintenance

- claude : hooks, skills et sous-agents Claude Code partagés (#375)

## [1.0.1] - 2026-10-31

### Corrections

- frontend : délai d'attente des tests tenable sur une machine chargée (#257)

### Build & CI

- CI plus rapide, backend d'abord (#249)
- backend : tests lancés en parallèle avec pytest-xdist (#253)

### Documentation

- guide de l'intégration continue (#258)

### Tests

- frontend : fichiers Vitest lancés sans isolation (#255)

### Maintenance

- backend : passage à Python 3.15, celui des nouveaux pods (#260)

## [1.0.0] - 2026-10-30

### Fonctionnalités

- frontend : couleurs de l'identité visuelle (#213)
- frontend : logo, favicon et police de titre (#214)
- nouvelles couleurs par défaut des tiers (#215)
- frontend : nouveau plateau de tiers (#216)
- frontend : présentation de l'accueil et états plus clairs (#218)
- frontend : squelettes de chargement, scène des retouches finales et variantes de panneaux (#221)
- frontend : icônes lucide (#222)
- frontend : aperçu du glisser-déposer sur les plateaux (#227)
- frontend : écran de tour en trois colonnes (#228)
- frontend : panneau latéral des retouches finales et « déplacer ici » (#229)
- votes d'un élément dans les résultats (#230)
- frontend : révélation des résultats (#231)
- frontend : conditions d'utilisation, mentions légales et signalement de contenu (#237)
- frontend : page d'accueil publique (#239)
- frontend : tremblement des retouches finales dans leurs dernières secondes (#244)
- frontend : ajout de plusieurs tuiles image d'un coup (#245)

### Corrections

- i18n : franglais remplacé par un français et un anglais simples (#220)

### Refactorisation

- frontend : cohérence de l'interface (#217)
- frontend : une seule largeur de page pour l'application (#238)

### Documentation

- jalon 1 marqué comme terminé (#234)
- node 26 indiqué comme LTS (#243)

### Maintenance

- deps : astral-sh/setup-uv passe de 10.3.0 à 10.3.2 (#225)
- deps : 17 mises à jour du groupe frontend-minor-patch (#223)
- deps : pillow passe de 12.3.0 à 13.0.0 (#211)
- mises à jour httpx2 et seaweedfs débloquées (#233)
- deps : 6 mises à jour du groupe backend-minor-patch (#226)
- deps : chrislusf/seaweedfs passe de 4.48 à 4.50 (#224)

## [0.6.1] - 2026-10-21

### Corrections

- déploiement : requêtes refusées quand elles arrivent au pod sans passer par le tunnel (#207)

## [0.6.0] - 2026-10-21

### Fonctionnalités

- salles : 10 participants au plus par salle, arrivées bloquées pendant une partie (#156)
- parties : démarrage d'une partie avec sa version figée du template et ses tours (#164)
- parties : placement de l'item en cours, avec son tier et sa position (#170)
- parties : passage au tour suivant par le bouton, le timer ou quand tout le monde a placé (#171)
- frontend : écran de jeu avec le plateau privé et les commandes du room admin (#172)
- parties : cooldown final, terminé par le timer ou par le room admin (#175)
- frontend : écran du cooldown avec le plateau final, les items manqués et la fin immédiate (#176)
- parties : enregistrement de la partie close avec ses joueurs figés (#177)
- salles : fermeture d'une salle (#179)
- salles : fermeture automatique des salles inactives (#180)
- résultats : API des résultats d'une partie close (#182)
- frontend : page des résultats avec l'option des votes absents (#183)
- résultats : lien public des résultats (#184)
- parties : rejouer dans la même salle (#186)
- historique : historique des parties closes d'un compte (#187)
- paramètres : panneau de paramètres dans la barre de navigation (#190)
- déploiement : déploiement sur des pods MineStrator derrière un Cloudflare Tunnel (#193)
- déploiement : redémarrage du pod par l'API du panel MineStrator (#195)
- déploiement : signalement au panel MineStrator quand le pod est prêt (#197)
- légal : page de politique de confidentialité (#203)

### Corrections

- parties : corrections de l'audit des parties (#178)
- auth : liens privés masqués une fois la session terminée (#189)
- images : envoi des images des tuiles avec l'ACL public-read (#199)

### Refactorisation

- frontend : enveloppe commune des dialogues et outils de test séparés (#169)
- backend : types et utilitaires partagés rangés par responsabilité (#166)
- api : réponses construites dans des presenters, alias de dépendances partagés (#167)

### Documentation

- décision de l'hébergement et du déploiement continu (#157)
- domaine du staging : tierlist-staging.ladwein.dev (#194)
- procédure de mise en place du staging et étapes pour la production (#198)

### Tests

- parties : retour à sa place et arrivée pendant une partie (#174)

## [0.5.0] - 2026-10-16

### Fonctionnalités

- backend : API CRUD des templates avec des tiers par défaut (#107)
- frontend : page « Mes templates » avec création et suppression (#117)
- configuration des tiers d'un template (#118)
- modification des tuiles texte d'un template (#119)
- décision et calcul des résultats d'une partie (classement médian, votes absents) (#132)
- images : envoi et compression des images des tuiles vers un stockage S3 (#134)
- templates : images rattachées aux tuiles, avec une limite d'envoi et un nettoyage (#135)
- frontend : envoi et affichage des images des tuiles dans l'éditeur de template (#137)
- templates : version figée du template au démarrage d'une partie (#140)
- salles : création des salles et configuration de leurs réglages (#142)
- frontend : création d'une salle et affichage de son lobby (#143)
- salles : rejoindre une salle avec un compte (#144)
- salles : rejoindre une salle en invité (#145)
- salles : suivi en direct d'une salle par un canal WebSocket, avec la présence (#147)
- salles : retrait ou bannissement d'un participant (#149)

### Corrections

- ci : les événements de labels n'annulent plus la vérification des docs (#116)

### Refactorisation

- backend : modèles des utilisateurs séparés et mixins de modèles adoptés (#115)

### Build & CI

- vérification que les docs bilingues et le guide des tests restent synchronisés (#68)
- précision : le workflow de release est lu depuis develop (#108)

### Documentation

- description du produit, des règles du jeu, des permissions et de la roadmap (#69)
- docs séparées en dossiers produit et technique (#70)
- produit : conception du milestone 1 (user stories, domaine, cycles de vie, déroulé, maquettes) (#73)
- décision du transport temps réel des salles (#122)
- décision de l'envoi, de la compression et du stockage des images des tuiles (#129)
- le démarrage d'une partie renvoie à #91 au lieu de #90 (#141)

### Maintenance

- deps : sqlalchemy passe de 2.1.2 à 2.1.3 dans /backend (#110)
- deps : 7 mises à jour du groupe frontend-minor-patch dans /frontend (#111)
- deps-dev : @types/node passe de 24.19.0 à 26.6.4 dans /frontend (#112)
- passage du runtime à Node 26 (#113)
- frontend : serveur de dev Vite servi sur 127.0.0.1 (#121)
- ouverture des liens de dev dans le navigateur au lancement de dev.sh (#131)
- deps : astral-sh/setup-uv passe de 10.2.0 à 10.3.0 (#150)
- deps : 3 mises à jour du groupe backend-minor-patch dans /backend (#151)
- deps : 12 mises à jour du groupe frontend-minor-patch dans /frontend (#152)

## [0.4.0] - 2026-10-04

### Fonctionnalités

- backend : refus des access tokens émis avant une déconnexion ou une réinitialisation du mot de passe (#56)
- frontend : page « introuvable » pour les adresses inconnues (#61)
- frontend : les erreurs d'affichage sont rattrapées par une error boundary (#62)

### Corrections

- backend : gestion de deux premières connexions Google simultanées (#54)
- backend : suppression des refresh tokens expirés à la connexion (#55)
- frontend : un utilisateur connecté est redirigé hors des pages de connexion (#60)

### Refactorisation

- backend : noms déterministes pour les contraintes de la base (#52)
- frontend : vérification des erreurs d'API mise en commun (#58)
- frontend : mise en page des pages de compte et message d'erreur mis en commun (#59)

### Documentation

- todo : tests de bout en bout prévus avec l'éditeur de tier list (#64)

### Tests

- backend : vérification que les migrations correspondent aux modèles (#51)

### Maintenance

- retrait de la démo Hello World (#57)
- frontend : lint d'accessibilité avec eslint-plugin-jsx-a11y-x (#63)
- frontend : détection des exports, fichiers et dépendances inutilisés avec knip (#65)

## [0.3.0] - 2026-10-03

### Fonctionnalités

- frontend : Tailwind CSS et shadcn/ui comme bibliothèque d'interface (#41)
- frontend : mode sombre (clair / sombre / système) (#42)
- backend : envoi des emails transactionnels par SMTP (#45)
- vérification de l'adresse email par un lien envoyé par email (#46)
- réinitialisation d'un mot de passe oublié par un lien envoyé par email (#48)

### Corrections

- backend : tolérance au décalage d'horloge lors de la vérification des id_token Google (#39)

### Documentation

- CHANGELOG en français, tenu à jour par le script de release (#38)
- todo : retrait des sections terminées (configuration, vérifications, release) (#40)
- todo : charte graphique prévue une fois l'éditeur de tier list en place (#44)

## [0.2.0] - 2026-10-03

### Fonctionnalités

- auth : inscription et connexion par e-mail et mot de passe (#26)
- auth : suppression de son compte par l'utilisateur (#27)
- auth : connexion avec Google (#29)
- api : code d'erreur stable dans chaque réponse d'erreur (#31)
- frontend : interface traduite en anglais (i18n fr / en) (#32)

### Refactorisation

- regroupement des constantes, des réglages et des exceptions (#30)

### Build & CI

- release : `pnpm version` ne vérifie plus que l'arbre de travail est propre (#35)

### Documentation

- agents : pourquoi la suppression automatique des branches fusionnées est désactivée (#25)
- agents : fusion d'une pile de PR avec `gh stack merge` (#34)

## [0.1.0] - 2026-10-02

### Fonctionnalités

- backend : configuration des logs de l'application (#5)
- frontend : données serveur récupérées avec TanStack Query et openapi-fetch (#10)
- backend : toutes les erreurs de l'API dans un format JSON unique (#12)
- backend : sonde de vie /health indépendante de la base de données (#13)
- dev : démarrage de la base de données par les scripts de dev (#14)

### Build & CI

- mise en place de GitHub Actions, du typage, des tests et de Dependabot (#4)
- rapport par test dans le résumé de la CI (#7)
- types d'API du frontend générés depuis le schéma OpenAPI du backend (#8)
- CI lancée sur chaque pull request, y compris les PR empilées (#11)
- recherche de secrets avec gitleaks avant chaque commit et dans la CI (#17)
- vérification des messages de commit avec commitlint (#18)
- versions SemVer calculées à partir des Conventional Commits (#22)
- release : git-cliff lancé depuis la racine du dépôt (#23)

### Documentation

- agents : stratégie de fusion, messages git en anglais et docs bilingues (#3)
- guide des tests (#6)
- agents : suppression des branches de travail une fois fusionnées dans develop (#9)
- vue d'ensemble de l'architecture et clôture de la feuille de route du starter (#19)
- job Secrets ajouté aux vérifications CI obligatoires (#20)
- suppression de la feuille de route du starter, terminée (#21)

### Maintenance

- initialise le monorepo TierList (backend FastAPI + frontend React)
- initialise le starter (Hello World, PostgreSQL, outillage) (#1)
- .editorconfig partagé par tous les éditeurs (#15)
- vscode : configurations de débogage pour FastAPI et Vitest (#16)
