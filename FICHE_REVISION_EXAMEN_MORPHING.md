# Fiche de révision — Photographie algorithmique / Morphing

> Objectif : réviser **toute la théorie importante** du TP de morphing pour l’examen, avec un focus sur les concepts, les formules, les choix méthodologiques, les avantages/inconvénients et les pièges classiques.  
> Hypothèse raisonnable : l’examen portera surtout sur le **principe des méthodes**, leur comparaison, et l’analyse de résultats, plus que sur l’implémentation détaillée.

---

## 1. Idée générale du morphing

Le **morphing** consiste à transformer progressivement une image source $I_1$ en une image cible $I_2$.

Il y a en pratique **deux transformations simultanées** :

- une transformation de la **géométrie** (forme, position des éléments de l’image) ;
- une transformation de la **photométrie** (couleur, intensité, texture apparente).

On sépare donc souvent le problème en deux parties :

1. **Warping géométrique** : on déforme les deux images vers une géométrie intermédiaire.
2. **Dissolve / cross-dissolve** : on mélange les intensités/couleurs des deux images déjà alignées.

### Formule conceptuelle

Pour une valeur de temps $t \in [0,1]$ :

- $t=0$ : on retrouve l’image 1 ;
- $t=1$ : on retrouve l’image 2 ;
- $0<t<1$ : on obtient une image intermédiaire.

On note souvent :

- **warp fraction** : quantité de déformation géométrique ;
- **dissolve fraction** : quantité de mélange photométrique.

Dans le cas le plus simple :

$$
I_t = (1-t) \cdot W_1(t) + t \cdot W_2(t)
$$

où :

- $W_1(t)$ est l’image 1 déformée vers la forme intermédiaire ;
- $W_2(t)$ est l’image 2 déformée vers cette même forme intermédiaire.

---

## 2. Pourquoi un simple fondu ne suffit pas

Un **fondu enchaîné** simple mélange uniquement les couleurs :

$$
I_t(x,y) = (1-t) I_1(x,y) + t I_2(x,y)
$$

Problème : si les objets ne sont pas déjà alignés spatialement, on obtient :

- du **ghosting** (double contour) ;
- des superpositions floues ;
- une transition peu naturelle.

Conclusion : un bon morphing nécessite **d’abord** un alignement géométrique.

---

## 3. Rôle des points correspondants

Le morphing repose sur des **correspondances** entre structures homologues dans les deux images.

Exemples de points correspondants sur des visages :

- coins des yeux ;
- extrémités de la bouche ;
- pointe du nez ;
- contour du visage ;
- menton ;
- sourcils.

### Principe

Si un point $p_i^{(1)}$ de l’image 1 correspond à un point $p_i^{(2)}$ de l’image 2, alors sa position intermédiaire est :

$$
p_i(t) = (1-t)p_i^{(1)} + t p_i^{(2)}
$$

C’est une **interpolation linéaire** des coordonnées.

### Pourquoi ces points sont essentiels

Ils définissent :

- la structure géométrique à préserver ;
- comment les parties du visage doivent se déplacer ;
- la qualité du morphing final.

### Si les points sont mal placés

On observe :

- déformations localement absurdes ;
- yeux qui glissent ;
- bouche tordue ;
- plis ou triangles inversés ;
- instabilité visuelle.

### Règles de bonne pratique

- Les points doivent être **dans le même ordre** dans les deux images.
- Ils doivent décrire des **éléments sémantiquement identiques**.
- Ils doivent être plus denses dans les zones très structurées (yeux, bouche, nez).
- Il faut aussi couvrir les **frontières** de l’image.

---

## 4. Pourquoi ajouter des points de bord

Dans le TP, des **points de bord / d’ancrage** sont ajoutés automatiquement.

Typiquement :

- les 4 coins ;
- plusieurs points répartis sur chaque bord.

### Intérêt

Sans points de bord, la triangulation serait surtout concentrée dans le visage et le fond pourrait :

- ne pas être correctement déformé ;
- subir des extrapolations indésirables ;
- créer des artefacts près des limites de l’image.

### Idée théorique

Les points de bord garantissent que la déformation est définie sur **toute l’image**, pas seulement au centre.

---

## 5. Triangulation de Delaunay

Une fois les points correspondants définis, on relie les points par une **triangulation**.

Dans ce TP, on utilise la **triangulation de Delaunay** sur les points moyens.

### Pourquoi trianguler ?

Un triangle est la forme polygonale la plus simple pour définir une transformation affine locale.

À l’intérieur d’un triangle, on peut décrire une déformation simple qui :

- conserve les droites ;
- reste localement stable ;
- s’applique efficacement.

### Pourquoi Delaunay ?

La triangulation de Delaunay est populaire car elle tend à éviter les triangles trop aplatis.

Elle favorise des triangles :

- plus équilibrés ;
- plus numériquement stables ;
- meilleurs pour l’interpolation géométrique.

### Pourquoi trianguler sur les points moyens ?

On pose :

$$
\bar p_i = \frac{p_i^{(1)} + p_i^{(2)}}{2}
$$

et on triangule l’ensemble des $\bar p_i$.

Intérêt :

- on utilise **la même connectivité** pour toutes les images intermédiaires ;
- on évite que la structure du maillage change au cours du morphing ;
- on limite les sauts visuels.

### Ce qu’il faut savoir dire à l’examen

- La triangulation sert à **décomposer le problème global en petits problèmes locaux**.
- Chaque triangle est traité indépendamment via une transformation affine.
- Le choix Delaunay améliore la robustesse géométrique.

---

## 6. Transformation affine sur un triangle

Pour un triangle source et un triangle destination, on calcule une **transformation affine** qui envoie le triangle destination vers le triangle source (warping inverse), ou l’inverse selon l’écriture choisie.

### Définition

Une transformation affine en 2D s’écrit :

$$
\begin{pmatrix}
x' \\
y'
\end{pmatrix}
=
A
\begin{pmatrix}
x \\
y
\end{pmatrix}
+
b
$$

ou en coordonnées homogènes :

$$
\begin{pmatrix}
x' \\
y'
\end{pmatrix}
=
M
\begin{pmatrix}
x \\
y \\
1
\end{pmatrix}
$$

avec $M$ une matrice $2 \times 3$.

### Propriété clé

Une transformation affine est entièrement déterminée par l’image de **3 points non alignés**.

Donc un triangle suffit.

### Ce qu’une affine préserve

- les droites restent des droites ;
- les parallélismes sont conservés ;
- les rapports le long d’une même droite sont conservés.

### Ce qu’elle ne préserve pas forcément

- les angles ;
- les longueurs ;
- les aires.

Elle peut donc combiner :

- translation ;
- rotation ;
- changement d’échelle ;
- cisaillement.

---

## 7. Warping inverse plutôt que warping direct

C’est un point très important en théorie.

### Warping direct

On pourrait prendre chaque pixel source et l’envoyer vers sa nouvelle position.

Problème :

- plusieurs pixels source peuvent tomber au même endroit ;
- certains pixels destination peuvent n’être atteints par aucun pixel ;
- cela crée des **trous**.

### Warping inverse

On fait l’inverse : pour chaque pixel de l’image intermédiaire (destination), on cherche d’où il provient dans l’image source.

Avantages :

- aucun trou ;
- échantillonnage plus stable ;
- meilleure couverture de tous les pixels produits.

### À retenir

En morphing, on préfère presque toujours le **backward mapping** / **inverse warping**.

---

## 8. Interpolation des intensités

Après avoir retrouvé la position réelle d’un pixel dans l’image source, cette position n’est pas forcément entière.

Exemple : on peut avoir besoin de la valeur au point $(132.4, 84.7)$.

Il faut donc **interpoler** les intensités.

### Pourquoi ?

Les images sont discrètes, mais la géométrie du morphing est continue.

### Types d’interpolation

#### 1. Plus proche voisin

- très simple ;
- rapide ;
- mais produit des effets en escalier.

#### 2. Bilinéaire

- combine les 4 pixels voisins ;
- plus fluide ;
- très classique.

#### 3. Bicubique / spline

- plus lisse ;
- meilleure qualité visuelle ;
- souvent un peu plus coûteuse.

Dans le TP, une interpolation par **spline bivariée** est utilisée, ce qui donne généralement une transition plus douce.

### Ce qu’il faut savoir

L’interpolation radiométrique est indispensable pour éviter :

- aliasing ;
- pixelisation ;
- sauts de texture.

---

## 9. Pipeline complet du morphing triangulaire

Voici la chaîne de traitement théorique complète.

### Étape 1 — Mise à l’échelle des images

On redimensionne les deux images à une taille commune.

Pourquoi ?

- le morphing pixel à pixel suppose des images compatibles ;
- il faut un même repère géométrique.

### Étape 2 — Mise à l’échelle des points

Si les images originales changent de taille, les points correspondants doivent être redimensionnés eux aussi.

### Étape 3 — Ajout des points de bord

Pour garantir une déformation définie partout.

### Étape 4 — Construction de la triangulation

Sur les points moyens.

### Étape 5 — Pour chaque temps $t$

1. calcul des points intermédiaires ;
2. pour chaque triangle :
   - on prend le triangle intermédiaire ;
   - on trouve le triangle correspondant dans l’image 1 et dans l’image 2 ;
   - on calcule les transformations affines inverses ;
   - pour chaque pixel du triangle intermédiaire, on retrouve sa position dans chaque image source ;
   - on interpole les intensités ;
   - on fait le mélange photométrique.

### Étape 6 — Génération d’une séquence

En répétant pour plusieurs valeurs de $t$, on obtient :

- une suite d’images ;
- ou une vidéo de morphing.

---

## 10. Bounding box + test d’appartenance au triangle

Pour éviter de parcourir tous les pixels de l’image pour chaque triangle, on se limite en pratique à sa **boîte englobante**.

### Principe

Pour chaque triangle intermédiaire :

- on calcule $x_{min}, x_{max}, y_{min}, y_{max}$ ;
- on parcourt seulement les pixels de cette zone ;
- on teste lesquels sont effectivement à l’intérieur du triangle.

### Intérêt

- réduit fortement le coût de calcul ;
- garde le traitement local ;
- évite de faire des calculs inutiles.

---

## 11. Mélange photométrique (cross-dissolve)

Après le warping géométrique des deux images vers la même forme intermédiaire, on mélange les couleurs :

$$
I_t = (1-d) W_1 + d W_2
$$

avec $d$ la fraction de dissolve.

Souvent, on prend $d=t$, mais ce n’est pas obligatoire.

### Intuition

- le warping aligne les formes ;
- le dissolve aligne l’apparence.

### Pourquoi séparer warp et dissolve ?

Parce qu’on peut vouloir :

- une forme qui évolue plus vite que la couleur ;
- ou l’inverse.

Par exemple :

- morphing géométrique d’abord, couleurs après ;
- ou transition colorimétrique lente.

---

## 12. Différence entre `warp_frac` et `dissolve_frac`

C’est une distinction très classique à l’examen.

### `warp_frac`

Contrôle la **forme** intermédiaire.

- À $0$, géométrie proche de l’image 1.
- À $1$, géométrie proche de l’image 2.

### `dissolve_frac`

Contrôle le **mélange des couleurs/intensités**.

- À $0$, apparence de l’image 1.
- À $1$, apparence de l’image 2.

### Important

On peut avoir une image :

- déjà presque à la forme de la cible,
- mais avec encore la texture/couleur de la source.

Cela montre bien que **forme** et **apparence** sont deux dimensions différentes du morphing.

---

## 13. Artefacts typiques et leurs causes

### 1. Ghosting

Cause :

- mauvais alignement géométrique ;
- trop peu de points ;
- dissolve sans warping suffisant.

### 2. Déformations locales bizarres

Cause :

- correspondances incorrectes ;
- triangles très fins ;
- points mal ordonnés.

### 3. Bords instables / fond mal déformé

Cause :

- absence de points de bord.

### 4. Flou excessif

Cause :

- interpolation répétée ;
- différences trop fortes entre les deux images ;
- alignement insuffisant.

### 5. Triangles dégénérés

Cause :

- points alignés ou presque ;
- instabilité numérique.

Conséquence :

- matrice affine non inversible ;
- triangle ignoré ou résultat incorrect.

---

## 14. Pourquoi le morphing triangulaire marche bien

### Forces de la méthode

- simple conceptuellement ;
- localement contrôlable ;
- robuste ;
- adaptée aux visages ;
- facile à expliquer mathématiquement.

### Limites

- dépend beaucoup de la qualité des correspondances ;
- la déformation est seulement **affine par morceaux** ;
- on peut voir des cassures si le maillage est trop grossier ;
- nécessite souvent une annotation manuelle.

### Résumé à retenir

Le morphing triangulaire est un compromis très efficace entre :

- simplicité mathématique ;
- qualité visuelle ;
- coût de calcul raisonnable.

---

## 15. Méthode de Beier-Neely (morphing par lignes)

Cette variante n’utilise pas des triangles mais des **lignes caractéristiques**.

Référence classique : **Beier & Neely, 1992**.

### Idée

Au lieu d’indiquer seulement des points, on indique des **segments** correspondant aux structures importantes :

- arête du nez ;
- ligne de la bouche ;
- contour des yeux ;
- mâchoire.

Chaque pixel de l’image est influencé par **l’ensemble des lignes**.

### Différence majeure avec le morphing triangulaire

- **Triangulaire** : déformation locale, pièce par pièce.
- **Beier-Neely** : déformation globale pondérée par les lignes.

### Paramétrisation locale par une ligne

Pour une ligne $PQ$, un point $X$ est décrit par :

- $u$ : position projetée le long de la ligne ;
- $v$ : distance signée perpendiculaire à la ligne.

On retrouve ensuite le point correspondant dans l’autre image via la ligne correspondante $P'Q'$.

### Pondération

Chaque ligne propose un déplacement du pixel. On fait ensuite une moyenne pondérée :

$$
\Delta X = \frac{\sum_i w_i \Delta X_i}{\sum_i w_i}
$$

avec un poids typique du type :

$$
w_i = \left( \frac{|PQ|^p}{a + d_i} \right)^b
$$

où :

- $d_i$ = distance du pixel à la ligne ;
- $a$ évite les singularités ;
- $b$ contrôle la décroissance ;
- $p$ favorise les lignes longues.

### Intuition

- plus un pixel est proche d’une ligne, plus cette ligne influence son déplacement ;
- les lignes longues peuvent avoir plus d’impact.

### Avantages

- transitions souvent plus souples ;
- représentation plus naturelle pour des contours structurants ;
- moins “cassé” qu’un maillage trop grossier.

### Inconvénients

- plus coûteux en calcul ;
- chaque pixel dépend de toutes les lignes ;
- sensible au choix des lignes ;
- peut créer du ghosting si les lignes sont insuffisantes.

### Quand la préférer ?

Quand les structures importantes sont mieux décrites par des **axes ou contours allongés** que par des points isolés.

---

## 16. Morphing en coordonnées polaires

Ici, on change de représentation géométrique.

Un point n’est plus représenté par $(x,y)$, mais par :

- $r$ : distance au centre ;
- $\theta$ : angle autour du centre.

### Idée

Certaines formes, notamment les visages ou objets à structure radiale, peuvent être plus simples à déformer dans l’espace polaire.

### Avantages théoriques

- les contours circulaires ou quasi circulaires deviennent plus réguliers ;
- certaines variations radiales sont mieux modélisées ;
- cela peut lisser le contour du visage.

### Inconvénients

- dépend fortement du choix du centre ;
- introduit une discontinuité angulaire à $0/2\pi$ ;
- déforme les structures non radiales (épaules, cou, arrière-plan rectiligne) ;
- peut produire un effet de rotation ou de “swirl”.

### Ce qu’il faut bien savoir expliquer

Le changement de coordonnées **ne change pas le principe du morphing**, mais modifie :

- la géométrie du problème ;
- la manière dont sont interpolées les formes ;
- les artefacts observés.

### Choix du centre

Le centre polaire est crucial.

S’il est mal choisi :

- les distances radiales deviennent peu cohérentes ;
- le contour du visage est mal décrit ;
- les distorsions augmentent.

En pratique, on prend souvent le **centre moyen du visage** (par exemple le centroïde des points annotés).

---

## 17. Image hybride + morphing

Une **image hybride** mélange :

- les **basses fréquences** d’une image ;
- les **hautes fréquences** d’une autre.

### Rappel fréquentiel

- **basses fréquences** : formes globales, grandes zones, structure générale ;
- **hautes fréquences** : détails, arêtes, texture fine.

### Construction

#### Basse fréquence

Obtenue par un **filtrage passe-bas** (souvent gaussien).

#### Haute fréquence

Obtenue par :

$$
HP(I) = I - LP(I)
$$

parfois recentrée autour d’une valeur moyenne de luminance pour rester visible.

### Intuition perceptive

- de loin, on perçoit surtout les basses fréquences ;
- de près, les hautes fréquences deviennent plus visibles.

### Intérêt du morphing hybride

Le TP montre qu’on peut :

1. filtrer les images ;
2. puis appliquer le morphing géométrique.

Cela permet de mieux **aligner spatialement** les structures avant le mélange fréquentiel.

### Pourquoi c’est intéressant théoriquement ?

Un hybride classique mélange les fréquences sans corriger les décalages spatiaux.
Le morphing hybride améliore la cohérence des détails en les alignant d’abord.

### À retenir

Le morphing n’agit pas seulement sur la forme visible, il peut aussi être combiné à une logique **multi-échelle / fréquentielle**.

---

## 18. Morphing vidéo à vidéo

Ici, on ne transforme plus une image en une autre, mais une **séquence temporelle** en une autre.

### Difficulté supplémentaire

Il faut gérer à la fois :

- la cohérence spatiale dans chaque image ;
- la cohérence temporelle entre les frames.

### Principe général

Pour deux séquences synchronisées :

- frame $i$ de la vidéo 1 correspond à frame $i$ de la vidéo 2 ;
- on applique un morphing image-à-image.

### Problème pratique

Annoter manuellement chaque image serait très long.

### Solution utilisée

- détecter des points sur quelques **images clés** ;
- interpoler les points dans le temps pour les frames intermédiaires.

### Enjeu théorique majeur : cohérence temporelle

Même si chaque frame est correcte individuellement, la vidéo peut scintiller si :

- les points varient brutalement ;
- la triangulation n’est pas cohérente ;
- l’appariement de points est instable.

### Artefacts typiques

- jitter (tremblement) ;
- déformations non fluides ;
- trajectoires incohérentes des contours.

### À retenir

Le morphing vidéo ajoute une contrainte essentielle :

> une bonne solution doit être à la fois **spatialement correcte** et **temporellement lisse**.

---

## 19. Détection automatique de points : intérêt et limites

Dans le bonus vidéo, des points sont détectés automatiquement par détection de coins.

### Idée

Un “bon point” est un point où l’intensité varie fortement dans plusieurs directions.

### Intérêt

- évite une annotation manuelle complète ;
- permet une automatisation partielle ;
- utile sur de longues séquences.

### Limites

- les coins détectés ne sont pas forcément sémantiquement correspondants ;
- une détection automatique ne garantit pas qu’un point sur une joue corresponde à la même zone sur l’autre visage ;
- les correspondances naïves peuvent être instables.

### Conclusion

Pour un morphing de qualité :

- les points automatiques peuvent aider ;
- mais les points sémantiques manuels restent souvent supérieurs.

---

## 20. Pourquoi la taille commune des images est importante

Avant le morphing, on redimensionne souvent les deux images à une taille commune, généralement la plus petite résolution partagée.

### Raisons

- compatibilité pixel à pixel ;
- même repère ;
- simplification du calcul ;
- limitation des extrapolations.

### Attention

Le redimensionnement peut modifier :

- la netteté ;
- les proportions locales ;
- la position relative des points s’ils ne sont pas rescalés correctement.

Donc il faut toujours redimensionner **les points** de façon cohérente avec les images.

---

## 21. Pourquoi les triangles dégénérés posent problème

Un triangle dégénéré a une aire nulle ou presque nulle.

Cela signifie que ses sommets sont alignés ou presque alignés.

### Conséquence mathématique

La matrice utilisée pour calculer l’affine devient singulière ou mal conditionnée.

Donc :

- impossible d’inverser correctement ;
- instabilité numérique ;
- warping local incorrect.

### En pratique

On ignore souvent ces triangles ou on prévient leur apparition par une meilleure disposition des points.

---

## 22. Interprétation géométrique importante à savoir expliquer

Le morphing triangulaire peut se voir comme une approximation **par morceaux** d’une transformation plus complexe.

### Vision conceptuelle

- On ne cherche pas une unique déformation globale compliquée.
- On découpe l’image en triangles.
- Dans chaque triangle, on approxime la déformation par une affine simple.

C’est une approche de type :

> **divide and conquer géométrique**.

Cette idée est très bonne à ressortir en examen.

---

## 23. Comparaison des grandes méthodes

### A. Fondu simple

**Principe** : mélange des intensités uniquement.  
**+** Très simple.  
**-** Ghosting, pas de correction de forme.

### B. Morphing triangulaire

**Principe** : points + triangulation + affine locale + dissolve.  
**+** Robuste, clair, bon compromis.  
**-** Dépend des points, affine par morceaux.

### C. Beier-Neely

**Principe** : lignes caractéristiques + influence pondérée globale.  
**+** Plus souple pour certains contours.  
**-** Plus lent, choix des lignes plus délicat.

### D. Morphing polaire

**Principe** : changement de coordonnées avant morphing.  
**+** Peut mieux gérer les structures radiales.  
**-** Distorsions si la scène n’est pas radialement adaptée.

### E. Morphing hybride

**Principe** : combinaison fréquentielle + morphing géométrique.  
**+** Intéressant pour l’analyse perceptive.  
**-** Plus expérimental, dépend du bon choix des filtres.

### F. Morphing vidéo

**Principe** : morphing frame à frame avec contrainte temporelle.  
**+** Extension naturelle à la vidéo.  
**-** Très sensible à la stabilité temporelle.

---

## 24. Questions de théorie très probables

### “Pourquoi trianguler sur les points moyens ?”

Réponse attendue :

- pour avoir une connectivité stable pendant toute l’animation ;
- pour définir une géométrie intermédiaire cohérente ;
- pour éviter de recalculer un maillage différent à chaque instant.

### “Pourquoi utiliser le warping inverse ?”

- pour éviter les trous ;
- pour remplir tous les pixels de l’image résultat ;
- pour simplifier l’échantillonnage.

### “Pourquoi ajouter des points sur les bords ?”

- pour contraindre aussi le fond et les limites ;
- pour couvrir toute l’image dans la triangulation ;
- pour éviter les déformations non contrôlées en périphérie.

### “Quel est le rôle de l’interpolation ?”

- les coordonnées transformées sont non entières ;
- il faut estimer une intensité continue à partir d’échantillons discrets.

### “Quelle différence entre warp et dissolve ?”

- warp = géométrie ;
- dissolve = photométrie.

### “Quand Beier-Neely peut être meilleur ?”

- quand les structures pertinentes sont mieux modélisées par des lignes que par un maillage ponctuel ;
- quand on cherche une influence plus globale et plus douce.

### “Pourquoi le morphing polaire change l’apparence du résultat ?”

- parce que l’interpolation géométrique n’est plus faite dans le plan cartésien, mais dans un espace où angles et rayons structurent différemment la forme.

---

## 25. Pièges classiques dans un raisonnement d’examen

### Piège 1

Dire que le morphing = simple fondu.

**Faux** : le morphing complet inclut la déformation géométrique.

### Piège 2

Croire que l’interpolation ne sert qu’au temps.

**Faux** : il y a aussi interpolation spatiale des intensités dans l’image.

### Piège 3

Oublier les bords de l’image.

**Faux** : sans contraintes de bord, le fond peut mal se comporter.

### Piège 4

Penser qu’une affine conserve tout.

**Faux** : elle ne conserve ni les angles ni les longueurs en général.

### Piège 5

Dire que plus de points = toujours meilleur.

**Nuancé** : plus de points peut aider, mais de mauvais points peuvent empirer le résultat.

---

## 26. Petit résumé ultra-condensé

Si tu dois retenir l’essentiel en 1 minute :

1. Un morphing combine **déformation géométrique** + **mélange photométrique**.
2. On définit des **correspondances** entre points homologues.
3. On interpole ces points pour créer une géométrie intermédiaire.
4. On triangule souvent les **points moyens** avec Delaunay.
5. Dans chaque triangle, on utilise une **transformation affine**.
6. On préfère le **warping inverse** pour éviter les trous.
7. On interpole les intensités (bilinéaire, bicubique, spline).
8. On mélange ensuite les deux images déformées avec un **cross-dissolve**.
9. Les points de bord sont essentiels pour stabiliser toute l’image.
10. Les variantes importantes sont : **Beier-Neely**, **polaire**, **hybride**, **vidéo**.

---

## 27. Version “réponse parfaite courte” pour l’oral ou l’écrit

> Le morphing consiste à faire évoluer progressivement une image vers une autre en combinant une interpolation de la forme et une interpolation de l’apparence. Dans l’approche triangulaire, on choisit des points correspondants sur les deux images, on interpole leurs positions pour obtenir une forme intermédiaire, puis on triangule généralement les points moyens avec Delaunay. Pour chaque triangle, on calcule une transformation affine qui permet, via un warping inverse, d’aller chercher les pixels correspondants dans chaque image source. Comme les coordonnées obtenues sont réelles, on interpole les intensités. Enfin, on mélange les deux images déformées par cross-dissolve. Les points de bord assurent la stabilité de la transformation sur toute l’image. Les variantes principales sont la méthode de Beier-Neely par lignes, le morphing en coordonnées polaires, les hybrid images et l’extension à la vidéo.

---

## 28. Mini glossaire

- **Morphing** : transformation progressive d’une image vers une autre.
- **Warping** : déformation géométrique d’une image.
- **Dissolve / cross-dissolve** : interpolation photométrique entre deux images.
- **Correspondance** : association entre éléments homologues de deux images.
- **Triangulation** : découpage du plan en triangles.
- **Delaunay** : triangulation favorisant des triangles bien formés.
- **Transformation affine** : transformation linéaire + translation.
- **Warping inverse** : pour chaque pixel de sortie, on remonte à sa source.
- **Interpolation** : estimation d’une valeur en position non entière.
- **Ghosting** : double contour dû à un mauvais alignement.
- **Basses fréquences** : structure globale.
- **Hautes fréquences** : détails fins, arêtes.

---

## 29. Ce que tu peux apprendre par cœur

### Les trois idées à réciter

1. **Un bon morphing ne fait pas qu’un mélange de couleurs : il aligne d’abord les formes.**
2. **Le morphing triangulaire approxime une déformation complexe par des affines locales sur un maillage.**
3. **La qualité du résultat dépend surtout de la qualité des correspondances et de l’interpolation.**

### Les trois mots-clés à placer

- **correspondances** ;
- **warping inverse** ;
- **cross-dissolve**.

---

## 30. Dernière checklist de révision

Avant l’examen, assure-toi de savoir répondre clairement à ceci :

- expliquer la différence entre fondu et morphing ;
- définir le rôle des points correspondants ;
- expliquer pourquoi on triangule ;
- justifier l’usage de Delaunay ;
- expliquer ce qu’est une affine et pourquoi 3 points suffisent ;
- expliquer pourquoi on fait du warping inverse ;
- expliquer le rôle de l’interpolation spatiale ;
- distinguer warp et dissolve ;
- discuter des artefacts ;
- comparer triangulaire / Beier-Neely / polaire ;
- expliquer l’intérêt des points de bord ;
- expliquer pourquoi la vidéo ajoute une contrainte temporelle.

---

## 31. Export en PDF

Le fichier est écrit en Markdown pour être facilement exporté en PDF.

Dans VS Code, tu peux généralement :

- ouvrir `FICHE_REVISION_EXAMEN_MORPHING.md` ;
- lancer l’aperçu Markdown ;
- utiliser une commande d’export PDF via l’éditeur ou une extension Markdown/PDF si elle est installée.

Si tu veux, je peux aussi te générer une **version encore plus courte type “antisèche 2 pages”** ou une **version ultra structurée en questions/réponses d’examen**.
