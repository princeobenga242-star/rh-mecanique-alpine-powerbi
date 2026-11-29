# Mécanique Alpine · Tableau de bord RH 2025

Rapport Power BI de pilotage RH d'une entreprise industrielle de trois sites : effectifs et rotation, masse salariale, absentéisme, formation et recrutement, sur l'année 2025.

Le dépôt contient le rapport (`.pbix`), le script Python qui nettoie et consolide les données, et la documentation du modèle et des mesures DAX.

## Données

| | |
|---|---|
| Fichier source | `donnees_RH_entrainement.xlsx` (non versionné, voir [`data/README.md`](data/README.md)) |
| Nature | jeu de données fictif : société fictive, noms, dates et salaires générés aléatoirement |
| Volume | 388 salariés après dédoublonnage, 4 184 bulletins de paie, 2 488 absences, 412 sessions de formation, 55 postes ouverts |
| Période | année 2025 ; effectifs et ancienneté arrêtés au 31 décembre 2025 |
| Couverture | 3 sites (Annecy, Lyon, Grenoble), 10 services, 4 catégories de personnel |

Le classeur source regroupe cinq exports qui viennent de systèmes différents : dates écrites de deux façons, matricules qui n'ont pas le même format d'un onglet à l'autre, libellés incohérents, doublons. Le script les corrige et exporte un classeur de six tables, chargé ensuite dans Power BI. La liste des défauts relevés et de leur traitement est dans [`data/README.md`](data/README.md).

## Le rapport

Cinq pages, une par thème. Chacune s'ouvre sur une rangée d'indicateurs suivie de quatre ou cinq graphiques.

| Page | Contenu |
|---|---|
| **Vue d'ensemble** | Effectif en poste, ETP, part de CDI, part de femmes, âge et ancienneté moyens, taux de turnover ; effectif par service, pyramide des âges, répartition par catégorie, par site et type de contrat, par tranche d'ancienneté. |
| **Masse salariale** | Masse brute, primes, charges patronales, coût employeur, taux de charges, salaire brut moyen, coût par salarié ; évolution mensuelle, coût employeur par site, salaire moyen par catégorie, masse par service. |
| **Absentéisme** | Jours d'absence, jours de maladie et d'accident du travail, taux d'absentéisme, taux d'absence total, salariés absents, durée moyenne ; jours par mois, répartition par motif, jours de santé par service, taux par catégorie. |
| **Formation** | Heures, salariés formés, taux de couverture, heures par salarié formé, part obligatoire ; heures par thème, par caractère obligatoire, par service et par mois. |
| **Recrutement** | Postes ouverts et pourvus, taux de pourvoi, délais moyens par étape ; postes ouverts par service, délais par site, arrivées par mois, répartition par catégorie de poste. |

![Vue d'ensemble](docs/images/page-1-vue-ensemble.png)

![Masse salariale](docs/images/page-2-masse-salariale.png)

![Absentéisme](docs/images/page-3-absenteisme.png)

![Formation](docs/images/page-4-formation.png)

![Recrutement](docs/images/page-5-recrutement.png)

## Principaux résultats

Les chiffres ci-dessous sont recalculés en Python à partir du classeur ; ceux des indicateurs du rapport sont retrouvés à l'identique (voir [`docs/modele-donnees.md`](docs/modele-donnees.md)).

**Un effectif de 344 salariés et une rotation de 12 %.** 344 salariés sont en poste au 31 décembre 2025 (337,9 ETP), sur 388 personnes présentes dans le fichier. L'année compte 51 entrées et 41 sorties pour un effectif moyen de 339,0, soit un taux de turnover de 12,1 %. Le personnel est à 90,7 % en CDI, à 28,5 % féminin, âgé de 40,8 ans et présent depuis 7,9 ans en moyenne. La production emploie 124 personnes (36 %) ; Annecy en compte 180, Lyon 113 et Grenoble 51. Les ouvriers sont 122, les cadres 90, les techniciens 76 et les employés 56.

**Une masse salariale de 14,9 M€ brut, 21,1 M€ avec les charges.** Les charges patronales (6,29 M€) représentent 42,3 % du brut. Les primes s'ajoutent pour 0,32 M€ et ne sont pas comptées dans le coût employeur. La masse mensuelle reste entre 1,21 et 1,28 M€ : elle passe de 1,26 M€ en janvier à 1,21 M€ en mars, puis remonte à 1,27 M€ en fin d'année. Le salaire brut mensuel moyen est de 3 501 € (médian 3 069 €) ; il va de 2 564 € pour un ouvrier à 5 322 € pour un cadre.

| Catégorie | Salaire brut mensuel moyen |
|---|---|
| Cadre | 5 322 € |
| Technicien | 3 320 € |
| Employé | 2 774 € |
| Ouvrier | 2 564 € |

L'écart de rémunération entre femmes et hommes est de 2,2 % en moyenne (3 447 € contre 3 523 €). C'est un écart brut : il n'est pas corrigé des différences de catégorie, d'ancienneté ou de temps de travail.

**L'absentéisme santé est de 2,2 %, concentré sur la production et la maintenance.** Les salariés cumulent 11 355 jours d'absence, soit 13,3 % du temps théorique, dont 75,5 % de congés payés. La maladie et l'accident du travail représentent 1 881 jours, soit un taux d'absentéisme de 2,20 %. Le taux est de 3,11 % chez les ouvriers et de 2,73 % chez les techniciens, contre 1,19 % chez les employés et 1,17 % chez les cadres. La production (848 jours) et la maintenance (353 jours) concentrent 64 % des jours de santé.

**La formation touche trois salariés sur quatre.** 5 103 heures ont été dispensées sur 412 sessions, à 259 salariés, soit un taux de couverture de 75,3 % et 19,7 heures par salarié formé. Un tiers des heures (33,5 %) sont des formations obligatoires. Le management d'équipe est le premier thème (1 029 heures), devant l'anglais professionnel (746 heures) et Excel avancé (602 heures).

**La sélection pèse les deux tiers du délai de recrutement.** Sur 55 postes ouverts, 48 sont pourvus (87,3 %) et 7 restent en cours. Le délai moyen entre l'ouverture du poste et l'arrivée est de 94 jours, dont 64 pour la sélection et 20 pour l'intégration. Grenoble recrute en 75 jours contre 94 à Lyon et 97 à Annecy. La production concentre 19 postes ouverts ; 17 des 48 arrivées ont lieu en septembre.

Ces écarts sont descriptifs. Les effectifs par catégorie et par service sont faibles (11 à 124 salariés), et un écart de quelques points ne dit rien de sa cause.

## Modèle de données

Schéma en étoile : une dimension salariés, un calendrier, quatre tables de faits, six relations.

```
Dim_Salarie[matricule]    1 ──→ N   Fait_Paie[matricule]
Dim_Salarie[matricule]    1 ──→ N   Fait_Absences[matricule]
Dim_Salarie[matricule]    1 ──→ N   Fait_Formation[matricule]
Dim_Salarie[matricule]    1 ──→ N   Fait_Recrutement[matricule_recrute]
Dim_Calendrier[Date]      1 ──→ N   Fait_Paie[mois_date]
Dim_Calendrier[Date]      1 ──→ N   Fait_Absences[date_debut]
```

| Table | Lignes | Rôle |
|---|---|---|
| `Dim_Salarie` | 388 | Un salarié par ligne ; porte l'âge, l'ancienneté, le statut et les indicateurs d'entrée et de sortie. |
| `Dim_Calendrier` | 731 | Une ligne par jour, du 01/01/2024 au 31/12/2025 ; marquée comme table de dates. |
| `Fait_Paie` | 4 184 | Un bulletin par salarié et par mois. |
| `Fait_Absences` | 2 488 | Une absence par ligne. |
| `Fait_Formation` | 412 | Une session suivie par ligne. |
| `Fait_Recrutement` | 55 | Un poste ouvert par ligne, avec les délais de chaque étape. |

Le modèle compte 37 mesures DAX, rangées en cinq dossiers (*Effectif*, *Masse salariale*, *Absences*, *Formation*, *Recrutement*). Le détail, avec les conventions de calcul, est dans [`docs/modele-donnees.md`](docs/modele-donnees.md).

## Structure du dépôt

```
.
├── dashboard/
│   └── Dashboard_RH_Mecanique_Alpine.pbix   rapport Power BI (5 pages)
├── scripts/
│   └── preparation_donnees.py               nettoyage, enrichissement, export des 6 tables
├── data/
│   └── README.md                            dictionnaire des données (les fichiers ne sont pas versionnés)
├── docs/
│   ├── modele-donnees.md                    modèle, transformations, mesures DAX, contrôle des chiffres
│   └── images/                              captures des cinq pages
├── .gitignore
├── LICENSE
└── README.md
```

## Ouvrir le rapport

**Prérequis** : Power BI Desktop (Windows), version récente.

1. Cloner le dépôt et ouvrir `dashboard/Dashboard_RH_Mecanique_Alpine.pbix`.
2. Le rapport contient ses données (mode Import) : il s'affiche sans autre fichier.
3. Pour **actualiser** les données, le classeur Excel doit être accessible. La source enregistrée dans le rapport est un chemin local au poste d'origine (`Modele_RH_PowerBI.xlsx`) : le modifier dans *Accueil › Transformer les données › Paramètres de la source de données*.
4. Pour **régénérer le classeur**, placer `donnees_RH_entrainement.xlsx` dans `data/` et lancer :

   ```
   python scripts/preparation_donnees.py --source data/donnees_RH_entrainement.xlsx --sortie data/Modele_RH_PowerBI.xlsx --reperes
   ```

   Dépendances : `pandas`, `numpy`, `openpyxl`. L'option `--reperes` affiche les indicateurs à retrouver dans le rapport.

Le nettoyage se fait dans le script, pas dans Power Query : actualiser le rapport suffit si le classeur du modèle est à jour, mais il faut d'abord relancer le script si le classeur source change.

## Limites

- Le jeu de données est fictif : les résultats illustrent la méthode, pas une situation réelle.
- Les dates de référence sont figées. L'âge, l'ancienneté et le statut (en poste ou sorti) sont calculés au 31/12/2025 dans le script, et les mesures d'entrées, de sorties, de turnover et d'absentéisme visent l'année 2025. Le rapport ne se met pas à jour tout seul avec une nouvelle année.
- Trois salariés (`M00051`, `M00278`, `M00304`) ont une date de sortie antérieure à leur date d'entrée. Ils sont comptés comme sortis, hors turnover 2025, et cumulent 19 bulletins et 12 absences postérieurs à leur sortie. S'ils étaient en poste, l'effectif passerait à 347 et le turnover à 12,0 %. Le point est à confirmer auprès du SIRH.
- Huit salariés n'ont pas de date de naissance : ils sont comptés dans l'effectif mais exclus de l'âge moyen et de la pyramide des âges.
- Six bulletins affichent un brut mensuel de 28 k€ à 61 k€ (un salaire annuel saisi dans le champ mensuel). Ils restent dans la masse salariale et sortent du salaire moyen et médian.
- Le taux d'absentéisme repose sur un dénominateur forfaitaire de 252 jours ouvrés par salarié, sans correction du temps partiel ni des entrées et sorties en cours d'année au-delà de l'effectif moyen.
- Le coût employeur est la somme du brut et des charges patronales ; les primes ne sont pas ajoutées.
- Les délais du recrutement ne portent pas sur les mêmes postes : 55 pour la publication (14 jours), 48 pour la sélection, l'intégration et le total. La somme des trois étapes (98 jours) dépasse donc le délai total (94 jours) ; sur les 48 postes pourvus, la publication dure 10,2 jours.
- Les cartes d'indicateurs abrègent les grands nombres (« 15M € », « 2K ») : les valeurs exactes figurent dans [`docs/modele-donnees.md`](docs/modele-donnees.md).
- Le rapport ne comporte pas de segments (site, service, période) : chaque page présente l'ensemble de l'entreprise, et l'on croise les dimensions en cliquant dans les graphiques.
- La formation et le recrutement ne sont pas reliés au calendrier ; leurs graphiques mensuels utilisent des colonnes texte `AAAA-MM`.

## Licence

Projet distribué sous licence MIT : voir le fichier [LICENSE](LICENSE). Cette licence couvre le rapport et le code, pas le jeu de données.
