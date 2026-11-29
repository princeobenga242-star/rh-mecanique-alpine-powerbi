# Modèle de données

Documentation du modèle du rapport `dashboard/Dashboard_RH_Mecanique_Alpine.pbix` : tables, relations, transformations Power Query et mesures DAX.

## Tables et relations

```
Dim_Salarie[matricule]    1 ──→ N   Fait_Paie[matricule]
Dim_Salarie[matricule]    1 ──→ N   Fait_Absences[matricule]
Dim_Salarie[matricule]    1 ──→ N   Fait_Formation[matricule]
Dim_Salarie[matricule]    1 ──→ N   Fait_Recrutement[matricule_recrute]
Dim_Calendrier[Date]      1 ──→ N   Fait_Paie[mois_date]
Dim_Calendrier[Date]      1 ──→ N   Fait_Absences[date_debut]
```

Les six relations sont de type un-à-plusieurs, avec un filtre qui va de la dimension vers la table de faits. `Dim_Calendrier` est marquée comme table de dates.

| Table | Lignes | Grain |
|---|---|---|
| `Dim_Salarie` | 388 | un salarié |
| `Dim_Calendrier` | 731 | un jour (01/01/2024 → 31/12/2025) |
| `Fait_Paie` | 4 184 | un bulletin (salarié × mois) |
| `Fait_Absences` | 2 488 | une absence |
| `Fait_Formation` | 412 | une session suivie |
| `Fait_Recrutement` | 55 | un poste ouvert |
| `Mesures` | 1 | table calculée qui porte les 37 mesures (colonne `Valeur` masquée) |

Les analyses dans le temps passent par le calendrier pour la paie et les absences. La formation et le recrutement ne sont pas reliés au calendrier : leurs graphiques mensuels s'appuient sur les colonnes texte `mois_formation` et `mois_arrivee` (format `AAAA-MM`), triées par ordre croissant.

## Transformations Power Query

Les six tables sont lues depuis le classeur `Modele_RH_PowerBI.xlsx`, produit par `scripts/preparation_donnees.py`. Pour chaque table, la requête lit l'onglet (`Excel.Workbook`), promeut les en-têtes, puis fixe les types explicitement (`Table.TransformColumnTypes`) : dates en date, montants et durées en nombre, identifiants et libellés en texte.

Cette étape est nécessaire : à l'import, Power BI type mal plusieurs colonnes de dates, ce qui empêche les relations de se créer. Les types ont donc été fixés table par table dans l'éditeur avancé.

Le nettoyage des données n'est pas fait dans Power Query mais en amont, dans le script Python (voir [`data/README.md`](../data/README.md)).

## Mesures

37 mesures dans la table `Mesures`, rangées en cinq dossiers d'affichage. Les effectifs sont affichés en entiers (une décimale pour l'effectif moyen et les ETP), les ratios avec une décimale (deux pour le taux d'absentéisme) et les montants en euros sans décimale.

Deux conventions s'appliquent à plusieurs mesures :

- **Effectif moyen** = (effectif début + effectif fin) / 2, avec effectif début = effectif fin − entrées + sorties de 2025. Il vaut 339,0. Là où il sert de dénominateur, l'expression est reprise telle quelle, sans passer par une mesure intermédiaire.
- **Jours ouvrés** : 252 pour 2025, sans déduction des congés ni correction du temps partiel.

### 1 Effectif

| Mesure | Formule |
|---|---|
| `Effectif en poste` | `CALCULATE(COUNTROWS('Dim_Salarie'), 'Dim_Salarie'[statut] = "En poste")` |
| `Effectif total` | `COUNTROWS('Dim_Salarie')` |
| `Entrées 2025` | `SUM('Dim_Salarie'[entree_2025])` |
| `Sorties 2025` | `SUM('Dim_Salarie'[sortie_2025])` |
| `Effectif moyen` | `DIVIDE(2 * [Effectif en poste] - [Entrées 2025] + [Sorties 2025], 2)` |
| `ETP` | `CALCULATE(SUM('Dim_Salarie'[temps_travail]), 'Dim_Salarie'[statut] = "En poste")` |
| `Taux de turnover` | `DIVIDE([Sorties 2025], DIVIDE(2 * [Effectif en poste] - [Entrées 2025] + [Sorties 2025], 2))` |
| `Part CDI` | `DIVIDE(CALCULATE([Effectif en poste], 'Dim_Salarie'[type_contrat] = "CDI"), [Effectif en poste])` |
| `Part femmes` | `DIVIDE(CALCULATE([Effectif en poste], 'Dim_Salarie'[sexe] = "F"), [Effectif en poste])` |
| `Âge moyen` | `CALCULATE(AVERAGE('Dim_Salarie'[age]), 'Dim_Salarie'[statut] = "En poste")` |
| `Ancienneté moyenne` | `CALCULATE(AVERAGE('Dim_Salarie'[anciennete_annees]), 'Dim_Salarie'[statut] = "En poste")` |

### 2 Masse salariale

| Mesure | Formule |
|---|---|
| `Masse salariale brute` | `SUM('Fait_Paie'[brut_mensuel])` |
| `Primes versées` | `SUM('Fait_Paie'[primes])` |
| `Charges patronales` | `SUM('Fait_Paie'[charges_patronales])` |
| `Coût employeur` | `SUM('Fait_Paie'[cout_total])` |
| `Taux de charges` | `DIVIDE([Charges patronales], [Masse salariale brute])` |
| `Salaire brut moyen` | `CALCULATE(AVERAGE('Fait_Paie'[brut_mensuel]), 'Fait_Paie'[anomalie_brut] = "Valide")` |
| `Salaire brut médian` | `CALCULATE(MEDIAN('Fait_Paie'[brut_mensuel]), 'Fait_Paie'[anomalie_brut] = "Valide")` |
| `Coût employeur par salarié` | `DIVIDE([Coût employeur], [Effectif en poste])` |

`Coût employeur` est la somme du brut et des charges patronales : les primes n'y sont pas ajoutées. Les six bulletins en anomalie restent dans la masse salariale et sortent seulement du salaire moyen et médian.

### 3 Absences

| Mesure | Formule |
|---|---|
| `Jours absence total` | `SUM('Fait_Absences'[duree_jours])` |
| `Jours maladie et AT` | `SUM('Fait_Absences'[absence_sante])` |
| `Taux absentéisme` | `DIVIDE([Jours maladie et AT], DIVIDE(2 * [Effectif en poste] - [Entrées 2025] + [Sorties 2025], 2) * 252)` |
| `Taux absence total` | `DIVIDE([Jours absence total], DIVIDE(2 * [Effectif en poste] - [Entrées 2025] + [Sorties 2025], 2) * 252)` |
| `Salariés absents` | `DISTINCTCOUNT('Fait_Absences'[matricule])` |
| `Durée moyenne absence` | `AVERAGE('Fait_Absences'[duree_jours])` |

Le taux d'absentéisme ne retient que la maladie et l'accident du travail ; les congés payés, les RTT et la maternité n'en font pas partie. Le taux d'absence total les inclut.

### 4 Formation

| Mesure | Formule |
|---|---|
| `Heures formation` | `SUM('Fait_Formation'[heures])` |
| `Salariés formés` | `DISTINCTCOUNT('Fait_Formation'[matricule])` |
| `Taux couverture formation` | `DIVIDE([Salariés formés], [Effectif en poste])` |
| `Heures par salarié formé` | `DIVIDE([Heures formation], [Salariés formés])` |
| `Part formation obligatoire` | `DIVIDE(CALCULATE(SUM('Fait_Formation'[heures]), 'Fait_Formation'[obligatoire] = "Oui"), SUM('Fait_Formation'[heures]))` |

### 5 Recrutement

| Mesure | Formule |
|---|---|
| `Postes ouverts` | `COUNTROWS('Fait_Recrutement')` |
| `Postes pourvus` | `CALCULATE(COUNTROWS('Fait_Recrutement'), 'Fait_Recrutement'[statut_poste] = "Pourvu")` |
| `Taux de pourvoi` | `DIVIDE([Postes pourvus], [Postes ouverts])` |
| `Délai moyen recrutement` | `AVERAGE('Fait_Recrutement'[delai_total])` |
| `Délai moyen publication` | `AVERAGE('Fait_Recrutement'[delai_publication])` |
| `Délai moyen sélection` | `AVERAGE('Fait_Recrutement'[delai_selection])` |
| `Délai moyen intégration` | `AVERAGE('Fait_Recrutement'[delai_integration])` |

Les moyennes ne portent pas sur le même nombre de postes : 55 pour la publication, 48 (les postes pourvus) pour la sélection, l'intégration et le délai total. Sur les 48 postes pourvus seuls, la publication dure 10,2 jours en moyenne, ce qui fait que les trois étapes (10 + 64 + 20) retombent sur le délai total de 94 jours ; avec les 55 postes, elles totalisent 98 jours.

## Contrôle des chiffres

Les valeurs affichées par le rapport ont été rapprochées de celles calculées en Python à partir du classeur source. Les cartes du rapport abrègent les grands nombres (« 15M € », « 2K ») : la colonne de droite donne la valeur exacte.

| Indicateur | Rapport | Python |
|---|---|---|
| Effectif en poste | 344 | 344 |
| ETP | 337,9 | 337,9 |
| Taux de turnover | 12,1 % | 12,09 % |
| Part CDI | 90,7 % | 90,7 % |
| Part femmes | 28,5 % | 28,5 % |
| Âge moyen | 40,8 | 40,8 |
| Ancienneté moyenne | 7,9 | 7,9 |
| Masse salariale brute | 15M € | 14 854 635 € |
| Primes versées | 321K € | 321 130 € |
| Charges patronales | 6M € | 6 288 458 € |
| Coût employeur | 21M € | 21 143 094 € |
| Taux de charges | 42,3 % | 42,3 % |
| Salaire brut moyen | 4K € | 3 501 € |
| Jours d'absence | 11K | 11 355 |
| dont maladie et AT | 2K | 1 881 |
| Taux d'absentéisme | 2,20 % | 2,20 % |
| Taux d'absence total | 13,3 % | 13,29 % |
| Durée moyenne d'une absence | 4,6 | 4,6 |
| Heures de formation | 5K | 5 103 |
| Salariés formés | 259 | 259 |
| Taux de couverture | 75,3 % | 75,3 % |
| Heures par salarié formé | 19,7 | 19,7 |
| Part obligatoire | 33,5 % | 33,5 % |
| Postes ouverts / pourvus | 55 / 48 | 55 / 48 |
| Taux de pourvoi | 87,3 % | 87,3 % |
| Délai moyen de recrutement | 94 j | 94 j |
| Délai de publication / sélection / intégration | 14 / 64 / 20 j | 14 / 64 / 20 j |
