import numpy as np
import pandas as pd
from .config import KEY,KEY_BUREAU, RETARD, ACTIF, TERMINE, SEUIL, MAUVAISE_DETTE, APPROUVE, REFUSE


def _agg_bureau_balance(bb):
    """bureau_balance -> une ligne par SK_ID_BUREAU, préfixe BB_."""
    bb = bb.copy()
    # Indicateurs métier
    bb["RETARD"] = bb['STATUS'].isin(RETARD).astype(int)
    
    # Aggegation
    return bb.groupby(KEY_BUREAU).agg(
        BB_nb_mois=("MONTHS_BALANCE", "size"),
        BB_nb_retards=("RETARD", "sum"),
        BB_part_retards=("RETARD", "mean"),
        BB_mois_plus_ancien=("MONTHS_BALANCE", "min"),
    ).reset_index()


def agg_bureau(bureau, bureau_balance):
    """bureau + bureau_balance -> une ligne par SK_ID_CURR, préfixe BUREAU_."""
    # Pré-jointure bureau_balance > bureau
    bb_agg = _agg_bureau_balance(bureau_balance)
    bureau = bureau.merge(bb_agg, on=KEY_BUREAU, how="left", validate="one_to_one")

    # Indicateurs métier
    bureau["ACTIF"] = (bureau["CREDIT_ACTIVE"].isin(ACTIF)).astype(int)
    bureau["MAUVAISE_DETTE"] = (bureau["CREDIT_ACTIVE"].isin(MAUVAISE_DETTE)).astype(int)

    # Agrégation
    return bureau.groupby(KEY).agg(
        BUREAU_nb_credits=("SK_ID_BUREAU", "size"),
        BUREAU_nb_actifs=("ACTIF", "sum"),
        BUREAU_dernier_credit=("DAYS_CREDIT", "max"),
        BUREAU_montant_emprunt=("AMT_CREDIT_SUM", "sum"),
        BUREAU_emprunt_restant=("AMT_CREDIT_SUM_DEBT", "sum"),
        BUREAU_retard_max=("CREDIT_DAY_OVERDUE", "max"),
        BUREAU_nb_mauvaises_dettes=("MAUVAISE_DETTE", "sum"),
        BUREAU_pourcentage_retards=("BB_part_retards", "mean"),
    ).reset_index()


def agg_previous(prev):
    prev = prev.copy()

    # Indicateurs métier
    prev["STATUTS_APPROUVE"] = (prev["NAME_CONTRACT_STATUS"].isin(APPROUVE)).astype(int)
    prev["STATUTS_REFUSE"] = (prev["NAME_CONTRACT_STATUS"].isin(REFUSE)).astype(int)

    # Aggregation
    return prev.groupby(KEY).agg(
        PREV_nb_demandes = ("SK_ID_PREV", "size"),
        PREV_nb_approuves = ("APPROUVE", "sum"),
        PREV_nb_refus = ("REFUSE", "sum"),
        PREV_part_refus = ("REFUSE", "mean"),
        PREV_derniere_demande = ("DAYS_DECISION", "max"),
        PREV_montant_demande = ("AMT_APPLICATION", "sum"),
        PREV_montant_accorde = ("AMT_CREDIT", "sum")
    ).reset_index()


def agg_pos(pos):
    """POS_CASH_balance -> préfixe POS_."""
    pos = pos.copy()

    # Indicateurs métier
    pos["TERMINE"] = pos['NAME_CONTRACT_STATUS'].isin(TERMINE).astype(int)
    pos["RETARD"] = (pos["SK_DPD"] > SEUIL).astype(int)
    pos["RETARD_DEF"] = (pos["SK_DPD_DEF"] > SEUIL).astype(int)

    # Aggregation
    return pos.groupby(KEY).agg(
        POS_nb_prets = ("SK_ID_PREV", "nunique"),
        POS_nb_mois = ("SK_ID_PREV", "size"),
        POS_part_retards = ("RETARD", "mean"),
        POS_part_retards_importants = ("RETARD_DEF", "mean"),
        POS_retard_max = ("SK_DPD", "max"),
        POS_a_termine = ("TERMINE", "max"),
        POS_mois_plus_recent = ("MONTHS_BALANCE", "max")
    ).reset_index()
        
    


def agg_ccb(ccb):
    """credit_card_balance -> préfixe CCB_ (inclure CCB_taux_utilisation ici)."""
    ccb = ccb.copy()

    # Indicateurs metiers
    ccb["TERMINE"] = ccb['NAME_CONTRACT_STATUS'].isin(TERMINE).astype(int)
    ccb["RETARD"] = (ccb["SK_DPD"] > SEUIL).astype(int)
    ccb["RETARD_DEF"] = (ccb["SK_DPD_DEF"] > SEUIL).astype(int)

    # Aggregation
    ccb_agg = ccb.groupby(KEY).agg(
        CCB_nb_cartes = ("SK_ID_PREV", "nunique"),
        CCB_nb_mois = ("SK_ID_PREV", "size"),
        CCB_part_retards = ("RETARD", "mean"),
        CCB_part_retards_importants = ("RETARD_DEF", "mean"),
        CCB_retard_max = ("SK_DPD", "max"),
        CCB_a_termine = ("TERMINE", "max"),
        CCB_solde_total = ("AMT_BALANCE", "sum"),
        CCB_plafond_total = ("AMT_CREDIT_LIMIT_ACTUAL", "sum"),
        CCB_mois_plus_recent = ("MONTHS_BALANCE", "max")
    ).reset_index()

    # ajout d'un autre indicateur métier
    ccb_agg['CCB_taux_utilisation'] = (
                    ccb_agg['CCB_solde_total']
                    /ccb_agg['CCB_plafond_total'].replace(0, np.nan)
)
    return ccb_agg



def agg_inst(inst):
    """installments_payments -> préfixe INST_."""
    inst = inst.copy()

    # Indicateurs métiers
    inst['JOURS_RETARD'] = (
                    inst['DAYS_ENTRY_PAYMENT']
                    -inst['DAYS_INSTALMENT'])

    inst['MONTANT_MANQUANT'] = (
                        inst['AMT_INSTALMENT']
                        -inst['AMT_PAYMENT'])

    # EN_RETARD : récupere les informations de la variable JOURS_RETARD avec un seuil défini et indique si (1 est en retard O n'est pas en retard)
    inst["EN_RETARD"] = (inst["JOURS_RETARD"] > SEUIL).astype(int)

    # INCOMPLET : récupere les informations de la variable MONTANT_MANQUANT avec un seuil défini et indique si (1 n'a pas payé tout son echéancier  O est a jour dans son echéancier)
    inst["INCOMPLET"] = (inst["MONTANT_MANQUANT"] > SEUIL).astype(int)

    # Aggegation
    return inst.groupby(KEY).agg(
    INST_nb_prets = ("SK_ID_PREV", "nunique"),
    INST_nb_echeances = ("SK_ID_PREV", "size"),
    INST_part_retards = ("EN_RETARD", "mean"),
    INST_retard_max = ("JOURS_RETARD", "max"),
    INST_part_incomplets = ("INCOMPLET", "mean"),
    INST_manquant_max = ("MONTANT_MANQUANT", "max"),
    INST_dernier_paiement = ("DAYS_INSTALMENT", "max")
).reset_index()
    


# --- Assemblage ---

def build_annex_aggregates(tables):
    """Calcule tous les agrégats annexes. Indépendant de application_* (cachable)."""
    return [
        agg_bureau(tables["bureau"], tables["bureau_balance"]),
        agg_previous(tables["previous_application"]),
        agg_pos(tables["POS_CASH_balance"]),
        agg_ccb(tables["credit_card_balance"]),
        agg_inst(tables["installments_payments"]),
    ]



def build_features(app, annex_aggs):
    """Left join des agrégats sur app (train ou test). N'utilise jamais TARGET."""
    out = app.copy()
    for agg in annex_aggs:
        out = out.merge(agg, on=KEY, how="left", validate="one_to_one")
    return out