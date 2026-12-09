# SEMERAP Eau

Intégration Home Assistant communautaire et non officielle pour récupérer les relevés de consommation d'eau du portail client SEMERAP.

## Fonctionnalités

- Connexion à un ou plusieurs comptes clients SEMERAP.
- Choix du point de comptage à configurer après authentification.
- Plusieurs compteurs et plusieurs comptes dans une même installation Home Assistant, avec une entrée et un historique indépendant par compteur.
- Récupération automatique des relevés disponibles et actualisation quotidienne du portail.
- Archivage local persistant des relevés.
- Six entités de suivi par compteur, dont l'index cumulatif compatible avec le tableau de bord Énergie.
- Import manuel de relevés historiques avec le service `semerap.import_readings`.
- Notification persistante lorsqu'un nouveau relevé est reçu.

## Installation

Installer **SEMERAP Eau** depuis HACS, puis redémarrer Home Assistant. Ajouter ensuite l'intégration depuis **Paramètres → Appareils et services → Ajouter une intégration**, renseigner les identifiants du portail SEMERAP et choisir le point de comptage souhaité.

Pour ajouter un autre compteur du même compte, recommencer l'ajout avec les mêmes identifiants et sélectionner un autre point de comptage. Pour ajouter un autre compte, recommencer avec ses identifiants.

## Tableau de bord Énergie

Le capteur d'index est un compteur d'eau cumulatif en m³ et peut être ajouté à la consommation d'eau du tableau de bord Énergie. Comme SEMERAP ne publie généralement qu'un ou deux relevés par an, l'écart d'index est comptabilisé lors de l'arrivée du nouveau relevé. L'intégration ne crée pas de répartition quotidienne estimée.

## Limites

- L'API du portail n'est pas officiellement documentée et peut évoluer.
- La fréquence et la disponibilité des relevés dépendent de SEMERAP ; les compteurs ne sont pas relevés quotidiennement.
- Un point de comptage ne peut être configuré qu'une seule fois dans la même installation Home Assistant.
- Les relevés historiques archivés ne sont pas réinjectés rétroactivement dans l'historique Recorder ou les statistiques Énergie de Home Assistant.

Cette intégration est indépendante de SEMERAP et n'est ni affiliée, ni supportée, ni approuvée par SEMERAP. Le logo et les marques SEMERAP restent la propriété de leurs détenteurs.
