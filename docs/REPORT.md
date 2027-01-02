# TRUSTLENS — Rapport de projet

**Recherche d'images par le contenu appliquée à la détection d'annonces frauduleuses**
Module : Python pour les sciences de données · 2026–2027

---

## 1. Besoin

Un acheteur qui reçoit un lien de boutique ou une capture d'annonce n'a presque aucun moyen de vérifier ce qu'il voit. Les signaux utiles existent, mais ils sont dispersés : l'âge d'un nom de domaine, le prix par rapport au marché, l'ancienneté du vendeur, et surtout **la photo du produit, presque toujours réutilisée depuis un vrai site marchand**.

TRUSTLENS rassemble ces signaux dans un seul rapport, en une seule action : déposer une image, coller un lien, ou saisir l'annonce complète. Le rapport ne dit pas « c'est une arnaque ». Il dit ce qui a été observé, ce qui n'a pas pu l'être, et à quel point l'offre mérite un examen.

La question technique centrale du projet est une question de recherche d'images : **cette photo apparaît-elle ailleurs ?** C'est le problème CBIR (Content-Based Image Retrieval) appliqué à un usage concret.

## 2. Ce que fait l'application

| Écran | Rôle |
| --- | --- |
| Page d'accueil publique | Présente le projet, mène à **Login** / **Register**. Aucune analyse avant connexion |
| Inscription | Vérification humaine (Cloudflare Turnstile) puis lien d'activation envoyé par courriel |
| Connexion | Refusée tant que l'adresse n'est pas confirmée |
| Tableau de bord | Dépôt d'une image ou d'un lien de boutique |
| Verdict | Priorité d'examen, signaux, **liste des annonces où l'image réapparaît**, limites du contrôle |
| Historique | Tous les rapports, avec l'instantané des preuves au moment du contrôle |
| Profil | Nom, courriel (modification = nouvelle activation), mot de passe |
| Administration | Comptes, rapports et catalogue, réservée au personnel |

## 3. Architecture

![Architecture](architecture.svg)

Trois couches, séparées volontairement :

1. **Client** — React + Vite (interface, dépôt d'image, affichage du verdict) et une extension Chrome Manifest V3 qui lit le titre, le prix et l'image d'une page produit et interroge l'API.
2. **API** — Django + Django REST Framework : authentification par jeton, validation des fichiers côté serveur, orchestration des modèles, persistance des rapports.
3. **Intelligence** — deux modules indépendants : *image* (hash perceptif + embeddings MobileNetV2) et *fraude* (classifieur d'annonces, modèle de prix, signaux vendeur et URL), agrégés par un moteur de risque.

Le stockage est PostgreSQL en déploiement, avec un profil SQLite documenté pour un lancement local sans serveur de base de données. Les artefacts de modèles sont des fichiers `joblib` chargés une fois par processus : **aucun entraînement pendant une requête HTTP**.

## 4. Choix techniques et justifications

| Choix | Pourquoi |
| --- | --- |
| **Django + DRF** | Le projet a besoin d'authentification, de permissions, de migrations et d'un ORM ; DRF donne des endpoints validés et testables sans réinventer la validation. Flask aurait demandé d'écrire ces briques. |
| **React + Vite** | Interface en composants, rechargement rapide, build de production vérifié (Vite 7.3.8). |
| **MobileNetV2 pré-entraîné (ImageNet)** | Léger (quelques millions de paramètres), rapide sur CPU, et sa couche finale retirée donne un vecteur de 1 280 dimensions qui décrit l'apparence du produit. ResNet50 aurait été plus lourd sans gain mesurable sur un catalogue de cette taille. |
| **Hash perceptif DCT 64 bits** | Complémentaire de l'embedding : il détecte la *même* photo redimensionnée ou recompressée, là où l'embedding décrit une *ressemblance*. Il est instantané et ne dépend d'aucun modèle. |
| **Similarité cosinus** | Les vecteurs sont normalisés ; le cosinus est borné, interprétable (0,85 = proche), et ne dépend pas de la magnitude. |
| **Signatures calculées à l'ajout du produit** | Une recherche ne relit jamais les images du catalogue : coût constant par requête. |
| **Isolation Forest pour le prix, Random Forest calibré pour le classifieur** | Le premier est non supervisé (aucune étiquette de fraude disponible pour les prix), le second exploite les 1 140 boutiques étiquetées. |
| **Moteur de risque à poids renormalisés** | Les signaux disponibles varient d'une requête à l'autre ; renormaliser évite qu'une donnée manquante soit comptée comme un risque nul. |

## 5. Algorithme de recherche d'image (CBIR)

### 5.1 Côté serveur, à l'ingestion

1. Contrôle du type et de la taille (10 Mo), refus explicite sinon (`400` / `413`). Le contrôle du navigateur est doublé, jamais remplacé.
2. Décodage, orientation EXIF, conversion RVB, garde-fou sur les images démesurées.
3. **Hash perceptif** : image en niveaux de gris 32×32, DCT-II, on garde le bloc 8×8 des basses fréquences, seuil à la médiane → 64 bits, stockés en 16 caractères hexadécimaux.
4. **Embedding** : MobileNetV2 (poids ImageNet), tête de classification remplacée par l'identité, vecteur de 1 280 dimensions normalisé L2.

### 5.2 Côté requête

1. Même prétraitement, mêmes signatures.
2. Comparaison avec chaque produit du catalogue : deux embeddings par image — la photo entière et son centre à 70 % — dont les cosinus sont moyennés, puis distance de Hamming sur le hash et distance sur les tuiles locales.
3. Étiquetage : **même image** si la distance de hash ≤ 6 bits sur 64, ou si le cosinus combiné ≥ 0,90 et la meilleure tuile à ≤ 12 bits ; sinon **visuellement proche** au-dessus du plancher de similarité de 0,55.
4. Tri : mêmes images d'abord, puis similarité décroissante.
5. Message explicite quand rien ne dépasse les seuils : *« cette image n'a pas été trouvée »*, jamais *« cette image est sûre »*.

### 5.3 Pourquoi deux signatures et pas une

Mesures réalisées sur un catalogue de 471 produits réels (photographies sous licence, §5.6) : 150 photos du catalogue sont transformées puis envoyées à la recherche, et on regarde si le produit d'origine est classé premier.

| Transformation | Produit d'origine en tête (sur 150) |
| --- | --- |
| Redimensionnement 50 % + JPEG q70 | 149 |
| Recadrage en coin, 80 % × 80 % | 145 |
| Recadrage central, 70 % × 70 % | 140 |
| Rotation 5° | 147 |
| Miroir horizontal | 150 |
| Niveaux de gris | 150 |
| Collée à 65 % sur une autre photographie | 146 |

Le plancher de similarité est mesuré, pas choisi. Une photographie sans rapport avec le catalogue culmine à **0,46** de similarité contre les 471 produits, alors que deux produits **différents** du catalogue peuvent atteindre **0,90** entre eux : aucun seuil absolu ne sépare parfaitement les deux cas, et c'est le classement par similarité qui décide de l'ordre. Le plancher est donc fixé à **0,55**, au-dessus du bruit (0,45) et en dessous de la copie transformée (0,69 à 0,97).

Le hash, lui, ne survit pas au recadrage : sur le catalogue de démonstration, un redimensionnement + recompression reste à 0 à 2 bits de l'original, mais un recadrage de 20 % déplace le hash d'une médiane de 28 bits. C'est cette constatation qui a motivé l'embedding, puis les tuiles locales et l'embedding centré.

### 5.4 Comparaison des deux modèles d'embedding

Le sujet cite MobileNetV2 et ResNet50 ; les deux sont implémentés et mesurés sur les 24 produits du catalogue (CPU, mêmes transformations) :

| Modèle | Top-1 (redimensionné) | Top-1 (recadré 20 %) | Similarité à soi-même | Marge sur le plus proche autre | Similarité moyenne entre produits différents |
| --- | --- | --- | --- | --- | --- |
| MobileNetV2 (1 280-D) | 1,00 | 1,00 | 0,83 / 0,86 | 0,27 / 0,28 | 0,30 |
| ResNet50 (2 048-D) | 1,00 | 1,00 | 0,85 / 0,90 | 0,25 / 0,31 | 0,26 |

Les deux réseaux retrouvent parfaitement la copie transformée sur ce catalogue : l'exactitude ne les sépare pas. **MobileNetV2 reste le modèle par défaut** (plus léger, plus rapide sur CPU, vecteurs déjà stockés), ResNet50 est disponible par `TRUSTLENS_EMBEDDING_MODEL=resnet50`. Chaque produit mémorise le modèle qui a produit son vecteur, et une recherche ne compare que des vecteurs issus du même modèle. Un catalogue de plusieurs milliers d'articles serait l'expérience qui trancherait.

### 5.5 Performance de la recherche

La comparaison se fait par un **produit matriciel unique** sur des vecteurs normalisés, mis en cache et reconstruits seulement quand le catalogue change. Mesuré sur la même machine, par requête :

| Taille du catalogue | Boucle Python (par produit) | Produit matriciel | Gain |
| --- | --- | --- | --- |
| 24 produits | 0,02 ms | 0,02 ms | — |
| 1 000 produits | 0,73 ms | 0,07 ms | 10× |
| 5 000 produits | 4,37 ms | 0,96 ms | 4,6× |

Le gain réel est plus grand que ces chiffres : l'ancienne boucle relisait aussi les attributs Django et le JSON de chaque vecteur.

Sur le catalogue de 471 produits, une recherche complète (deux embeddings de requête, produit matriciel, tri, phrase) prend 49 à 89 ms selon la transformation, p95 jusqu'à 151 ms. La matrice d'embeddings pèse 2,3 Mo et le processus culmine à 454 Mo, modèle chargé, pour un plafond fixé à 500 Mo : la marge se réduit, et elle est occupée par TensorFlow, pas par le catalogue.

### 5.6 Limites mesurées de la recherche

Le tableau de §5.3 est la mesure de référence, sur 471 produits et 150 requêtes. Le cas du collage était le point faible : **124 / 150** avant l'ajout de l'embedding centré, parce que la photo du produit collée sur un fond étranger est dominée par ce fond. Moyenner la photo entière et son centre ramène le collage à **143 / 150**, sans dégrader les autres transformations (145 à 150 / 150). Le prix est une seconde passe d'embedding par requête : la latence médiane passe de 29–42 ms à 49–89 ms.

Les limites qui restent : un recadrage central très serré (70 %) laisse 10 erreurs sur 150, et deux produits réellement identiques visuellement (deux boîtes du même modèle, deux paires de lunettes semblables) restent indiscernables par embedding — c'est une limite du modèle, pas du seuil. Les embeddings d'objets de la même catégorie se ressemblent.

### 5.7 Cas de similarité entre catégories différentes

Deux produits de catégories différentes peuvent partager une apparence : un flacon de parfum et un vase, une montre et un bracelet, un ordinateur portable et une tablette sur fond blanc. C'est une limite du modèle, pas un défaut d'implémentation : MobileNetV2 décrit une apparence, pas une fonction. La conséquence pratique est assumée : une correspondance visuelle est présentée comme *« visuellement proche »*, avec son score, et seule une correspondance de hash est présentée comme *« même image »*.

## 6. Le signal de réutilisation, et comment il entre dans le verdict

La recherche renvoie une liste de correspondances (produit du catalogue ou rapport antérieur), chacune avec son type, son score et la distance de hash. Le décompte des « mêmes images » alimente le rapport :

- une phrase en clair : *« Cette image apparaît aussi dans 2 autres annonces dans TRUSTLENS »* ;
- un indicateur dans le verdict, qui passe en **HIGH** dès qu'une copie est trouvée ;
- l'explication associée : une photo réutilisée signifie en général que le vendeur n'a pas photographié l'article lui-même.

Le rapport conserve la trace des images comparées et le nombre de correspondances, pour que le verdict reste vérifiable après coup.

## 7. Modèles de fraude

| Signal | Méthode | Sortie |
| --- | --- | --- |
| Annonce (URL + signaux) | Random Forest calibré, 1 140 boutiques étiquetées (CC BY 4.0) | probabilité, seuil 0,5996 ; accuracy 0,917 / F1 0,912 / ROC-AUC 0,982 sur découpage aléatoire, 0,839 / 0,659 / 0,928 sur des TLD jamais vus, 0,911 / 0,811 / 0,973 sur des émetteurs de certificat jamais vus |
| URL seule (nouveau) | Gradient boosting sur la structure d'URL, 7 577 domaines (ScamFerret GPL-3.0, Majestic Million CC BY 3.0, Mendeley CC BY 4.0, OpenPhish) | probabilité ; validation croisée 5 plis groupée par domaine : accuracy 0,860 ± 0,004 (IC 95 % 0,856–0,864), précision 0,826 ± 0,029, rappel 0,673 ± 0,018, F1 0,741 ± 0,012, ROC-AUC 0,904 ± 0,009 ; seuil 0,35 (précision 0,774 / rappel 0,728 / F1 0,750) ; sous-ensemble « e-commerce » seul (1 136 lignes) : accuracy 0,760 ± 0,008, ROC-AUC 0,818 ± 0,021 |
| Prix (anomalie) | Isolation Forest non supervisé, groupes par devise et catégorie | score d'anomalie, comparaison au prix de marché fourni |
| Prix (attente) | Ridge sur TF-IDF de la description, entraîné sur des prix réels (UCI *Online Retail*, CC BY 4.0, 539 361 lignes de vente, 4 022 descriptions distinctes) | prix attendu, fourchette plausible qui s'élargit quand la description est inconnue, écart du prix observé |
| Vendeur | Règles transparentes (âge du compte, nombre d'annonces, signalements) | niveau + faits observés |
| URL | Analyse structurelle hors ligne (IP littérale, identifiants, TLD, longueur) | niveau + indicateurs |
| Image | Hash perceptif + embedding | correspondances + priorité |

Le moteur de risque combine ces signaux avec des poids (classification 0,40 ; prix 0,20 ; vendeur 0,20 ; URL 0,10 ; image 0,10), renormalisés sur les signaux disponibles. Une règle d'escalade explicite existe : prix inférieur d'au moins 70 % au marché **et** (image réutilisée **ou** vendeur de moins de 30 jours) → HIGH, avec la règle enregistrée dans `risk_assessment.escalation_applied`.

Les sorties sont des signaux de tri, pas des preuves. Le rapport le dit à chaque écran.

## 8. Sécurité et comptes

- Mots de passe validés par Django, jetons DRF révoqués au changement de mot de passe.
- Inscription : vérification Turnstile côté serveur (`siteverify`), échec explicite, et **refus par défaut** si le secret n'est pas configuré.
- Activation par lien signé, expirant après 3 jours ; connexion refusée avant activation.
- Le scanner de boutique est le seul composant qui sort sur le réseau : destinations publiques uniquement, connexions épinglées sur les IP résolues, redirections revérifiées, délais courts, taille de page plafonnée.
- Les images déposées ne sont pas stockées : le rapport garde une empreinte et les preuves, pas la photo.
- Les artefacts `joblib` sont du code sérialisé : ne charger que ceux du dépôt ou les vôtres.

## 9. Tests

- **38 tests Django** (`backend.app`) : parcours de compte complet (inscription → refus avant activation → activation → connexion), jeton d'activation invalide, refus Turnstile et comportement *fail-closed*, profil (nom, changement de courriel qui réinitialise la vérification, mot de passe), permissions d'administration, modèle de prix attendu, classifieur d'URL, robustesse des images (fichier qui n'est pas une image, PNG tronqué, catalogue vide, produit ajouté en cours de session), et **réutilisation d'image** : une image du catalogue est retrouvée et fait monter la priorité, une image inconnue n'est pas présentée comme une correspondance, un fichier trop volumineux est refusé.
- Tests unitaires des modules de la couche fraude (`pytest person2_fraud_intelligence/tests`).
- Vérification de bout en bout : application lancée, compte créé, image déposée, verdict et historique capturés en images dans `docs/screenshots/`.
- Build frontend vérifié.

## 10. Reproductibilité

`docs/INSTALL.md` décrit deux installations : SQLite (aucun serveur de base de données) et PostgreSQL. Le catalogue de démonstration s'obtient par `python manage.py seed_demo_catalog`, qui télécharge 24 photos depuis l'API publique DummyJSON et calcule leurs signatures. Le classifieur et le modèle de prix attendu sont livrés entraînés, avec leurs métriques ; les commandes d'entraînement sont documentées.

## 11. Ressources externes

| Ressource | Usage | Licence / provenance |
| --- | --- | --- |
| Fraudulent and Legitimate Online Shops Dataset (Mendeley, DOI 10.17632/m7xtkx7g5m.1) | Entraînement du classifieur | CC BY 4.0 |
| MobileNetV2, poids ImageNet (torchvision) | Embeddings visuels | BSD-3 / poids ImageNet |
| PyTorch, scikit-learn, Pillow, Django, DRF, React, Vite | Bibliothèques | Licences libres respectives |
| DummyJSON (`dummyjson.com`) | Photos du catalogue de démonstration | API publique d'exemple, non livrée dans le dépôt |
| Cloudflare Turnstile | Vérification humaine | Service Cloudflare |

## 12. Limites générales et pistes

1. **Le catalogue reste petit.** Les chiffres de la section 5 valent pour 288 produits réels (photographies sous licence) ; le catalogue de démonstration en compte 24. Un catalogue de plusieurs dizaines de milliers d'articles demanderait un index vectoriel (FAISS) à la place d'une comparaison exhaustive, et les seuils y seraient à re-mesurer.
2. **Le hash n'est pas invariant au cadrage.** Un index multi-échelles ou un détecteur de points d'intérêt (SIFT, ORB) améliorerait la robustesse au recadrage.
3. **Le classifieur décrit des boutiques, pas des annonces.** Ses 0,921 d'accuracy portent sur des URL de boutiques étiquetées, pas sur des annonces isolées.
4. **Le classifieur d'URL est sensible au déséquilibre des classes.** Avec 3 000 domaines populaires ajoutés comme négatifs difficiles, l'exactitude monte (0,833 → 0,862) et la calibration s'améliore nettement (`example.com` passe de 0,65 à 0,17 de probabilité d'arnaque), mais le rappel tombe à 0,70 : le modèle rate une partie des sites frauduleux plutôt que d'accuser à tort. C'est un choix de seuil, pas une fatalité, et il est réglable.
5. **Les chiffres ne sont pas comparables entre les deux classifieurs.** L'ancien (0,921) utilise des signaux de boutique et un découpage aléatoire par ligne, où un même domaine peut se retrouver des deux côtés ; le nouveau (0,833) n'utilise que l'URL et sépare par domaine, ce qui est plus dur et plus honnête. La comparaison « avant/après » porte donc sur la méthode autant que sur les données.
6. **Le classifieur d'annonces ne généralise pas à des populations de boutiques qu'il n'a jamais vues.** La validation croisée groupée par domaine donne 0,922 d'accuracy et 0,918 de F1, mais chaque domaine n'apparaît qu'une fois dans le jeu : ce groupement ne teste donc rien de plus qu'un découpage aléatoire. Mesuré sur des TLD jamais vus, le F1 tombe à **0,659** (rappel 0,601) ; sur des émetteurs de certificat jamais vus, à 0,811. La cause est la composition du jeu : .lt, .ie et .pt y sont à 100 % légitimes et .shop à 84 % frauduleux, si bien qu'un pli « TLD inconnu » demande de classer toute une population nationale d'un seul côté. Neutraliser l'identité de l'émetteur de certificat remonte le F1 sur TLD inconnus à 0,693. Un découpage temporel figure aussi dans le fichier de résultats mais il est marqué invalide : les domaines récents y sont frauduleux à 99 % contre 34 % pour les anciens, il mesurerait le prior de classe, pas le modèle.

7. **Le modèle de prix ne généralise pas aux familles de produits qu'il n'a jamais vues.** Trois protocoles, mesurés sur la même table UCI *Online Retail* (CC BY 4.0) :

| Protocole | R² |
| --- | --- |
| Découpage aléatoire des lignes (protocole publié jusqu'ici) | 0,852 |
| Produits jamais vus, familles déjà vues | 0,581 |
| Familles jamais vues (validation croisée groupée par catégorie, 5 plis) | 0,182 |

Le premier chiffre est flatteur : la même description apparaît dans l'apprentissage et dans le test, et le modèle la mémorise. Le troisième est le seul honnête pour un outil anti-arnaque, qui rencontre chaque jour des familles nouvelles. C'est pourquoi la sortie du modèle est désormais **tempérée par la nouveauté** : la fraction de mots jamais vus rapproche l'attente du prix moyen et **élargit la fourchette** (R² sur familles inconnues : 0,161 sans ce tempérage, 0,182 avec). Le modèle a par ailleurs appris les prix d'un seul marchand britannique de 2011, pas le marché d'aujourd'hui, et le rapport l'indique au lieu de le masquer.
5. **Aucun test d'utilisabilité** n'a été mené ; la lisibilité du verdict est une conception, pas un résultat mesuré.

## 13. Conclusion

Le projet démontre la chaîne complète : dépôt d'image, prétraitement, extraction de caractéristiques par un CNN pré-entraîné, comparaison par similarité, classement, et restitution compréhensible — appliquée à un usage réel, la détection de photos réutilisées dans des annonces douteuses. Ses limites sont mesurées et écrites, ce qui est la partie la plus utile du travail : un système qui annonce ce qu'il ne sait pas vaut mieux qu'un système qui devine.
