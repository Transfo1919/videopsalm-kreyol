"""Passe un texte créole haïtien de l'ancienne orthographe (ou d'une écriture approximative)
à l'orthographe moderne (IPN, 1979).

Règle d'or : on ne change ni les mots, ni le sens, ni le nombre de syllabes.
Seule l'écriture change, pour que le chant tombe toujours juste sur la musique.

    >>> convert_line("Jézu té fèt nan gnou krèch mizérab;")
    'Jezi te fèt nan yon krèch mizerab;'

Le dictionnaire (dictionnaire.json) passe en premier ; les règles ne s'appliquent qu'aux
mots qu'il ne connaît pas. Les lignes en français sont laissées telles quelles.
"""
import json
import re
from pathlib import Path

_DATA = json.loads((Path(__file__).with_name("dictionnaire.json")).read_text(encoding="utf-8"))

#: forme ancienne (minuscules) -> forme moderne
D = {old: new for new, olds in _DATA["mots"].items() for old in olds}
D.update({w: w for w in _DATA["identiques"]})
MULTI = [(re.compile(p, re.I), r) for p, r in _DATA["expressions"]]
FR_KEEP = set(_DATA["francais_a_garder"])
MERGE_OV = set(_DATA["fusion_n_apres_voyelle_ouverte"])

# Indices qu'un mot est français (on n'y touche pas).
FR_PATTERN = re.compile(r"(eau|eu|oi(?!n)|ai|au|qu|ç|â|ê|î|û|œ|ph|th|ée|es$|ent$|ance$|ence$|tion$|dre$|ssa|mm|^l'|^d'|^j'|oo)")
# Mots-outils pour reconnaître une ligne française ou créole.
_FR_LINE = re.compile(r"\b(le|les|des|et|est|je|tu|il|nous|vous|mon|ton|son|ma|ta|sa|pour|dans|qui|que|du|au|une|un|ne|pas|mes|tes|ses|notre|votre|sur|avec|par|mais|cœur|coeur|seigneur|jésus|dieu|gloire|toi|moi)\b", re.I)
_KR_LINE = re.compile(r"\b(mwen|mouin|moin|mwin|yon|gnou|nou|yo|li|pou|nan|se|sé|ki|ak|avèk|avek|bondye|bondié|jezi|jézu|jézi|ségnè|segnè|senyè|seyè|kè|ke|pa|ap|map|pap|lap|te|té|va|ou|w|m|l|kounye|tout|gen|gin|genyen|gingnin|anyen|angnin|lè|bay|ba|fè|fe|konn|kon|vin|vini|chante|lanmou|lavi|bèl|bon)\b", re.I)
# Marques de l'ancienne orthographe (pour décider si un chant est « ancien »).
OLD_MARK = re.compile(r"\b(mouin|moin|gnou|jézu|jezu|té|sé|gin|ségnè|segnè|foua|gloua|bézouin|konnin)\b", re.I)

_PRONOUN_SUFFIX = re.compile(r"(.+?)-(m|l|w|y|k|n|ou|nou|yo|li)$")
_DETERMINER_SUFFIX = re.compile(r"(.+?)-(a|la|an|lan|yo)$")
_PREFIX = re.compile(r"([mlnkwyt])-(.+)$")
_TOKEN = re.compile(r"[A-Za-zÀ-ÿ'’\-]+")


def is_french(line):
    """Vrai si la ligne a plus de mots-outils français que créoles."""
    return len(_FR_LINE.findall(line)) > len(_KR_LINE.findall(line))


def _looks_french(lw):
    return lw in FR_KEEP or (FR_PATTERN.search(lw) is not None and lw not in D)


def _lookup(word):
    return D.get(word, convert_word(word))


def _spelling_rules(w):
    """Règles de base : traits d'union, puis lettres de l'ancienne orthographe."""
    lw = w.lower()
    if _looks_french(lw):
        return w
    m = _PRONOUN_SUFFIX.fullmatch(lw)                   # kè-m -> kè m
    if m and m.group(1) not in ("vi", "fi"):
        base = _lookup(m.group(1))
        return f"{base if base[:1].isupper() else base.lower()} {m.group(2)}"
    m = _DETERMINER_SUFFIX.fullmatch(lw)                # sovè-a -> sovè a
    if m:
        return f"{_lookup(m.group(1))} {m.group(2)}"
    m = _PREFIX.fullmatch(lw)                           # m-ap -> m ap
    if m:
        return f"{m.group(1)} {_lookup(m.group(2))}"
    o = lw.replace("é", "e")
    o = o.replace("oua", "wa").replace("ouè", "wè").replace("oui", "wi").replace("ouin", "wen")
    o = re.sub(r"(?<=[bcdfgjklmnpstvz])ui", "wi", o)    # puisans -> pwisans
    o = re.sub(r"(?<!o)u", "i", o)                      # Jézu -> Jezi (le « u » seul se dit « i »)
    o = re.sub(r"gn(?=[aeèioò])", "ny", o)              # ségnè -> senyè
    o = re.sub(r"r(?=o|ò)", "w", o)                     # gro -> gwo
    o = re.sub(r"in(?![aeèioòu])", "en", o)             # min -> men
    return o


def _suffix_rules(w):
    """Mots en -n (nasale ou pronom « nou »), apostrophes, puis règles de base."""
    lw = w.lower().replace("’", "'")
    if _looks_french(lw):
        return w
    m = re.fullmatch(r"(.+?)-n$", lw)
    if m:
        b = m.group(1)
        if b in D:   # mot connu : pronom, sauf si la base finit par une voyelle nasale
            return D[b] + (" n" if not re.search(r"(an|on|in|en|oun)$", b) else "n")
        nasal = re.search(r"(an|on|in|en|oun)$", b)
        if (nasal or b in ("machi", "lalu", "fòtu")) and re.search(r"(an|on|in|en|oun|ou|u|i)$", b) \
                and b not in ("pou", "si", "li", "zanmi", "santi", "réjoui", "reyoui", "kondui", "konsoli"):
            return _spelling_rules(b) + "n"             # tan-n -> tann, pin-n -> penn
        if b in MERGE_OV:
            return _spelling_rules(b) + "n"             # mò-n -> mòn
        return _spelling_rules(b) + " n"                # pou-n -> pou n
    m = re.fullmatch(r"(.+?)'(m|l|w|n|y)$", lw)         # pou'l -> pou l
    if m:
        return f"{_lookup(m.group(1))} {m.group(2)}"
    m = re.fullmatch(r"([mnkwyt])'(.+)$", lw)           # m'ap -> m ap
    if m:
        return f"{m.group(1)} {_lookup(m.group(2))}"
    o = _spelling_rules(lw)
    if " " not in o:
        o = re.sub(r"ou(?=[aeèiò])", "w", o)            # doue -> dwe
        o = re.sub(r"m(?=[bp])", "n", o)                # tombé -> tonbe
    return o


def convert_word(w):
    """Convertit un mot absent du dictionnaire (renvoie des minuscules, sauf mot français gardé)."""
    lw = w.lower().replace("’", "'")
    if _looks_french(lw):
        return w
    lw2 = re.sub(r"(?<=[bcdfgjklmnpstvz])i[ée]", "ye", lw)     # pitié -> pitye
    lw2 = re.sub(r"(?<=[bcdfgjklmnpstvz])iè", "yè", lw2)       # riviè -> rivyè
    lw2 = re.sub(r"(?<=[bcdfgjkmnpstvz])ion", "yon", lw2)      # atansion -> atansyon
    w = lw2 if lw2 != lw else w
    lw = w.lower().replace("’", "'")
    m = re.fullmatch(r"([^\W\d_]+)-([^\W\d_]{2,})", lw)        # mouin-min'm, Jézu-Kri…
    if m and lw not in D and m.group(2) not in ("a", "la", "an", "lan", "yo", "ou", "nou", "li"):
        return f"{D.get(m.group(1), _suffix_rules(m.group(1)))} {D.get(m.group(2), _suffix_rules(m.group(2)))}"
    return _suffix_rules(w)


def _match_case(src, dst):
    if dst[:1].isupper():               # nom propre : majuscule toujours
        return dst
    if src.isupper() and len(src) > 1:
        return dst.upper()
    if src[:1].isupper():
        return dst[:1].upper() + dst[1:]
    return dst


def convert_line(line):
    """Convertit une ligne de chant. Les lignes en français sont rendues telles quelles."""
    if not line.strip() or is_french(line):
        return line
    s = line.replace("’", "'")
    for pat, rep in MULTI:
        s = pat.sub(lambda m, r=rep: _match_case(m.group(0), r), s)

    def tok(m):
        w = m.group(0)
        lw = w.lower()
        return _match_case(w, D[lw] if lw in D else convert_word(w))
    return re.sub(r" {2,}", " ", _TOKEN.sub(tok, s))


def convert_text(text):
    """Convertit un texte de plusieurs lignes (une strophe, un titre)."""
    return "\n".join(convert_line(l) for l in text.split("\n"))
