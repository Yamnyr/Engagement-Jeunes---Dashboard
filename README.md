# Dashboard de Suivi et Filtrage d'Offres d'Emploi (Engagement Jeunes)

Ce projet est une application web locale et autonome permettant de parcourir, filtrer et gérer facilement vos offres d'emploi issues d'Engagement Jeunes.

## 🚀 Démarrage Rapide

1. Double-cliquez simplement sur le fichier **[index.html](index.html)** dans votre explorateur de fichiers Windows.
2. Il s'ouvrira directement dans votre navigateur web habituel (Chrome, Firefox, Edge, etc.).
3. **Aucun serveur ni installation requis !** L'application est 100% autonome et fonctionne hors ligne.

---

## 💡 Fonctionnalités principales

- **Pré-chargement** : Le dashboard est déjà pré-rempli avec les **246 offres** extraites de votre fichier d'origine.
- **Filtrage instantané (en moins d'une milliseconde)** :
  - **Mots-clés requis** : Seules les offres contenant *tous* ces mots s'afficheront (ex: `data, python`).
  - **Mots-clés exclus** : Les offres contenant un seul de ces mots seront *masquées* (ex: `senior, alternance, stage`).
  - **Filtres par contrat et lieu** : Cochez les types de contrats (CDI, CDD, Stage...) ou recherchez par ville/département.
- **Suivi du statut de vos candidatures** :
  - Cliquez sur l'étoile (★) pour marquer une offre en **Favori**.
  - Cliquez sur la coche (✔) pour marquer une offre comme **Postulée**.
  - Cliquez sur la corbeille (🗑) pour **Masquer** définitivement une offre.
- **Missions détaillées** : Cliquez sur le titre d'une offre pour ouvrir un tiroir latéral affichant la description complète des missions, avec mise en valeur (surlignage vert) de vos mots-clés de recherche.
- **Persistance automatique** : Toutes vos modifications (favoris, candidatures, offres masquées, mots-clés saisis) sont **sauvegardées automatiquement** dans votre navigateur (via `LocalStorage`). Si vous fermez et rouvrez la page, tout est conservé !

---

## 🔄 Comment importer de nouvelles offres ?

Lorsque vous avez de nouvelles offres sur la plateforme Engagement Jeunes et que vous souhaitez mettre à jour votre dashboard :

1. Allez sur votre page d'offres ciblées (ou n'importe quelle autre liste d'offres) sur Engagement Jeunes.
2. Faites un clic droit n'importe où sur la page et choisissez **Enregistrer sous...** (format *Page Web, HTML uniquement* ou *Page Web complète*), ou copiez le code source de la page dans un fichier texte.
3. Glissez-déposez le fichier HTML sauvegardé directement dans le bandeau en haut du Dashboard ("*Glissez ou cliquez pour importer un HTML*").
4. **C'est magique !** L'application va :
   - Détecter et ajouter les nouvelles offres en les marquant d'un badge clignotant **NOUVEAU**.
   - Mettre à jour les offres déjà existantes sans écraser leur statut (les offres marquées "Postulé" ou "Favori" restent inchangées).

---

## 💾 Exporter / Sauvegarder vos données

L'application stockant les données dans le stockage local de votre navigateur, vous pouvez exporter une sauvegarde à tout moment pour ne pas perdre votre progression (ou pour la transférer sur un autre navigateur/ordinateur) :
1. Cliquez sur le bouton **Exporter Sauvegarde** dans la barre d'outils.
2. Un fichier JSON contenant toutes vos offres et leurs statuts sera téléchargé.
