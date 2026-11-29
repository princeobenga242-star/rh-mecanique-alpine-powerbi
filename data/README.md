# Données

Le jeu de données est entièrement fictif : l'onglet `LISEZ-MOI` du classeur source l'annonce comme tel (société fictive Mécanique Alpine, trois sites, année 2025 ; noms, dates et salaires générés aléatoirement). Les fichiers ne sont pas versionnés (voir `.gitignore`). Ce document décrit leur structure.

## Chaîne de préparation

```
donnees_RH_entrainement.xlsx  ──►  scripts/preparation_donnees.py  ──►  Modele_RH_PowerBI.xlsx
   (source, 5 onglets)               nettoyage + enrichissement            (6 onglets, lus par Power BI)
```

Le classeur source regroupe cinq exports qui viennent de systèmes différents : les formats ne sont pas homogènes d'un onglet à l'autre, et les clés (matricules) ne s'écrivent pas de la même façon. Le script corrige ces défauts, écrit le modèle en étoile et affiche, avec l'option `--reperes`, les indicateurs à retrouver à l'identique dans le rapport.

## Source : cinq onglets

| Onglet | Lignes | Colonnes |
|---|---|---|
| `SIRH_effectif` | 400 | `matricule`, `nom`, `prenom`, `sexe`, `date_naissance`, `date_entree`, `date_sortie`, `motif_sortie`, `type_contrat`, `site`, `service`, `categorie`, `temps_travail` |
| `Paie` | 4 204 | `matricule_paie`, `mois`, `brut_mensuel`, `primes`, `charges_patronales` |
| `Absences` | 2 503 | `id_absence`, `matricule`, `type_absence`, `date_debut`, `date_fin`, `duree_jours`, `unite` |
| `Formation` | 420 | `matricule`, `date_formation`, `intitule`, `heures`, `obligatoire` |
| `Recrutements` | 55 | `id_poste`, `matricule_recrute`, `intitule`, `service`, `site`, `type_contrat`, `date_ouverture`, `date_publication`, `date_signature`, `date_arrivee` |

## Défauts relevés et traitement

| Défaut | Ampleur | Traitement |
|---|---|---|
| Dates en deux formats (`2024-10-26` et `27/09/2024`) dans les colonnes de dates | effectif, absences, formation, recrutements | lecture des deux formats ; 0 date perdue |
| Matricules écrits `M00145`, `M156`, `156`, `m00156` | les cinq feuilles | format unique `M00000` |
| `temps_travail` saisi en `100 %`, `80%`, `1,0`, `0.8` | 206 valeurs sur 400 | ratio entre 0 et 1 |
| `mois` de la paie en `2025-07` et `11/2025` | 778 lignes | lecture des deux formats |
| Libellés incohérents (casse, accents, abréviations) : sexe, contrat, site, service, catégorie, type d'absence, « obligatoire » | plusieurs feuilles | table de correspondance vers un libellé unique |
| Lignes strictement dupliquées dans l'effectif | 12 | supprimées (400 → 388 salariés) |
| Absences dont la fin précède le début | 52 | dates remises dans l'ordre |
| Postes dont la publication précède l'ouverture | 3 | dates remises dans l'ordre |
| Bulletins dont le brut mensuel dépasse 15 000 € (salaire annuel saisi dans le champ mensuel) | 6 | conservés, marqués `anomalie_brut = "Anomalie"`, exclus du salaire moyen et médian |
| Matricules absents du SIRH (série `M009xx`) | 20 bulletins, 15 absences, 8 formations | exclus |

Ne sont pas corrigés, faute de pouvoir trancher sans l'avis du SIRH :

- 8 salariés sans date de naissance (ils restent dans l'effectif, hors âge moyen et pyramide des âges) ;
- 3 salariés dont la date de sortie précède la date d'entrée (`M00051`, `M00278`, `M00304`) : ils sont comptés comme sortis, hors turnover 2025, et cumulent 19 bulletins et 12 absences postérieurs à leur sortie ;
- des montants de brut très faibles, conservés : ils correspondent à des mois incomplets (entrée ou sortie en cours de mois).

## `Dim_Salarie` : 388 lignes, 23 colonnes

Un salarié par ligne (`matricule` est unique).

| Colonne | Description |
|---|---|
| `matricule` | Clé de la table, format `M00000`. |
| `nom_complet`, `sexe`, `sexe_libelle` | Identité fictive ; sexe `H` ou `F` et son libellé (Hommes, Femmes). |
| `date_naissance`, `age`, `tranche_age` | Âge au 31/12/2025, en tranches : moins de 25 ans, 25-34, 35-44, 45-54, 55 ans et plus. |
| `date_entree`, `annee_entree`, `entree_2025` | Entrée dans l'entreprise ; indicateur 0/1 pour les entrées de 2025. |
| `date_sortie`, `annee_sortie`, `sortie_2025`, `motif_sortie` | Sortie ; indicateur 0/1 pour les sorties de 2025 ; motif. |
| `statut` | `En poste` si aucune date de sortie, sinon `Sorti`. |
| `type_contrat` | CDI, CDD ou Alternance. |
| `site`, `service`, `categorie` | Annecy, Lyon, Grenoble ; 10 services ; Ouvrier, Technicien, Employe, Cadre. |
| `temps_travail`, `temps_plein` | Quotité entre 0 et 1 ; Temps plein ou Temps partiel. |
| `anciennete_annees`, `tranche_anciennete` | Ancienneté à la sortie, ou au 31/12/2025 pour les salariés en poste ; tranches : moins de 1 an, 1-3, 3-5, 5-10, plus de 10 ans. |

## `Dim_Calendrier` : 731 lignes, 9 colonnes

Une ligne par jour du 1er janvier 2024 au 31 décembre 2025 : `Date`, `Annee`, `Trimestre` (T1 à T4), `Mois`, `Nom_Mois`, `Mois_Court`, `Annee_Mois`, `Num_Jour` (0 = lundi), `Est_Ouvre` (0 le week-end, 1 sinon ; les jours fériés ne sont pas retirés).

## `Fait_Paie` : 4 184 lignes, 12 colonnes

Un bulletin par salarié et par mois, sur 2025.

| Colonne | Description |
|---|---|
| `matricule`, `mois_date`, `annee`, `mois_num`, `annee_mois` | Salarié et mois du bulletin (`mois_date` est le premier jour du mois). |
| `brut_mensuel`, `primes`, `charges_patronales` | Montants en euros. |
| `remuneration_totale` | `brut_mensuel` + `primes`. |
| `cout_total` | `brut_mensuel` + `charges_patronales` ; les primes ne sont pas ajoutées. |
| `taux_charges_pct` | `charges_patronales` / `brut_mensuel` × 100. |
| `anomalie_brut` | `Anomalie` si le brut mensuel dépasse 15 000 €, sinon `Valide`. |

## `Fait_Absences` : 2 488 lignes, 11 colonnes

| Colonne | Description |
|---|---|
| `id_absence`, `matricule` | Identifiant de l'absence et salarié concerné. |
| `type_absence` | Conges payes, Maladie, RTT, Accident du travail, Maternite. |
| `categorie_absence` | `Non planifiee` pour la maladie et l'accident du travail, `Planifiee` pour le reste. |
| `date_debut`, `date_fin`, `duree_jours`, `unite` | Période et durée en jours ouvrés. |
| `absence_sante` | `duree_jours` pour la maladie et l'accident du travail, 0 sinon : base du taux d'absentéisme. |
| `annee_absence`, `mois_absence` | Décomposition de `date_debut`. |

## `Fait_Formation` : 412 lignes, 7 colonnes

Une session suivie par un salarié : `matricule`, `date_formation`, `annee_formation`, `mois_formation`, `intitule` (9 thèmes), `heures`, `obligatoire` (Oui ou Non).

## `Fait_Recrutement` : 55 lignes, 17 colonnes

Un poste ouvert par ligne.

| Colonne | Description |
|---|---|
| `id_poste`, `matricule_recrute` | Poste et salarié recruté ; vide pour les 7 postes encore en cours. |
| `intitule`, `categorie_poste`, `service`, `site`, `type_contrat` | Description du poste ; `categorie_poste` est la partie de l'intitulé avant le tiret. |
| `statut_poste` | `Pourvu` si une date d'arrivée existe, sinon `En cours`. |
| `date_ouverture`, `date_publication`, `date_signature`, `date_arrivee`, `mois_arrivee` | Étapes du recrutement. |
| `delai_publication` | Jours entre l'ouverture et la publication (55 postes). |
| `delai_selection` | Jours entre la publication et la signature (48 postes pourvus). |
| `delai_integration` | Jours entre la signature et l'arrivée (48 postes pourvus). |
| `delai_total` | Jours entre l'ouverture et l'arrivée (48 postes pourvus). |

## Remarques

- Les noms, dates et salaires sont fictifs : le jeu de données ne contient aucune information sur une personne réelle.
- Les montants sont exprimés en euros.
- Le script lit le classeur source et écrit le modèle à l'emplacement donné par `--sortie` ; il écrit aussi `rapport_preparation.txt`, le journal des corrections, à côté du modèle.
