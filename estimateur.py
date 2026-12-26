"""Temps pour tout maxer à un niveau d'HDV (village principal), d'après l'export du jeu et les
fichiers officiels de la version installée (logic/*.csv sur le serveur d'assets de Supercell).

Ouvriers : chaque bâtiment, piège ou héros est une suite d'améliorations faites l'une après
l'autre. Un ouvrier libre prend d'abord ce qui débloque le reste (HDV, labo, salle des héros,
animalerie, forge), sinon la suite la plus longue qui peut commencer. Ce qui demande le nouvel
HDV attend la fin de l'HDV, une recherche attend le niveau de labo voulu. Labo et animalerie
font une recherche à la fois. Assistants : leur niveau en heures de travail en plus par jour.
Potions : le temps qu'elles font gagner est retiré à la fin."""
from __future__ import annotations

import csv
import heapq
import io
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import noms
from core import DATA_DIR, fmt_duree

CSV_DIR = DATA_DIR / "csv"
FICHIERS = ["logic/buildings.csv", "logic/traps.csv", "logic/characters.csv", "logic/spells.csv",
            "logic/heroes.csv", "logic/pets.csv", "logic/character_items.csv",
            "logic/townhall_levels.csv", "localization/fr.csv"]
CLASSES = {"buildings": 1, "traps": 12, "characters": 4, "spells": 26, "heroes": 28, "pets": 73,
           "character_items": 90}

HDV = 1000001
APPRENTI, ASSISTANT = 93000000, 93000001
POTION_OUVRIER = 9 * 3600       # tous les ouvriers ×10 pendant 1 h
POTION_RECHERCHE = 23 * 3600    # labo ×24 pendant 1 h
POTION_FAMILIER = 23 * 3600
SANS_OUVRIER = {"Wall", "Goblin Hut"}
LABO, ANIMALERIE, FORGE, SALLE = "Laboratory", "Pet House", "Blacksmith", "Hero Hall"
D_ABORD = ("Town Hall", LABO, SALLE, ANIMALERIE, FORGE)
MINERAIS = {"CommonOre": "brillant", "RareOre": "lumineux", "EpicOre": "étoilé"}


def empreinte(adb_base: list[str] | None = None) -> str | None:
    return (noms.empreinte_telephone(adb_base) if adb_base else None) or noms.empreinte_github()


def telecharger(fp: str) -> Path:
    """Les fichiers de cette version, gardés dans ~/.local/share/coc-alarmes/csv/<empreinte>/."""
    d = CSV_DIR / fp
    d.mkdir(parents=True, exist_ok=True)
    for f in FICHIERS:
        p = d / Path(f).name
        if not p.exists():
            p.write_text(noms._decompresser(noms._get(noms.ASSETS.format(fp=fp, f=f))))
    return d


def _ent(v) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


@dataclass
class Objet:
    gid: int
    nom: str
    tid: str
    lignes: list[dict]

    def ligne(self, k: int) -> dict:
        return self.lignes[k - 1] if 1 <= k <= len(self.lignes) else {}

    def premiere(self, col: str) -> str:
        return self.lignes[0].get(col, "") if self.lignes else ""


def lire_objets(texte: str, cls: int) -> dict[int, Objet]:
    lignes = list(csv.reader(io.StringIO(texte)))
    ix = {k: i for i, k in enumerate(lignes[0])}
    out, rang, cur = {}, 0, None
    for r in lignes[2:]:
        if not r or not any(c.strip() for c in r):
            continue
        if r[0].strip():
            g = ix.get("GlobalID")
            gid = int(r[g]) if g is not None and len(r) > g and r[g].strip() else cls * 1_000_000 + rang
            rang += 1
            t = ix.get("TID")
            cur = Objet(gid, r[0].strip(), r[t].strip() if t is not None and len(r) > t else "", [])
            out[gid] = cur
        if cur is not None:
            cur.lignes.append({k: r[i] for k, i in ix.items() if i < len(r)})
    return out


class Jeu:
    """Les fichiers officiels d'une version du jeu."""

    def __init__(self, dossier: Path):
        lire = lambda n: (dossier / n).read_text()
        self.fr = {r[0]: r[1] for r in csv.reader(io.StringIO(lire("fr.csv"))) if len(r) > 1}
        self.o = {nom: lire_objets(lire(f"{nom}.csv"), cls) for nom, cls in CLASSES.items()}
        self.par_nom = {nom: {o.nom: o for o in t.values()} for nom, t in self.o.items()}
        # une case vide = même nombre qu'à l'HDV d'avant
        self.hdv, avant = {}, {}
        lignes = list(csv.reader(io.StringIO(lire("townhall_levels.csv"))))
        for r in lignes[2:]:
            if r and r[0].strip().isdigit():
                for k, v in zip(lignes[0], r):
                    if v.strip():
                        avant[k] = _ent(v)
                self.hdv[int(r[0])] = dict(avant)
        # tour fusionnée -> [(bâtiment, niveau demandé)] ; l'HDV absorbe l'aigle à un de ses niveaux
        self.fusions, self.absorbe = {}, {}
        lire_fusion = lambda v: [(p.split(":")[0], _ent(p.split(":")[1])) for p in v.split(";") if p]
        for o in self.o["buildings"].values():
            if o.nom == "Town Hall":
                for k, l in enumerate(o.lignes, 1):
                    if l.get("MergeRequirement"):
                        self.absorbe[k] = lire_fusion(l["MergeRequirement"])
            elif o.premiere("MergeRequirement"):
                self.fusions[o.nom] = lire_fusion(o.premiere("MergeRequirement"))

    def nom(self, o: Objet) -> str:
        return self.fr.get(o.tid) or o.nom

    def nombre(self, nom: str, hdv: int) -> int:
        return self.hdv.get(hdv, {}).get(nom, 0)

    def max_batiment(self, o: Objet, hdv: int) -> int:
        return max((k for k in range(1, len(o.lignes) + 1) if _ent(o.ligne(k).get("TownHallLevel")) <= hdv), default=0)

    def niveau_batiment(self, nom: str, hdv: int) -> int:
        o = self.par_nom["buildings"].get(nom)
        return self.max_batiment(o, hdv) if o else 0


def duree_construction(ligne: dict) -> float:
    return (_ent(ligne.get("BuildTimeD")) * 86400 + _ent(ligne.get("BuildTimeH")) * 3600
            + _ent(ligne.get("BuildTimeM")) * 60 + _ent(ligne.get("BuildTimeS")))


def duree_recherche(ligne: dict) -> float:
    return _ent(ligne.get("UpgradeTimeH")) * 3600 + _ent(ligne.get("UpgradeTimeM")) * 60


@dataclass
class Etape:
    duree: float
    hdv: int = 0                                # niveau d'HDV qu'elle demande
    attend: tuple = ()                          # (bâtiment, niveau) qu'elle attend
    niveau: tuple[str, int] | None = None       # (bâtiment, niveau) atteint à la fin


@dataclass
class Suite:
    nom: str
    categorie: str
    de: int
    a: int
    etapes: list[Etape]
    en_cours: float = 0.0              # temps restant de l'amélioration commencée
    gobelin: bool = False
    batiment: str | None = None        # nom dans buildings.csv
    fin: float = 0.0

    @property
    def total(self) -> float:
        return self.en_cours + sum(e.duree for e in self.etapes)


@dataclass
class Resultat:
    hdv: int
    ouvriers: float
    labo: float
    animalerie: float
    suites: list[Suite]
    recherches: list[Suite]
    familiers: list[Suite]
    minerai: dict
    murs: tuple[int, int]
    notes: list[str]
    nb_ouvriers: int
    ordre: list = field(default_factory=list)   # (début, fin, ouvrier, nom, niveau atteint)

    @property
    def fin(self) -> float:
        return max(self.ouvriers, self.labo, self.animalerie)


def _etapes_batiment(o: Objet, de: int, a: int, nom: str | None = None) -> list[Etape]:
    return [Etape(duree_construction(o.ligne(k)), _ent(o.ligne(k).get("TownHallLevel")), (),
                  (nom or o.nom, k)) for k in range(de + 1, a + 1)]


def _suite_heros(jeu, o, de, a, timer=0.0):
    etapes = []
    for k in range(de + (1 if timer else 0), a):
        cible = o.ligne(k + 1)
        etapes.append(Etape(_ent(o.ligne(k).get("UpgradeTimeH")) * 3600, _ent(cible.get("RequiredTownHallLevel")),
                            ((SALLE, _ent(cible.get("RequiredHeroTavernLevel"))),)))
    return Suite(jeu.nom(o), "Héros", de, a, etapes, float(timer))


def _suite_recherche(jeu, o, de, a, batiment, cat, timer=0.0, col="LaboratoryLevel"):
    etapes = [Etape(duree_recherche(o.ligne(k)), 0, ((batiment, _ent(o.ligne(k + 1).get(col))),))
              for k in range(de + (1 if timer else 0), a)]
    return Suite(jeu.nom(o), cat, de, a, etapes, float(timer))


def _max_recherche(o, niveau_batiment, col="LaboratoryLevel"):
    return max((k for k in range(1, len(o.lignes) + 1) if _ent(o.ligne(k).get(col)) <= niveau_batiment), default=0)


class Calendrier:
    """Quand chaque bâtiment atteint chaque niveau (rempli par les ouvriers)."""

    def __init__(self, niveaux: dict[str, int]):
        self.niveaux = niveaux
        self.quand: dict[tuple[str, int], float] = {}

    def atteint(self, nom: str, niveau: int) -> float | None:
        if niveau <= self.niveaux.get(nom, 0):
            return 0.0
        return self.quand.get((nom, niveau))

    def tous(self, attend) -> float:
        """Quand tous ces (bâtiment, niveau) sont atteints ; infini si l'un n'est pas prévu."""
        t = 0.0
        for nom, niveau in attend:
            q = self.atteint(nom, niveau)
            if q is None:
                return float("inf")
            t = max(t, q)
        return t


def _ordonnancer_ouvriers(suites, nb, hdv_actuel, vitesse, cal: Calendrier, ordre: list):
    reste = {id(s): list(s.etapes) for s in suites}
    pret = {id(s): 0.0 for s in suites}
    niveau = {id(s): s.de + bool(s.en_cours) for s in suites}
    libres = []
    for s in suites:
        if s.en_cours:
            pret[id(s)] = s.fin = s.en_cours / vitesse
            if s.batiment:
                cal.quand[(s.batiment, s.de + 1)] = s.fin
            if not s.gobelin:
                libres.append(s.fin)
    libres = sorted(libres)[:nb] + [0.0] * max(0, nb - len(libres))
    libres = [(t, i) for i, t in enumerate(sorted(libres), 1)]
    heapq.heapify(libres)
    hdv_cible = max((s.a for s in suites if s.batiment == "Town Hall"), default=hdv_actuel)

    def debut(s):
        e = reste[id(s)][0]
        t = pret[id(s)]
        if e.hdv > hdv_actuel:
            q = cal.atteint("Town Hall", hdv_cible)
            t = max(t, q if q is not None else float("inf"))
        return max(t, cal.tous(e.attend))

    fin_tout = max((t for t, _ in libres), default=0.0)
    while any(reste.values()):
        t, ouvrier = heapq.heappop(libres)
        ouvertes = [s for s in suites if reste[id(s)]]
        candidats = [s for s in ouvertes if debut(s) <= t + 1e-6]
        if not candidats:
            t2 = min(debut(s) for s in ouvertes)
            if t2 == float("inf"):
                break
            heapq.heappush(libres, (t2, ouvrier))
            continue
        s = min(candidats, key=lambda s: (s.batiment not in D_ABORD, -sum(e.duree for e in reste[id(s)])))
        e = reste[id(s)].pop(0)
        fin = t + e.duree / vitesse
        if e.niveau:
            cal.quand[e.niveau] = fin
        niveau[id(s)] = e.niveau[1] if e.niveau else niveau[id(s)] + 1
        morceau = e.niveau and s.batiment and e.niveau[0] != s.batiment
        ordre.append((t, fin, ouvrier, s.nom + (" (morceau)" if morceau else ""), niveau[id(s)]))
        pret[id(s)] = s.fin = fin
        fin_tout = max(fin_tout, fin)
        heapq.heappush(libres, (fin, ouvrier))
    return fin_tout


def _ordonnancer_seul(suites, cal: Calendrier, vitesse):
    """Un seul bâtiment au travail (labo, animalerie) : étapes prises dans l'ordre où elles
    deviennent possibles."""
    t = 0.0
    for s in suites:
        if s.en_cours:
            t += s.en_cours / vitesse
            s.fin = t
    taches = []
    for s in suites:
        for i, e in enumerate(s.etapes):
            taches.append((cal.tous(e.attend), s.nom, i, e, s))
    taches.sort(key=lambda x: (x[0], x[1], x[2]))
    for pret, _, _, e, s in taches:
        if pret == float("inf"):
            continue
        t = max(t, pret) + e.duree / vitesse
        s.fin = t
    return t


def estimer(export: dict, jeu: Jeu, hdv_cible: int | None = None,
            potions_ouvrier=0, potions_recherche=0, potions_familier=0) -> Resultat:
    tables = {"buildings": jeu.o["buildings"], "traps": jeu.o["traps"]}
    hdv_actuel, timer_hdv = 0, 0
    for it in export.get("buildings", []):
        if it.get("data") == HDV:
            hdv_actuel, timer_hdv = int(it.get("lvl", 0)), int(it.get("timer", 0) or 0)
    if hdv_cible is None:
        hdv_cible = hdv_actuel + (1 if timer_hdv else 0)

    # chaque exemplaire : [objet, section, niveau, temps restant, gobelin]
    exemplaires: dict[str, list] = {}
    sans_niveau = set()             # établi de défenses : ses modules, pas de niveau
    murs = [0, 0]
    max_mur = jeu.niveau_batiment("Wall", hdv_cible)
    for section, table in tables.items():
        for it in export.get(section, []):
            o = table.get(it.get("data"))
            if o is not None and "lvl" not in it:
                sans_niveau.add(o.nom)
            if o is None or "lvl" not in it:
                continue
            n, lvl = int(it.get("cnt", 1) or 1), int(it["lvl"])
            if o.nom == "Wall":
                if lvl < max_mur:
                    murs[0] += n
                    murs[1] += n * sum(_ent(o.ligne(k).get("BuildCost")) for k in range(lvl + 1, max_mur + 1))
                continue
            for _ in range(n):
                exemplaires.setdefault(o.nom, []).append([o, section, lvl, int(it.get("timer", 0) or 0),
                                                          bool(it.get("extra"))])
    niveaux = {nom: max(e[2] for e in ex) for nom, ex in exemplaires.items()}
    cal = Calendrier(niveaux)

    # fusions : les tours qui manquent prennent leurs morceaux parmi ceux en trop
    def garder(nom):
        """Exemplaires qui restent seuls à cet HDV (le tableau compte aussi ceux des fusions)."""
        pris = sum(jeu.nombre(m, hdv_cible) * [x for x, _ in morceaux].count(nom)
                   for m, morceaux in jeu.fusions.items())
        pris += sum([x for x, _ in morceaux].count(nom) for k, morceaux in jeu.absorbe.items() if k <= hdv_cible)
        return max(jeu.nombre(nom, hdv_cible) - pris, 0)

    suites, reserves, a_poser = [], {}, []
    for nom, ex in exemplaires.items():
        if any(nom == x for morceaux in jeu.fusions.values() for x, _ in morceaux) and len(ex) > garder(nom):
            ex.sort(key=lambda e: -e[2])
            n = len(ex) - garder(nom)
            reserves[nom], ex[:] = ex[:n], ex[n:]
    for m, morceaux in jeu.fusions.items():
        om = jeu.par_nom["buildings"][m]
        manque = jeu.nombre(m, hdv_cible) - len(exemplaires.get(m, []))
        for _ in range(max(manque, 0)):
            etapes = []
            for nom, niveau in morceaux:
                if not reserves.get(nom):
                    break
                o, _, lvl, timer, _ = reserves[nom].pop(0)
                etapes += _etapes_batiment(o, lvl + (1 if timer else 0), niveau)
            else:
                etapes += _etapes_batiment(om, 0, jeu.max_batiment(om, hdv_cible))
                suites.append(Suite(jeu.nom(om), "Fusion", 0, jeu.max_batiment(om, hdv_cible), etapes,
                                    batiment=m))

    for nom, ex in exemplaires.items():
        if nom in SANS_OUVRIER or not ex:
            continue
        o = ex[0][0]
        a = jeu.max_batiment(o, hdv_cible)
        cat = "HDV" if nom == "Town Hall" else ("Pièges" if ex[0][1] == "traps" else "Bâtiments")
        for o, _, lvl, timer, gob in ex:
            if lvl >= a and not timer:
                continue
            suites.append(Suite(jeu.nom(o), cat, lvl, a, _etapes_batiment(o, lvl + (1 if timer else 0), a),
                                float(timer), gob, nom))
    for section, table in tables.items():
        for o in table.values():
            if (o.nom in SANS_OUVRIER or o.nom in jeu.fusions or o.nom in sans_niveau
                    or o.premiere("VillageType") not in ("", "0")):
                continue
            manque = garder(o.nom) - len(exemplaires.get(o.nom, []))
            a = jeu.max_batiment(o, hdv_cible)
            etapes = _etapes_batiment(o, 0, a)
            if manque > 0 and not sum(e.duree for e in etapes):
                a_poser.append(jeu.nom(o))
                continue
            for _ in range(max(manque, 0)):
                suites.append(Suite(jeu.nom(o), "À construire", 0, a, list(etapes), batiment=o.nom))

    salle_max = jeu.niveau_batiment(SALLE, hdv_cible)
    H = jeu.o["heroes"]
    for it in export.get("heroes", []):
        o = H.get(it.get("data"))
        if o is None:
            continue
        a = max((k for k in range(1, len(o.lignes) + 1)
                 if _ent(o.ligne(k).get("RequiredTownHallLevel")) <= hdv_cible
                 and _ent(o.ligne(k).get("RequiredHeroTavernLevel")) <= salle_max), default=0)
        if int(it["lvl"]) < a or it.get("timer"):
            suites.append(_suite_heros(jeu, o, int(it["lvl"]), a, it.get("timer", 0) or 0))

    helpers = {h.get("data"): int(h.get("lvl", 0)) for h in export.get("helpers", [])}
    nb = len(exemplaires.get("Builders Hut", [])) + len(exemplaires.get("BOBs Hut", []))
    vitesse_o = 1 + helpers.get(APPRENTI, 0) / (24 * max(nb, 1))
    ordre = []
    fin_o = _ordonnancer_ouvriers(suites, nb, hdv_actuel, vitesse_o, cal, ordre)
    fin_o = max(0.0, fin_o - potions_ouvrier * POTION_OUVRIER)

    labo_max = jeu.niveau_batiment(LABO, hdv_cible)
    recherches = []
    for section, table in (("units", jeu.o["characters"]), ("siege_machines", jeu.o["characters"]),
                           ("spells", jeu.o["spells"])):
        cat = {"units": "Troupes", "siege_machines": "Engins", "spells": "Sorts"}[section]
        for it in export.get(section, []):
            o = table.get(it.get("data"))
            if o is None or "lvl" not in it:
                continue
            a = _max_recherche(o, labo_max)
            if int(it["lvl"]) < a or it.get("timer"):
                recherches.append(_suite_recherche(jeu, o, int(it["lvl"]), a, LABO, cat, it.get("timer", 0) or 0))
    deja = {it.get("data") for sec in ("units", "siege_machines", "spells") for it in export.get(sec, [])}
    for table, col, cat in (("characters", "BarrackLevel", "Troupes"), ("spells", "SpellForgeLevel", "Sorts")):
        for o in jeu.o[table].values():
            l = o.lignes[0]
            if (o.gid in deja or o.premiere("VillageType") not in ("", "0") or not l.get("ProductionBuilding")
                    or any(l.get(c, "").upper() == "TRUE" for c in
                           ("Deprecated", "DisableProduction", "EnabledByCalendar", "EnabledBySuperLicence"))):
                continue
            pb, req = l["ProductionBuilding"], _ent(l.get(col))
            if not req or req > jeu.niveau_batiment(pb, hdv_cible):
                continue
            a = _max_recherche(o, labo_max)
            s = _suite_recherche(jeu, o, 1, a, LABO, cat)
            s.categorie = "À débloquer"
            if s.etapes:
                s.etapes[0].attend += ((pb, req),)
            else:
                s.etapes.append(Etape(0.0, 0, ((pb, req),)))
            recherches.append(s)
    fin_l = _ordonnancer_seul(recherches, cal, 1 + helpers.get(ASSISTANT, 0) / 24)
    fin_l = max(0.0, fin_l - potions_recherche * POTION_RECHERCHE)

    animalerie_max = jeu.niveau_batiment(ANIMALERIE, hdv_cible)
    familiers = []
    for it in export.get("pets", []):
        o = jeu.o["pets"].get(it.get("data"))
        if o is None:
            continue
        a = _max_recherche(o, animalerie_max)
        if int(it["lvl"]) < a or it.get("timer"):
            familiers.append(_suite_recherche(jeu, o, int(it["lvl"]), a, ANIMALERIE, "Familiers",
                                              it.get("timer", 0) or 0))
    fin_a = _ordonnancer_seul(familiers, cal, 1.0)
    fin_a = max(0.0, fin_a - potions_familier * POTION_FAMILIER)

    forge_max = jeu.niveau_batiment(FORGE, hdv_cible)
    minerai = {}
    for it in export.get("equipment", []):
        o = jeu.o["character_items"].get(it.get("data"))
        if o is None or "lvl" not in it:
            continue
        for k in range(int(it["lvl"]), _max_recherche(o, forge_max, "RequiredBlacksmithLevel")):
            l = o.ligne(k)
            for r, c in zip(l.get("UpgradeResources", "").split(";"), l.get("UpgradeCosts", "").split(";")):
                if r.strip() and _ent(c):
                    minerai[r.strip()] = minerai.get(r.strip(), 0) + _ent(c)

    notes = []
    if a_poser:
        notes.append("à poser (sans délai) : " + ", ".join(sorted(set(a_poser))))
    if export.get("guardians"):
        notes.append("gardiens pas comptés : le jeu ne donne pas leurs temps d'amélioration")
    if any("types" in it for it in export.get("buildings", [])):
        notes.append("défenses de l'atelier pas comptées : elles repartent à zéro chaque saison")
    notes.append("supercharges pas comptées")
    return Resultat(hdv_cible, fin_o, fin_l, fin_a, suites, recherches, familiers, minerai,
                    (murs[0], murs[1]), notes, nb, ordre)


def _jours(s: float) -> str:
    return fmt_duree(s) if s < 86400 else f"{s / 86400:.0f} j"


def _attente(s: float) -> str:
    """39 h, puis 6 j : au-delà de deux jours, l'heure ne sert plus."""
    if s < 3600:
        return f"{max(1, round(s / 60))} min"
    return f"{s / 3600:.0f} h" if s < 48 * 3600 else f"{s / 86400:.0f} j"


def main():
    import argparse
    import time
    p = argparse.ArgumentParser(description="Temps pour tout maxer à un niveau d'HDV.")
    p.add_argument("export", help="fichier de l'export du jeu (JSON)")
    p.add_argument("--hdv", type=int, help="HDV visé (défaut : le prochain si l'HDV monte, sinon l'actuel)")
    p.add_argument("--empreinte", help="version des fichiers du jeu (défaut : celle de GitHub)")
    p.add_argument("--potions", type=int, nargs=3, default=(0, 0, 0), metavar=("OUVRIER", "RECHERCHE", "FAMILIER"))
    p.add_argument("--ordre", type=int, nargs="?", const=12, default=0, metavar="N",
                   help="les N prochaines améliorations à lancer, ouvrier par ouvrier")
    a = p.parse_args()
    export = json.loads(Path(a.export).read_text())
    jeu = Jeu(telecharger(a.empreinte or empreinte()))
    r = estimer(export, jeu, a.hdv, *a.potions)
    t0 = int(export["timestamp"])
    date = lambda s: time.strftime("%d/%m/%Y", time.localtime(t0 + s))
    print(f"HDV {r.hdv} au max le {date(r.fin)} (dans {_jours(r.fin)}), {r.nb_ouvriers} ouvriers")
    print(f"  ouvriers : {date(r.ouvriers)}   labo : {date(r.labo)}   animalerie : {date(r.animalerie)}")
    if a.ordre:
        print("\nÀ lancer, dans l'ordre :")
        for debut, fin, ouvrier, nom, niveau in r.ordre[:a.ordre]:
            print(f"  {date(debut)}  ouvrier {ouvrier}  {nom} → {niveau}  ({_jours(fin - debut)})")
        return
    for titre, liste in (("Ouvriers", r.suites), ("Labo", r.recherches), ("Animalerie", r.familiers)):
        print(f"\n{titre} ({len(liste)}) :")
        for s in sorted(liste, key=lambda s: -s.total):
            print(f"  {s.nom:<28} {s.categorie:<12} {s.de:>3} → {s.a:<3} {_jours(s.total):>8}  fini le {date(s.fin)}")
    if r.minerai:
        print("\nÉquipement : " + ", ".join(f"{v} {MINERAIS.get(k, k)}" for k, v in r.minerai.items()))
    if r.murs[0]:
        print(f"Murs : {r.murs[0]} à monter ({r.murs[1]:,} or ou élixir)".replace(",", " "))
    for n in r.notes:
        print("Note : " + n)


if __name__ == "__main__":
    sys.exit(main())
