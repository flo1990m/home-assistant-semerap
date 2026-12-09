# SEMERAP Eau

Intégration Home Assistant communautaire et non officielle pour récupérer les relevés de consommation d'eau du portail client SEMERAP.

## Fonctionnalités

- Connexion à un ou plusieurs comptes clients SEMERAP.
- Choix du point de comptage à configurer après authentification.
- Plusieurs compteurs et plusieurs comptes dans une même installation Home Assistant, avec une entrée et un historique indépendant par compteur.
- Récupération automatique des relevés disponibles et actualisation quotidienne du portail.
- Archivage local persistant des relevés.
- Six entités de suivi par compteur, dont l'index cumulatif compatible avec le tableau de bord Énergie.
- Notifications persistantes facultatives lorsqu'un nouveau relevé est reçu.
- Activation ou désactivation des notifications compteur par compteur depuis les options de l'intégration.
- Modification manuelle des identifiants du compte depuis l'action de reconfiguration de l'entrée.
- Import manuel de relevés historiques avec le service \`semerap.import_readings\`.

## Installation

Installer **SEMERAP Eau** depuis HACS, puis redémarrer Home Assistant. Ajouter ensuite l'intégration depuis **Paramètres → Appareils et services → Ajouter une intégration**, renseigner les identifiants du portail SEMERAP et choisir le point de comptage souhaité.

Pour ajouter un autre compteur du même compte, recommencer l'ajout avec les mêmes identifiants et sélectionner un autre point de comptage. Pour ajouter un autre compte, recommencer avec ses identifiants.

## Notifications et identifiants

Les notifications de nouveau relevé sont activées par défaut afin de conserver le comportement des anciennes versions. Chaque compteur possède son propre réglage : ouvre les options de l'entrée SEMERAP et coche ou décoche **Recevoir une notification lors d'un nouveau relevé**.

Pour modifier l'identifiant ou le mot de passe d'un compte, utilise l'action **Reconfigurer** de l'entrée SEMERAP. Les nouveaux identifiants sont vérifiés auprès du portail et le point de comptage associé doit rester disponible dans le compte.

## Tableau de bord Énergie

Le capteur d'index est un compteur d'eau cumulatif en m³ et peut être ajouté à la consommation d'eau du tableau de bord Énergie. Comme SEMERAP ne publie généralement qu'un ou deux relevés par an, l'écart d'index est comptabilisé lors de l'arrivée du nouveau relevé. L'intégration ne crée pas de répartition quotidienne estimée.

## Limites

- L'API du portail n'est pas officiellement documentée et peut évoluer.
- La fréquence et la disponibilité des relevés dépendent de SEMERAP ; les compteurs ne sont pas relevés quotidiennement.
- Un point de comptage ne peut être configuré qu'une seule fois dans la même installation Home Assistant.
- Les relevés historiques archivés ne sont pas réinjectés rétroactivement dans l'historique Recorder ou les statistiques Énergie de Home Assistant.

Cette intégration est indépendante de SEMERAP et n'est ni affiliée, ni supportée, ni approuvée par SEMERAP. Le logo et les marques SEMERAP restent la propriété de leurs détenteurs.
