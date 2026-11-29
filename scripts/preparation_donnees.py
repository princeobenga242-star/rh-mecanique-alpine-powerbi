"""Préparation des données RH de Mécanique Alpine pour Power BI.

Lit le classeur source (SIRH, paie, absences, formation, recrutements), corrige les
défauts de saisie et écrit un classeur en étoile de six onglets :
Dim_Salarie, Dim_Calendrier, Fait_Paie, Fait_Absences, Fait_Formation, Fait_Recrutement.

Utilisation :
    python scripts/preparation_donnees.py \
        --source data/donnees_RH_entrainement.xlsx \
        --sortie data/Modele_RH_PowerBI.xlsx \
        --reperes

Dépendances : pandas, numpy, openpyxl.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DATE_REF = pd.Timestamp('2025-12-31')   # date de référence : stock au 31/12/2025
JOURS_OUVRES_2025 = 252                 # jours ouvrés 2025 en France, congés non déduits
SEUIL_ANOMALIE_BRUT = 15000             # au-delà : salaire annuel saisi dans le champ mensuel

SERVICES = {
    'ACHATS': 'Achats', 'COMMERCIAL': 'Commercial', 'FINANCE': 'Finance', 'IT': 'IT',
    'LOGISTIQUE': 'Logistique', 'MAINTENANCE': 'Maintenance', 'PRODUCTION': 'Production',
    'QUALITE': 'Qualite', 'R&D': 'R&D', 'RH': 'RH',
}

journal = []


def log(message):
    """Garde une trace des corrections appliquées et l'affiche."""
    journal.append(message)
    print(message)


# ------------------------------------------------------------------ utilitaires

def parse_dates(serie):
    """Lit une colonne qui mélange le format ISO (2024-10-26) et le format français (27/09/2024)."""
    s = serie.astype(str).str.strip().replace({'nan': None, 'NaT': None, '': None})
    iso = pd.to_datetime(s, format='mixed', dayfirst=False, errors='coerce')
    fr = pd.to_datetime(s, format='%d/%m/%Y', errors='coerce')
    return iso.fillna(fr)


def norm_matricule(serie):
    """Aligne les matricules sur le format M00000 (M156, 156 et m00156 deviennent M00156)."""
    num = serie.astype(str).str.strip().str.upper().str.extract(r'M?0*(\d+)')[0]
    return np.where(num.notna(), 'M' + num.fillna('0').str.zfill(5), None)


def nettoyer_texte(df):
    """Retire les espaces parasites et remplace les chaînes vides par des valeurs manquantes."""
    for col in df.columns:
        if df[col].dtype == object or str(df[col].dtype) == 'str':
            df[col] = df[col].astype(str).str.strip().replace({'nan': None, 'None': None, '': None})
    return df


def normaliser_service(serie):
    return serie.str.upper().str.replace('É', 'E', regex=False).replace(SERVICES)


def en_nombre(serie):
    """Convertit en nombre en acceptant la virgule décimale."""
    return pd.to_numeric(serie.astype(str).str.replace(',', '.', regex=False).str.strip(),
                         errors='coerce')


# ------------------------------------------------------------------ 1. effectif

def preparer_effectif(src):
    eff = nettoyer_texte(pd.read_excel(src, sheet_name='SIRH_effectif'))
    log(f'Effectif source : {len(eff)} lignes')

    avant = len(eff)
    eff = eff.drop_duplicates()
    log(f'  doublons stricts supprimés : {avant - len(eff)}')

    eff['matricule'] = norm_matricule(eff['matricule'])
    eff = eff.drop_duplicates(subset='matricule', keep='first')
    log(f'  salariés uniques : {len(eff)}')

    eff['sexe'] = (eff['sexe'].str.upper()
                   .replace({'HOMME': 'H', 'FEMME': 'F', 'M': 'H'}))

    contrat = (eff['type_contrat'].str.upper()
               .str.replace('.', '', regex=False)
               .str.replace(' ', '', regex=False)
               .str.replace("'", '', regex=False))
    eff['type_contrat'] = contrat.replace({
        'CDI': 'CDI', 'CDD': 'CDD', 'ALTERNANCE': 'Alternance',
        'APPRENTISSAGE': 'Alternance', 'CONTRATDAPPRENTISSAGE': 'Alternance'})

    eff['site'] = eff['site'].str.title()
    eff['service'] = normaliser_service(eff['service'])
    eff['categorie'] = eff['categorie'].str.title().replace({'Employé': 'Employe'})

    # temps de travail saisi en 100 %, 80%, 1,0 ou 0.8 : ramené à un ratio entre 0 et 1
    tt = (eff['temps_travail'].astype(str).str.strip()
          .str.replace('%', '', regex=False)
          .str.replace(',', '.', regex=False)
          .str.strip())
    tt = pd.to_numeric(tt, errors='coerce')
    tt = np.where(tt > 1, tt / 100, tt)
    eff['temps_travail'] = pd.Series(tt, index=eff.index).round(2)
    log(f'  temps_travail manquants : {eff["temps_travail"].isna().sum()}')
    eff['temps_plein'] = np.where(eff['temps_travail'] >= 1, 'Temps plein', 'Temps partiel')

    for col in ['date_naissance', 'date_entree', 'date_sortie']:
        eff[col] = parse_dates(eff[col])
        log(f'  {col} non renseignées : {eff[col].isna().sum()}')

    eff['motif_sortie'] = eff['motif_sortie'].str.strip().str.capitalize().replace({
        'Fin de cdd': 'Fin de CDD', "Fin d'alternance": "Fin d'alternance",
        'Rupture conventionnelle': 'Rupture conventionnelle',
        'Mutation intra-groupe': 'Mutation intra-groupe'})

    eff['statut'] = np.where(eff['date_sortie'].isna(), 'En poste', 'Sorti')
    eff['age'] = ((DATE_REF - eff['date_naissance']).dt.days / 365.25).round(0)
    eff['tranche_age'] = pd.cut(eff['age'], [0, 25, 35, 45, 55, 100],
                                labels=['Moins de 25 ans', '25-34 ans', '35-44 ans',
                                        '45-54 ans', '55 ans et plus'], right=False)
    fin = eff['date_sortie'].fillna(DATE_REF)
    eff['anciennete_annees'] = ((fin - eff['date_entree']).dt.days / 365.25).round(1)
    eff['tranche_anciennete'] = pd.cut(eff['anciennete_annees'], [-1, 1, 3, 5, 10, 50],
                                       labels=['Moins de 1 an', '1-3 ans', '3-5 ans',
                                               '5-10 ans', 'Plus de 10 ans'])
    eff['annee_entree'] = eff['date_entree'].dt.year
    eff['annee_sortie'] = eff['date_sortie'].dt.year
    eff['sortie_2025'] = np.where(eff['annee_sortie'] == 2025, 1, 0)
    eff['entree_2025'] = np.where(eff['annee_entree'] == 2025, 1, 0)
    eff['nom_complet'] = eff['prenom'].fillna('') + ' ' + eff['nom'].fillna('')
    eff['sexe_libelle'] = eff['sexe'].map({'H': 'Hommes', 'F': 'Femmes'})

    return eff[['matricule', 'nom_complet', 'sexe', 'sexe_libelle', 'date_naissance',
                'age', 'tranche_age', 'date_entree', 'date_sortie', 'annee_entree',
                'annee_sortie', 'entree_2025', 'sortie_2025', 'motif_sortie', 'statut',
                'type_contrat', 'site', 'service', 'categorie', 'temps_travail',
                'temps_plein', 'anciennete_annees', 'tranche_anciennete']].copy()


# --------------------------------------------------------------------- 2. paie

def preparer_paie(src, referentiel):
    paie = pd.read_excel(src, sheet_name='Paie')
    paie['matricule'] = norm_matricule(paie['matricule_paie'])
    log(f'\nPaie source : {len(paie)} lignes')

    mois = paie['mois'].astype(str).str.strip()
    d1 = pd.to_datetime(mois, format='%Y-%m', errors='coerce')
    d2 = pd.to_datetime(mois, format='%m/%Y', errors='coerce')
    paie['mois_date'] = d1.fillna(d2)
    log(f'  mois non lus : {paie["mois_date"].isna().sum()}')

    for col in ['brut_mensuel', 'primes', 'charges_patronales']:
        paie[col] = en_nombre(paie[col])

    orphelins = sorted(set(paie['matricule']) - referentiel)
    log(f'  matricules absents du SIRH : {len(orphelins)} '
        f'({paie["matricule"].isin(orphelins).sum()} lignes) -> exclus')
    paie = paie[paie['matricule'].isin(referentiel)].copy()

    # Anomalie : brut mensuel hors de toute grille (salaire annuel saisi dans un champ mensuel).
    # Les montants faibles sont des mois incomplets (entrée ou sortie en cours de mois) : conservés.
    paie['anomalie_brut'] = np.where(paie['brut_mensuel'] > SEUIL_ANOMALIE_BRUT, 'Anomalie', 'Valide')
    log(f'  lignes de brut anormales : {(paie["anomalie_brut"] == "Anomalie").sum()}')

    paie['cout_total'] = (paie['brut_mensuel'] + paie['charges_patronales']).round(2)
    paie['remuneration_totale'] = (paie['brut_mensuel'] + paie['primes']).round(2)
    paie['annee'] = paie['mois_date'].dt.year
    paie['mois_num'] = paie['mois_date'].dt.month
    paie['annee_mois'] = paie['mois_date'].dt.strftime('%Y-%m')
    paie['taux_charges_pct'] = np.where(paie['brut_mensuel'] > 0,
                                        (paie['charges_patronales'] / paie['brut_mensuel'] * 100).round(1),
                                        np.nan)
    fait = paie[['matricule', 'annee_mois', 'mois_date', 'annee', 'mois_num',
                 'brut_mensuel', 'primes', 'remuneration_totale', 'charges_patronales',
                 'cout_total', 'taux_charges_pct', 'anomalie_brut']].copy()
    log(f'  lignes retenues : {len(fait)}')
    return fait


# ---------------------------------------------------------------- 3. absences

def preparer_absences(src, referentiel):
    ab = nettoyer_texte(pd.read_excel(src, sheet_name='Absences'))
    log(f'\nAbsences source : {len(ab)} lignes')
    ab['matricule'] = norm_matricule(ab['matricule'])

    t = ab['type_absence'].str.lower().str.replace('é', 'e', regex=False).str.replace('_', ' ', regex=False)
    ab['type_absence'] = t.replace({
        'cp': 'Conges payes', 'conges payes': 'Conges payes', 'rtt': 'RTT',
        'maladie': 'Maladie', 'at': 'Accident du travail',
        'accident du travail': 'Accident du travail', 'accident travail': 'Accident du travail',
        'maternite': 'Maternite', 'paternite': 'Paternite',
        'conge sans solde': 'Conge sans solde', 'sans solde': 'Conge sans solde',
        'formation': 'Formation', 'autre': 'Autre'})

    ab['date_debut'] = parse_dates(ab['date_debut'])
    ab['date_fin'] = parse_dates(ab['date_fin'])
    inversees = ab['date_fin'] < ab['date_debut']
    log(f'  dates inversées corrigées : {inversees.sum()}')
    ab.loc[inversees, ['date_debut', 'date_fin']] = ab.loc[inversees, ['date_fin', 'date_debut']].values

    orphelins = sorted(set(ab['matricule']) - referentiel)
    log(f'  matricules absents du SIRH : {len(orphelins)} '
        f'({ab["matricule"].isin(orphelins).sum()} lignes) -> exclus')
    ab = ab[ab['matricule'].isin(referentiel)].copy()

    sante = ab['type_absence'].isin(['Maladie', 'Accident du travail'])
    ab['unite'] = ab['unite'].str.lower()
    ab['annee_absence'] = ab['date_debut'].dt.year
    ab['mois_absence'] = ab['date_debut'].dt.strftime('%Y-%m')
    ab['categorie_absence'] = np.where(sante, 'Non planifiee', 'Planifiee')
    ab['absence_sante'] = np.where(sante, ab['duree_jours'], 0)
    fait = ab[['id_absence', 'matricule', 'type_absence', 'categorie_absence', 'date_debut',
               'date_fin', 'duree_jours', 'absence_sante', 'unite', 'annee_absence',
               'mois_absence']].copy()
    log(f'  lignes retenues : {len(fait)}')
    return fait


# --------------------------------------------------------------- 4. formation

def preparer_formation(src, referentiel):
    form = nettoyer_texte(pd.read_excel(src, sheet_name='Formation'))
    log(f'\nFormation source : {len(form)} lignes')
    form['matricule'] = norm_matricule(form['matricule'])
    form['date_formation'] = parse_dates(form['date_formation'])
    form['heures'] = en_nombre(form['heures'])
    ob = form['obligatoire'].astype(str).str.strip().str.lower()
    form['obligatoire'] = ob.replace({'o': 'Oui', 'oui': 'Oui', '1': 'Oui', '1.0': 'Oui', 'true': 'Oui',
                                      'n': 'Non', 'non': 'Non', '0': 'Non', '0.0': 'Non', 'false': 'Non'})
    orphelins = sorted(set(form['matricule']) - referentiel)
    log(f'  matricules absents du SIRH : {len(orphelins)} '
        f'({form["matricule"].isin(orphelins).sum()} lignes) -> exclus')
    form = form[form['matricule'].isin(referentiel)].copy()
    form['annee_formation'] = form['date_formation'].dt.year
    form['mois_formation'] = form['date_formation'].dt.strftime('%Y-%m')
    fait = form[['matricule', 'date_formation', 'annee_formation', 'mois_formation',
                 'intitule', 'heures', 'obligatoire']].copy()
    log(f'  lignes retenues : {len(fait)}')
    return fait


# ------------------------------------------------------------- 5. recrutement

def preparer_recrutement(src):
    rec = nettoyer_texte(pd.read_excel(src, sheet_name='Recrutements'))
    log(f'\nRecrutement source : {len(rec)} lignes')
    rec['matricule_recrute'] = norm_matricule(rec['matricule_recrute'])
    rec['matricule_recrute'] = rec['matricule_recrute'].where(rec['matricule_recrute'] != 'M00000')
    rec['type_contrat'] = rec['type_contrat'].str.upper().str.replace('.', '', regex=False)
    rec['service'] = normaliser_service(rec['service'])
    rec['site'] = rec['site'].str.title()
    for col in ['date_ouverture', 'date_publication', 'date_signature', 'date_arrivee']:
        rec[col] = parse_dates(rec[col])
        log(f'  {col} non renseignées : {rec[col].isna().sum()}')

    inversees = rec['date_publication'] < rec['date_ouverture']
    log(f'  ouverture / publication inversées corrigées : {inversees.sum()}')
    rec.loc[inversees, ['date_ouverture', 'date_publication']] = \
        rec.loc[inversees, ['date_publication', 'date_ouverture']].values

    rec['statut_poste'] = np.where(rec['date_arrivee'].notna(), 'Pourvu', 'En cours')
    rec['delai_publication'] = (rec['date_publication'] - rec['date_ouverture']).dt.days
    rec['delai_selection'] = (rec['date_signature'] - rec['date_publication']).dt.days
    rec['delai_integration'] = (rec['date_arrivee'] - rec['date_signature']).dt.days
    rec['delai_total'] = (rec['date_arrivee'] - rec['date_ouverture']).dt.days
    rec['categorie_poste'] = rec['intitule'].str.split('-').str[0].str.strip()
    rec['mois_arrivee'] = rec['date_arrivee'].dt.strftime('%Y-%m')
    log(f'  postes pourvus : {(rec["statut_poste"] == "Pourvu").sum()} / '
        f'en cours : {(rec["statut_poste"] == "En cours").sum()}')
    log(f'  délai total moyen : {rec["delai_total"].mean():.0f} jours')

    return rec[['id_poste', 'matricule_recrute', 'intitule', 'categorie_poste', 'service', 'site',
                'type_contrat', 'statut_poste', 'date_ouverture', 'date_publication',
                'date_signature', 'date_arrivee', 'mois_arrivee', 'delai_publication',
                'delai_selection', 'delai_integration', 'delai_total']].copy()


# ------------------------------------------------------------- 6. calendrier

def construire_calendrier():
    cal = pd.DataFrame({'Date': pd.date_range('2024-01-01', '2025-12-31', freq='D')})
    cal['Annee'] = cal['Date'].dt.year
    cal['Trimestre'] = 'T' + cal['Date'].dt.quarter.astype(str)
    cal['Mois'] = cal['Date'].dt.month
    mois_fr = {1: 'Janvier', 2: 'Fevrier', 3: 'Mars', 4: 'Avril', 5: 'Mai', 6: 'Juin', 7: 'Juillet',
               8: 'Aout', 9: 'Septembre', 10: 'Octobre', 11: 'Novembre', 12: 'Decembre'}
    cal['Nom_Mois'] = cal['Mois'].map(mois_fr)
    cal['Mois_Court'] = cal['Nom_Mois'].str[:3]
    cal['Annee_Mois'] = cal['Date'].dt.strftime('%Y-%m')
    cal['Num_Jour'] = cal['Date'].dt.dayofweek
    cal['Est_Ouvre'] = (~cal['Num_Jour'].isin([5, 6])).astype(int)
    return cal[['Date', 'Annee', 'Trimestre', 'Mois', 'Nom_Mois', 'Mois_Court', 'Annee_Mois',
                'Num_Jour', 'Est_Ouvre']]


# --------------------------------------------------------- 7. repères de contrôle

def afficher_reperes(dim_sal, fait_paie, fait_abs, fait_form, fait_rec):
    """Affiche les indicateurs à retrouver à l'identique dans le rapport."""
    print('\n' + '=' * 62)
    print('REPÈRES DE CONTRÔLE (à retrouver dans Power BI)')
    print('=' * 62)
    en_poste = dim_sal[dim_sal['statut'] == 'En poste']
    eff_fin = len(en_poste)
    sorties = int(dim_sal['sortie_2025'].sum())
    entrees = int(dim_sal['entree_2025'].sum())
    eff_debut = eff_fin - entrees + sorties
    eff_moyen = (eff_debut + eff_fin) / 2
    print(f'Effectif en poste au 31/12/2025 : {eff_fin}')
    print(f'Effectif total du fichier       : {len(dim_sal)} (dont {len(dim_sal) - eff_fin} sortis)')
    print(f'Entrées 2025 : {entrees} | Sorties 2025 : {sorties} | Effectif moyen : {eff_moyen:.1f}')
    print(f'Turnover 2025 (sorties / effectif moyen) : {sorties / eff_moyen * 100:.2f} %')
    print(f'Part CDI : {(en_poste["type_contrat"] == "CDI").mean() * 100:.1f} %')
    print(f'Part femmes : {(en_poste["sexe"] == "F").mean() * 100:.1f} %')
    print(f'Âge moyen : {en_poste["age"].mean():.1f} ans | '
          f'Ancienneté moyenne : {en_poste["anciennete_annees"].mean():.1f} ans')
    print(f'Temps partiel : {(en_poste["temps_plein"] == "Temps partiel").sum()} salariés')
    print('\nEffectif par site :')
    print(en_poste['site'].value_counts().to_string())
    print('\nEffectif par service :')
    print(en_poste['service'].value_counts().to_string())
    print('\nEffectif par catégorie :')
    print(en_poste['categorie'].value_counts().to_string())
    print('\nMotifs de sortie :')
    print(dim_sal[dim_sal['statut'] == 'Sorti']['motif_sortie'].value_counts().to_string())

    p25 = fait_paie[fait_paie['annee'] == 2025]
    valide = p25[p25['anomalie_brut'] == 'Valide']
    print(f'\nMasse salariale brute 2025 : {p25["brut_mensuel"].sum():,.0f} EUR')
    print(f'  dont lignes valides      : {valide["brut_mensuel"].sum():,.0f} EUR ({len(valide)} lignes)')
    print(f'Primes 2025               : {p25["primes"].sum():,.0f} EUR')
    print(f'Charges patronales 2025   : {p25["charges_patronales"].sum():,.0f} EUR')
    print(f'Coût total employeur 2025 : {p25["cout_total"].sum():,.0f} EUR')
    print(f'Taux de charges moyen     : '
          f'{p25["charges_patronales"].sum() / p25["brut_mensuel"].sum() * 100:.1f} %')
    print(f'Salaire brut mensuel moyen (hors anomalies) : {valide["brut_mensuel"].mean():,.0f} EUR')
    print(f'Salaire brut mensuel médian (hors anomalies): {valide["brut_mensuel"].median():,.0f} EUR')

    sal_cat = valide.merge(dim_sal[['matricule', 'categorie', 'sexe_libelle', 'site']], on='matricule')
    print('\nSalaire moyen par catégorie (hors anomalies) :')
    print(sal_cat.groupby('categorie')['brut_mensuel'].mean().round(0).sort_values(ascending=False).to_string())
    print('\nSalaire moyen par sexe :')
    print(sal_cat.groupby('sexe_libelle')['brut_mensuel'].mean().round(0).to_string())
    print('\nMasse salariale par mois :')
    print(p25.groupby('annee_mois')['brut_mensuel'].sum().round(0).to_string())

    a25 = fait_abs[fait_abs['annee_absence'] == 2025]
    jours = a25['duree_jours'].sum()
    jours_sante = a25['absence_sante'].sum()
    print(f'\nJours d\'absence 2025 : {jours:,}')
    print(f'  dont non planifiées (maladie + AT) : {jours_sante:,}')
    print(f'Salariés concernés : {a25["matricule"].nunique()}')
    print(f'Taux d\'absence global (jours / (effectif moyen x {JOURS_OUVRES_2025})) : '
          f'{jours / (eff_moyen * JOURS_OUVRES_2025) * 100:.2f} %')
    print(f'Taux d\'absentéisme santé : {jours_sante / (eff_moyen * JOURS_OUVRES_2025) * 100:.2f} %')
    print('\nJours par type d\'absence :')
    print(a25.groupby('type_absence')['duree_jours'].sum().sort_values(ascending=False).to_string())
    abs_svc = a25.merge(dim_sal[['matricule', 'service', 'site']], on='matricule')
    print('\nJours d\'absence par service :')
    print(abs_svc.groupby('service')['duree_jours'].sum().sort_values(ascending=False).to_string())
    print('\nJours santé par service :')
    print(abs_svc.groupby('service')['absence_sante'].sum().sort_values(ascending=False).to_string())

    f25 = fait_form[fait_form['annee_formation'] == 2025]
    print(f'\nHeures de formation 2025 : {f25["heures"].sum():,.0f} h')
    print(f'Sessions : {len(f25)} | Salariés formés : {f25["matricule"].nunique()}')
    print(f'Taux de couverture : {f25["matricule"].nunique() / eff_fin * 100:.1f} %')
    print(f'Heures par salarié formé : {f25["heures"].sum() / f25["matricule"].nunique():.1f} h')
    print(f'Heures par salarié en poste : {f25["heures"].sum() / eff_fin:.1f} h')
    print(f'Part obligatoire : '
          f'{f25[f25["obligatoire"] == "Oui"]["heures"].sum() / f25["heures"].sum() * 100:.1f} %')

    pourvus = fait_rec[fait_rec['statut_poste'] == 'Pourvu']
    print(f'\nPostes ouverts : {len(fait_rec)} | Pourvus : {len(pourvus)} | '
          f'En cours : {(fait_rec["statut_poste"] == "En cours").sum()}')
    print(f'Taux de pourvoi : {len(pourvus) / len(fait_rec) * 100:.1f} %')
    for c in ['delai_publication', 'delai_selection', 'delai_integration', 'delai_total']:
        print(f'  {c:20s} moyenne {fait_rec[c].mean():.0f} j (sur {fait_rec[c].notna().sum()} postes) '
              f'| médiane {fait_rec[c].median():.0f} j')
    print(f'  délai de publication sur les seuls postes pourvus : {pourvus["delai_publication"].mean():.1f} j')
    print('\nDélai total moyen par site :')
    print(fait_rec.groupby('site')['delai_total'].mean().round(0).to_string())


# ------------------------------------------------------------------- principal

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--source', required=True, type=Path, help='classeur Excel source')
    parser.add_argument('--sortie', required=True, type=Path, help='classeur Excel du modèle en étoile')
    parser.add_argument('--reperes', action='store_true', help='afficher les repères de contrôle')
    args = parser.parse_args()

    dim_sal = preparer_effectif(args.source)
    referentiel = set(dim_sal['matricule'])
    fait_paie = preparer_paie(args.source, referentiel)
    fait_abs = preparer_absences(args.source, referentiel)
    fait_form = preparer_formation(args.source, referentiel)
    fait_rec = preparer_recrutement(args.source)
    cal = construire_calendrier()

    tables = {'Dim_Salarie': dim_sal, 'Dim_Calendrier': cal, 'Fait_Paie': fait_paie,
              'Fait_Absences': fait_abs, 'Fait_Formation': fait_form, 'Fait_Recrutement': fait_rec}
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(args.sortie, engine='openpyxl') as w:
        for nom, table in tables.items():
            table.to_excel(w, sheet_name=nom, index=False)

    log('\n--- TABLES FINALES ---')
    for nom, table in tables.items():
        log(f'  {nom:18s} {table.shape[0]:>5} lignes x {table.shape[1]:>2} colonnes')

    if args.reperes:
        afficher_reperes(dim_sal, fait_paie, fait_abs, fait_form, fait_rec)

    rapport = args.sortie.with_name('rapport_preparation.txt')
    rapport.write_text('\n'.join(journal), encoding='utf-8')


if __name__ == '__main__':
    main()
