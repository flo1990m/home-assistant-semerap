# SEMERAP Eau pour Home Assistant

Intégration Home Assistant permettant de consulter les relevés de votre compteur d’eau SEMERAP et de conserver leur historique localement.

![SEMERAP Eau](custom_components/semerap/brand/logo.png)

[![HACS](https://img.shields.io/badge/HACS-Intégration-blue.svg)](https://www.hacs.xyz/)
[![Version](https://img.shields.io/badge/version-1.3.0-informational.svg)](https://github.com/flo1990m/home-assistant-semerap/releases)
[![Licence](https://img.shields.io/github/license/flo1990m/home-assistant-semerap)](LICENSE)

## Installation

SEMERAP Eau est disponible dans le **catalogue officiel HACS**. Aucun dépôt personnalisé n’est nécessaire.

1. Ouvrez **HACS** dans Home Assistant.
2. Allez dans **Intégrations**, puis recherchez **SEMERAP Eau**.
3. Ouvrez la fiche de l’intégration et sélectionnez **Télécharger**.
4. Redémarrez Home Assistant.
5. Allez dans **Paramètres → Appareils et services → Ajouter une intégration**.
6. Recherchez **SEMERAP Eau**, puis renseignez les identifiants de votre espace client SEMERAP.
7. Si le compte possède plusieurs points de comptage, choisissez celui à ajouter.

Les mises à jour suivantes seront proposées directement par HACS.

## Fonctionnalités

- Connexion à un ou plusieurs espaces clients SEMERAP.
- Sélection du point de comptage à configurer après la connexion au compte.
- Plusieurs compteurs et plusieurs comptes dans une même installation Home Assistant.
- Une entrée, un appareil et une archive indépendante par point de comptage.
- Renouvellement de session et procédure de réauthentification lorsque les identifiants ou le jeton ne sont plus valides.
- Actualisation automatique des données toutes les 24 heures.
- Conservation persistante des relevés reçus, même lorsqu’ils ne sont plus présents sur le portail.
- Fusion des relevés par date afin d’éviter les doublons.
- Import manuel de relevés historiques avec l’action Home Assistant \`semerap.import_readings\`.
- Notifications persistantes facultatives lorsqu’un nouveau relevé est reçu.
- Réglage des notifications indépendamment pour chaque compteur.

### Ajouter plusieurs compteurs ou plusieurs comptes

Chaque point de comptage est configuré comme une entrée indépendante dans Home Assistant.

- **Plusieurs compteurs sur le même compte :** ajoutez SEMERAP Eau une nouvelle fois, saisissez les mêmes identifiants, puis sélectionnez un autre point de comptage.
- **Plusieurs comptes :** ajoutez SEMERAP Eau pour chaque compte avec les identifiants correspondants, puis sélectionnez le compteur souhaité.
- **Un point de comptage ne peut être configuré qu’une seule fois** dans une même installation Home Assistant, afin d’éviter les entités en double et le partage involontaire d’un historique.

Les identifiants du compte sont enregistrés dans chaque entrée de compteur. Si vous avez plusieurs compteurs sur le même compte, les identifiants sont donc saisis à chaque ajout. Une réauthentification met à jour les identifiants de l’entrée concernée.

## Paramètres de chaque compteur

### Notifications de nouveaux relevés

Les notifications persistantes sont activées par défaut pour conserver le comportement des versions précédentes. Chaque entrée SEMERAP possède son propre réglage.

Ouvrez les options de l’entrée SEMERAP dans **Paramètres → Appareils et services**, puis cochez ou décochez **Recevoir une notification lors d'un nouveau relevé**.

### Modifier les identifiants du compte

Pour modifier l'identifiant ou le mot de passe SEMERAP, ouvrez le menu de l'entrée du compteur et sélectionnez **Reconfigurer**. Les nouveaux identifiants sont vérifiés auprès du portail ; le point de comptage associé doit toujours être accessible avec le compte fourni.

## Entités disponibles

Chaque point de comptage crée six entités :

- **Index du compteur** : dernier index connu, en m³. C’est un compteur cumulatif compatible avec le tableau de bord Énergie.
- **Consommation du dernier relevé** : volume consommé depuis le relevé précédent, en m³.
- **Moyenne quotidienne** : consommation moyenne quotidienne communiquée pour la dernière période, en m³/j.
- **Date du dernier relevé** : date du dernier relevé reçu.
- **Date du dernier relevé (format français)** : date présentée au format français.
- **Moyenne historique SEMERAP** : moyenne communiquée par le service SEMERAP.

Le capteur **Index du compteur** expose également les attributs \`readings_count\` et \`readings\`, qui contiennent les relevés archivés avec leurs dates.

## Tableau de bord Énergie

Le capteur **Index du compteur** est déclaré comme un compteur d’eau cumulatif en m³ (\`device_class: water\`, \`state_class: total_increasing\`). Il peut être ajouté dans **Paramètres → Tableaux de bord → Énergie → Consommation d’eau**.

Les relevés SEMERAP ne sont généralement disponibles qu’une ou deux fois par an. Le tableau de bord Énergie comptabilise donc l’écart d’index lorsque le portail publie un nouveau relevé et que le capteur est actualisé. Il ne répartit pas cette consommation entre les jours ou les mois écoulés : aucune consommation quotidienne estimée n’est créée.

L’archive locale conserve les anciens index et leurs dates, mais leur import ne les réinjecte pas rétroactivement dans les statistiques Recorder ou dans le tableau de bord Énergie.

## Importer des relevés historiques

L’action \`semerap.import_readings\` permet d’ajouter des relevés plus anciens à l’archive locale de l’intégration.

Dans Home Assistant, ouvrez **Outils de développement → Actions**, puis choisissez \`semerap.import_readings\`.

Exemple :

\`\`\`yaml
action: semerap.import_readings
data:
  pdc_ref: "18929"
  readings:
    - date: "2020-05-25"
      index: 488
      consumption: 20
      type: radio
      counterRef: "06Z0205521"
\`\`\`

- \`date\` : date au format \`YYYY-MM-DD\`, obligatoire.
- \`index\` : index numérique non négatif en m³, obligatoire.
- \`consumption\` : consommation depuis le relevé précédent, facultative.
- \`type\` et \`counterRef\` : métadonnées facultatives.
- \`pdc_ref\` : référence du point de comptage. Elle est facultative si un seul compteur est configuré ; elle doit être précisée lorsque plusieurs compteurs sont présents.

Les dates déjà présentes dans l’archive sont conservées : l’import ne les remplace pas. Les synchronisations automatiques suivantes continuent de mettre à jour les données provenant de SEMERAP.

## À savoir

- La fréquence des relevés dépend de SEMERAP et de votre compteur ; elle est généralement de l’ordre d’un ou deux relevés par an. L’intégration interroge le portail une fois par jour, mais ne peut pas créer de nouveaux relevés si SEMERAP n’en a pas publié.
- Les relevés archivés sont conservés dans le stockage local de chaque point de comptage, même lorsqu’ils ne sont plus présents sur le portail.
- Les relevés historiques importés sont exposés dans les attributs du capteur d’index, mais ne sont pas injectés rétroactivement dans l’historique Recorder de Home Assistant.
- Le tableau de bord Énergie utilise l’index cumulatif reçu à la date de sa mise à jour. Il ne reconstitue pas la répartition quotidienne d’une période entre deux relevés.
- L’intégration utilise une API non officielle du portail SEMERAP, susceptible d’évoluer.

## Migration depuis une installation manuelle

Si vous utilisez une ancienne version 0.1 ou 0.2 installée manuellement, ne supprimez pas l’intégration ni ses appareils. Installez SEMERAP Eau depuis HACS, laissez HACS remplacer le dossier \`custom_components/semerap\`, puis redémarrez Home Assistant. Les identifiants uniques des six entités sont conservés. Effectuez une sauvegarde de Home Assistant avant la migration.

## Assistance et contributions

- [Signaler un problème](https://github.com/flo1990m/home-assistant-semerap/issues)
- [Consulter les versions](https://github.com/flo1990m/home-assistant-semerap/releases)
- [Code source](https://github.com/flo1990m/home-assistant-semerap)

## Licence et affiliation

Ce projet est indépendant et n’est pas affilié à SEMERAP. Le logo SEMERAP appartient à son propriétaire.
