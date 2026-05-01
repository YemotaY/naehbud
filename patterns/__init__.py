"""Registry aller Schnittmuster.

Jedes Garment hat:
  spec  : dict[name -> (min, max, default, unit)]
  build : function(params) -> Pattern

Die meisten Garments sind dünne Wrapper um eine Familie:
  - top_pieces        (alle Oberteile, Kleider)
  - bottom_pieces     (alle Hosen)
  - skirt_pieces      (alle Röcke)
  - briefs_pieces     (Unterwäsche)
  - bra_pieces        (BH/Bustier)
  - tights/socks      (Strumpfwaren)
  - accessories       (Mütze/Hut/Schal/Handschuhe/Gürtel)
"""
from __future__ import annotations

from typing import Callable

from .base import Pattern
from . import _bodice, _bottom, _skirt, _underwear, _bra, _legwear, _accessories
from . import socks


# ============================================================
#  Parameter-Sets (geteilt zwischen verwandten Schnitten)
# ============================================================

_TOP = {
    "Brustumfang":    (70, 160, 96, "cm"),
    "Hüftumfang":     (70, 160, 100, "cm"),
    "Rückenlänge":    (50, 90, 66, "cm"),
    "Schulterbreite": (35, 60, 44, "cm"),
    "Armlänge":       (10, 75, 22, "cm"),
    "Halsumfang":     (30, 55, 38, "cm"),
    "Lockerheit":     (0, 30, 8, "cm"),
}
_TOP_LONG = {**_TOP, "Armlänge": (40, 75, 62, "cm")}

_TOP_SHIRT = {**_TOP_LONG, "Taillenumfang": (60, 150, 88, "cm")}

_BOTTOM = {
    "Taillenumfang":   (50, 150, 80, "cm"),
    "Hüftumfang":      (60, 160, 96, "cm"),
    "Schrittlänge":    (50, 100, 78, "cm"),
    "Außennaht":       (70, 130, 102, "cm"),
    "Beinweite_unten": (15, 50, 22, "cm"),
    "Lockerheit":      (-4, 20, 6, "cm"),
}
_SHORT = {**_BOTTOM, "Außennaht": (20, 70, 38, "cm"),
          "Schrittlänge": (5, 40, 18, "cm")}
_SKIRT = {
    "Taillenumfang":  (50, 150, 76, "cm"),
    "Hüftumfang":     (60, 160, 96, "cm"),
    "Länge":          (25, 130, 60, "cm"),
    "Saumweite_extra":(0, 80, 20, "cm"),
}
_BRIEFS = {
    "Taillenumfang":   (50, 150, 76, "cm"),
    "Hüftumfang":      (60, 160, 96, "cm"),
    "Schrittlänge_kurz":(15, 35, 22, "cm"),
    "Stretch":         (10, 80, 40, "%"),
}
_BOXER = {**_BRIEFS, "Beinlänge": (3, 25, 10, "cm")}
_BRA = {
    "Unterbrustumfang":(60, 130, 78, "cm"),
    "Brustumfang":     (70, 150, 92, "cm"),
    "Bandhöhe":        (3, 8, 4, "cm"),
}
_BUSTIER = {**_BRA, "Länge": (15, 45, 25, "cm")}
_SOCKS = {
    "Fußlänge":     (18, 32, 26, "cm"),
    "Fußumfang":    (18, 32, 24, "cm"),
    "Wadenumfang":  (20, 50, 32, "cm"),
    "Schafthöhe":   (5, 60, 18, "cm"),
    "Stretch":      (10, 80, 40, "%"),
}
_TIGHTS = {**_BOTTOM, "Lockerheit": (-6, 0, -3, "cm")}
_HAT = {
    "Kopfumfang":    (50, 65, 56, "cm"),
    "Höhe":          (15, 30, 22, "cm"),
    "Stretch":       (10, 80, 30, "%"),
}
_HUT = {
    "Kopfumfang":    (50, 65, 57, "cm"),
    "Kronenhöhe":    (8, 18, 12, "cm"),
    "Krempenbreite": (3, 12, 7, "cm"),
}
_SCARF = {"Länge": (100, 250, 180, "cm"), "Breite": (15, 60, 30, "cm")}
_GLOVES = {"Handumfang": (15, 28, 21, "cm"),
           "Handlänge":  (15, 25, 19, "cm"),
           "Bündchen":   (3, 12, 6, "cm")}
_BELT = {"Taillenumfang": (50, 140, 82, "cm"),
         "Breite":        (2, 8, 4, "cm")}


# ============================================================
#  Build-Funktionen
# ============================================================

def _top(label, **opts):
    def fn(p):
        pieces = _bodice.top_pieces(
            p, garment_label=label, **opts)
        return Pattern(name=f"{label}", pieces=pieces, measurements=p,
                       description=f"{label} - parametrisch generiert.")
    return fn


def _bottom_make(label, **opts):
    def fn(p):
        pieces = _bottom.bottom_pieces(
            p, garment_label=label, **opts)
        return Pattern(name=f"{label}", pieces=pieces, measurements=p,
                       description=f"{label} - parametrisch generiert.")
    return fn


def _skirt_make(label, length_default_cm: float):
    def fn(p):
        pp = dict(p)
        pp.setdefault("Länge", length_default_cm)
        pieces = _skirt.skirt_pieces(pp, garment_label=label)
        return Pattern(name=label, pieces=pieces, measurements=p,
                       description=f"{label} (A-Linie).")
    return fn


def _briefs_make(label, **opts):
    def fn(p):
        pieces = _underwear.briefs_pieces(p, garment_label=label, **opts)
        return Pattern(name=label, pieces=pieces, measurements=p,
                       description=label)
    return fn


def _bra_make(label, **opts):
    def fn(p):
        pieces = _bra.bra_pieces(p, garment_label=label, **opts)
        return Pattern(name=label, pieces=pieces, measurements=p,
                       description=label)
    return fn


def _socks_make():
    def fn(p):
        return socks.draft(p)
    return fn


def _knee_socks(label):
    def fn(p):
        pp = dict(p)
        pp["Schafthöhe"] = max(pp.get("Schafthöhe", 18), 35)
        pat = socks.draft(pp)
        pat.name = label
        return pat
    return fn


def _tights_make(label, **opts):
    def fn(p):
        pp = dict(p)
        pp.setdefault("Schrittlänge", 78)
        pp.setdefault("Außennaht", 102)
        pp.setdefault("Beinweite_unten", 14)
        pieces = _legwear.tights_pieces(pp, garment_label=label, **opts)
        return Pattern(name=label, pieces=pieces, measurements=p,
                       description=label)
    return fn


def _accessory(label, fn_pieces):
    def fn(p):
        return Pattern(name=label, pieces=fn_pieces(p),
                       measurements=p, description=label)
    return fn


def _dress(label, length_factor, neckline="round", sleeve_factor=0.5,
           sleeveless=False, fit_extra=2):
    def fn(p):
        pieces = _bodice.top_pieces(
            p, garment_label=label,
            body_length_factor=length_factor,
            sleeve_length_factor=sleeve_factor,
            neckline=neckline,
            sleeveless=sleeveless,
            fit_ease_extra_cm=fit_extra)
        return Pattern(name=label, pieces=pieces, measurements=p,
                       description=label)
    return fn


def _jumpsuit(label, **bottom_opts):
    """Top + Bottom als kombiniertes Schnittmuster."""
    def fn(p):
        top = _bodice.top_pieces(
            p, garment_label=f"{label} OBEN", neckline="round",
            sleeve_length_factor=0.4, body_length_factor=0.85,
            fit_ease_extra_cm=2)
        bot = _bottom.bottom_pieces(
            p, garment_label=f"{label} UNTEN", waistband_cm=0,
            **bottom_opts)
        return Pattern(name=label, pieces=top + bot, measurements=p,
                       description=f"{label} (Oberteil + Hose, "
                                   "an der Taille verbinden).")
    return fn


def _bib_overall():
    def fn(p):
        pieces = _bottom.bottom_pieces(
            p, garment_label="LATZHOSE", bib=True, side_pocket=True,
            back_pocket=True)
        return Pattern(name="Latzhose", pieces=pieces, measurements=p,
                       description="Latzhose mit Träger und Latz.")
    return fn


# ============================================================
#  REGISTRY
# ============================================================

CATEGORIES: dict[str, list[str]] = {
    "Oberteile": ["T-Shirt", "Langarmshirt", "Hemd", "Bluse", "Top",
                  "Polo-Shirt", "Pullover", "Hoodie", "Sweatshirt",
                  "Cardigan", "Tunika", "Crop Top", "Rollkragenpullover"],
    "Unterteile": ["Hose", "Jeans", "Stoffhose", "Chino", "Leggings",
                   "Jogginghose", "Shorts"],
    "Röcke": ["Rock", "Minirock", "Midirock", "Maxirock"],
    "Einteiler": ["Kleid", "Sommerkleid", "Abendkleid", "Cocktailkleid",
                  "Jumpsuit", "Latzhose"],
    "Oberbekleidung": ["Jacke", "Mantel", "Winterjacke", "Regenjacke",
                       "Parka", "Blazer", "Weste", "Trenchcoat",
                       "Lederjacke"],
    "Unterwäsche & Nachtwäsche": ["Slip", "Boxershorts", "BH", "Bustier",
                                  "Unterhemd", "Pyjama-Oberteil",
                                  "Pyjama-Hose", "Nachthemd", "Bademantel"],
    "Strümpfe": ["Socken", "Kniestrümpfe", "Strumpfhose",
                 "Feinstrumpfhose"],
    "Sport & Spezial": ["Sportshirt", "Sporthose", "Trainingsjacke",
                        "Trainingshose", "Badeanzug", "Bikini-Top",
                        "Bikini-Slip", "Badehose", "Skijacke",
                        "Skihose", "Radtrikot"],
    "Accessoires": ["Mütze", "Hut", "Schal", "Handschuhe", "Gürtel"],
}


_GENS: dict[str, tuple[Callable[[dict], Pattern], dict]] = {
    # ---- Oberteile ----
    "T-Shirt":           (_top("T-Shirt", sleeve_length_factor=0.4,
                                neckline="round"), _TOP),
    "Langarmshirt":      (_top("Langarm", sleeve_length_factor=1.0,
                                neckline="round"), _TOP_LONG),
    "Hemd":              (_top("Hemd", neckline="collar", front_open=True),
                          _TOP_SHIRT),
    "Bluse":             (_top("Bluse", neckline="collar", front_open=True,
                                fit_ease_extra_cm=2), _TOP_SHIRT),
    "Top":               (_top("Top", sleeveless=True, neckline="scoop"),
                          _TOP),
    "Polo-Shirt":        (_top("Polo", sleeve_length_factor=0.4,
                                neckline="polo"), _TOP),
    "Pullover":          (_top("Pulli", neckline="round",
                                waist_rib=6, cuff_rib=6,
                                fit_ease_extra_cm=4), _TOP_LONG),
    "Hoodie":            (_top("Hoodie", neckline="hood",
                                waist_rib=6, cuff_rib=6,
                                pocket="kangaroo",
                                fit_ease_extra_cm=6), _TOP_LONG),
    "Sweatshirt":        (_top("Sweat", neckline="round",
                                waist_rib=5, cuff_rib=5,
                                fit_ease_extra_cm=4), _TOP_LONG),
    "Cardigan":          (_top("Cardigan", neckline="round",
                                front_open=True,
                                fit_ease_extra_cm=4), _TOP_LONG),
    "Tunika":            (_top("Tunika", neckline="v",
                                body_length_factor=1.2,
                                sleeve_length_factor=0.7), _TOP_LONG),
    "Crop Top":          (_top("Crop", body_length_factor=0.65,
                                sleeve_length_factor=0.4,
                                neckline="scoop"), _TOP),
    "Rollkragenpullover":(_top("Rolli", neckline="turtle",
                                waist_rib=6, cuff_rib=6,
                                fit_ease_extra_cm=4), _TOP_LONG),

    # ---- Unterteile ----
    "Hose":         (_bottom_make("Hose", side_pocket=True), _BOTTOM),
    "Jeans":        (_bottom_make("Jeans", fly=True, back_pocket=True,
                                  side_pocket=True, hem_factor=0.85),
                     _BOTTOM),
    "Stoffhose":    (_bottom_make("Stoffhose", side_pocket=True), _BOTTOM),
    "Chino":        (_bottom_make("Chino", fly=True, side_pocket=True,
                                  hem_factor=0.95), _BOTTOM),
    "Leggings":     (_bottom_make("Leggings", waistband_cm=3,
                                  hem_factor=0.55), _TIGHTS),
    "Jogginghose":  (_bottom_make("Jogger", waistband_cm=3,
                                  cuff_rib_cm=5, hem_factor=0.7), _BOTTOM),
    "Shorts":       (_bottom_make("Shorts", side_pocket=True,
                                  hem_factor=1.1), _SHORT),

    # ---- Röcke ----
    "Rock":     (_skirt_make("Rock", 60), _SKIRT),
    "Minirock": (_skirt_make("Minirock", 38),
                 {**_SKIRT, "Länge": (25, 50, 38, "cm")}),
    "Midirock": (_skirt_make("Midirock", 70),
                 {**_SKIRT, "Länge": (55, 90, 70, "cm")}),
    "Maxirock": (_skirt_make("Maxirock", 105),
                 {**_SKIRT, "Länge": (90, 130, 105, "cm")}),

    # ---- Einteiler ----
    "Kleid":         (_dress("Kleid", 1.4, "round", 0.5), _TOP_SHIRT),
    "Sommerkleid":   (_dress("Sommerkleid", 1.4, "scoop",
                              sleeveless=True), _TOP_SHIRT),
    "Abendkleid":    (_dress("Abendkleid", 1.7, "v", 0.0,
                              sleeveless=True, fit_extra=0), _TOP_SHIRT),
    "Cocktailkleid": (_dress("Cocktailkleid", 1.3, "scoop", 0.0,
                              sleeveless=True, fit_extra=0), _TOP_SHIRT),
    "Jumpsuit":      (_jumpsuit("Jumpsuit", side_pocket=True), {**_TOP_SHIRT,
                                                                **_BOTTOM}),
    "Latzhose":      (_bib_overall(), _BOTTOM),

    # ---- Oberbekleidung ----
    "Jacke":       (_top("Jacke", neckline="collar", front_open=True,
                          fit_ease_extra_cm=10, body_length_factor=1.05),
                    _TOP_LONG),
    "Mantel":      (_top("Mantel", neckline="collar", front_open=True,
                          fit_ease_extra_cm=14, body_length_factor=1.6),
                    _TOP_LONG),
    "Winterjacke": (_top("Winterjacke", neckline="hood", front_open=True,
                          fit_ease_extra_cm=16, body_length_factor=1.1,
                          pocket="patch"), _TOP_LONG),
    "Regenjacke":  (_top("Regenjacke", neckline="hood", front_open=True,
                          fit_ease_extra_cm=12, body_length_factor=1.1,
                          pocket="patch"), _TOP_LONG),
    "Parka":       (_top("Parka", neckline="hood", front_open=True,
                          fit_ease_extra_cm=18, body_length_factor=1.3,
                          pocket="patch"), _TOP_LONG),
    "Blazer":      (_top("Blazer", neckline="collar", front_open=True,
                          fit_ease_extra_cm=8, body_length_factor=1.05),
                    _TOP_LONG),
    "Weste":       (_top("Weste", front_open=True, sleeveless=True,
                          fit_ease_extra_cm=6,
                          body_length_factor=1.0), _TOP),
    "Trenchcoat":  (_top("Trench", neckline="collar", front_open=True,
                          fit_ease_extra_cm=14, body_length_factor=1.7,
                          pocket="patch"), _TOP_LONG),
    "Lederjacke":  (_top("Lederjacke", neckline="collar", front_open=True,
                          fit_ease_extra_cm=8, body_length_factor=1.0,
                          pocket="patch"), _TOP_LONG),

    # ---- Unterwäsche & Nachtwäsche ----
    "Slip":             (_briefs_make("Slip"), _BRIEFS),
    "Boxershorts":      (_briefs_make("Boxer", boxer=True), _BOXER),
    "BH":               (_bra_make("BH"), _BRA),
    "Bustier":          (_bra_make("Bustier", bustier=True), _BUSTIER),
    "Unterhemd":        (_top("Unterhemd", sleeveless=True,
                                neckline="scoop",
                                fit_ease_extra_cm=0,
                                body_length_factor=1.05), _TOP),
    "Pyjama-Oberteil":  (_top("Pyjama", neckline="round",
                                sleeve_length_factor=0.6,
                                fit_ease_extra_cm=8,
                                body_length_factor=1.05), _TOP_LONG),
    "Pyjama-Hose":      (_bottom_make("Pyjama-Hose", waistband_cm=3,
                                       cuff_rib_cm=0,
                                       hem_factor=1.0), _BOTTOM),
    "Nachthemd":        (_dress("Nachthemd", 1.5, "scoop", 0.5,
                                  fit_extra=10), _TOP_SHIRT),
    "Bademantel":       (_top("Bademantel", neckline="collar",
                                front_open=True,
                                fit_ease_extra_cm=20,
                                body_length_factor=1.6, cuff_rib=0),
                          _TOP_LONG),

    # ---- Strümpfe ----
    "Socken":          (_socks_make(), _SOCKS),
    "Kniestrümpfe":    (_knee_socks("Kniestrümpfe"),
                         {**_SOCKS, "Schafthöhe": (30, 60, 38, "cm")}),
    "Strumpfhose":     (_tights_make("Strumpfhose"), _TIGHTS),
    "Feinstrumpfhose": (_tights_make("Feinstrumpfhose", sheer=True),
                         _TIGHTS),

    # ---- Sport & Spezial ----
    "Sportshirt":     (_top("Sportshirt", sleeve_length_factor=0.4,
                              neckline="round",
                              fit_ease_extra_cm=2), _TOP),
    "Sporthose":      (_bottom_make("Sporthose", waistband_cm=3,
                                     hem_factor=0.7), _BOTTOM),
    "Trainingsjacke": (_top("Trainingsjacke", front_open=True,
                              neckline="round", waist_rib=4, cuff_rib=4,
                              fit_ease_extra_cm=8), _TOP_LONG),
    "Trainingshose":  (_bottom_make("Trainingshose", waistband_cm=3,
                                     cuff_rib_cm=4, hem_factor=0.7),
                        _BOTTOM),
    "Badeanzug":      (_dress("Badeanzug", 0.9, "scoop", 0.0,
                                sleeveless=True, fit_extra=-4),
                        {**_TOP, "Lockerheit": (-6, 0, -3, "cm")}),
    "Bikini-Top":     (_bra_make("Bikini-Top"), _BRA),
    "Bikini-Slip":    (_briefs_make("Bikini-Slip"), _BRIEFS),
    "Badehose":       (_bottom_make("Badehose", waistband_cm=3,
                                     hem_factor=1.1), _SHORT),
    "Skijacke":       (_top("Skijacke", neckline="hood", front_open=True,
                              fit_ease_extra_cm=18, body_length_factor=1.05,
                              pocket="patch"), _TOP_LONG),
    "Skihose":        (_bottom_make("Skihose", waistband_cm=4,
                                     fit=None,
                                     side_pocket=True, hem_factor=1.0),
                        _BOTTOM),
    "Radtrikot":      (_top("Radtrikot", front_open=True,
                              sleeve_length_factor=0.4, neckline="round",
                              fit_ease_extra_cm=-2,
                              body_length_factor=1.0,
                              pocket="patch"), _TOP),

    # ---- Accessoires ----
    "Mütze":      (_accessory("Mütze", _accessories.beanie), _HAT),
    "Hut":        (_accessory("Hut", _accessories.hat), _HUT),
    "Schal":      (_accessory("Schal", _accessories.scarf), _SCARF),
    "Handschuhe": (_accessory("Handschuhe", _accessories.gloves), _GLOVES),
    "Gürtel":     (_accessory("Gürtel", _accessories.belt), _BELT),
}


# ============================================================
#  Public API
# ============================================================

def list_garments() -> list[str]:
    return list(_GENS.keys())


def categories() -> dict[str, list[str]]:
    return CATEGORIES


def parameter_spec(garment: str) -> dict[str, tuple[float, float, float, str]]:
    return dict(_GENS[garment][1])


def build(garment: str, params: dict[str, float]) -> Pattern:
    fn, _spec = _GENS[garment]
    return fn(params)


__all__ = ["Pattern", "list_garments", "categories", "parameter_spec",
           "build"]
