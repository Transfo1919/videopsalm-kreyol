"""Lecture et modification des fichiers de VideoPsalm.

VideoPsalm écrit un JSON « relâché » : clés sans guillemets et vrais retours à la ligne dans
les chaînes. On le lit avec json5 après avoir échappé ces retours à la ligne.

Pour écrire, on ne ré-sérialise jamais le fichier : on repère la position exacte de chaque
chaîne et de chaque chant, et on remplace seulement ces morceaux. Le reste du fichier reste
identique à l'octet près, ce qui évite toute surprise au chargement dans VideoPsalm.
"""
import zipfile
from datetime import datetime
from pathlib import Path

import json5

BS = chr(92)


def _escape_newlines(t):
    out, ins, esc = [], False, False
    for ch in t:
        if ins:
            if esc:
                esc = False
            elif ch == BS:
                esc = True
            elif ch == '"':
                ins = False
            elif ch == "\n":
                out.append(BS + "n")
                continue
            elif ch == "\r":
                continue
        elif ch == '"':
            ins = True
        out.append(ch)
    return "".join(out)


def loads(data):
    """Lit un JSON VideoPsalm (bytes ou str)."""
    if isinstance(data, bytes):
        data = data.decode("utf-8-sig")
    return json5.loads(_escape_newlines(data))


def is_protected(path):
    """Un recueil .vpc chiffré par l'éditeur (on ne le lit pas et on n'y touche pas)."""
    with zipfile.ZipFile(path) as z:
        return bool(z.infolist()[0].flag_bits & 1)


def read_raw(path):
    """Texte brut d'un recueil (.json, ou le JSON contenu dans un .vpc)."""
    path = Path(path)
    if path.suffix.lower() == ".vpc":
        with zipfile.ZipFile(path) as z:
            return z.read(z.namelist()[0]).decode("utf-8")
    return path.read_bytes().decode("utf-8")


def write_raw(path, text):
    path = Path(path)
    data = text.encode("utf-8")
    if path.suffix.lower() != ".vpc":
        path.write_bytes(data)
        return
    with zipfile.ZipFile(path) as z:
        info = z.infolist()[0]
    tmp = path.with_suffix(".vpc.tmp")
    with zipfile.ZipFile(tmp, "w", compression=info.compress_type) as zo:
        zi = zipfile.ZipInfo(info.filename, date_time=datetime.now().timetuple()[:6])
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        zo.writestr(zi, data)
    tmp.replace(path)


def load_book(path):
    return loads(read_raw(path))


# ---------- analyseur avec positions ----------
class _Parser:
    def __init__(self, s):
        self.s = s

    def ws(self, i):
        while i < len(self.s) and self.s[i] in " \t\r\n﻿":
            i += 1
        return i

    def value(self, i):
        i = self.ws(i)
        c = self.s[i]
        if c == "{":
            return self.obj(i)
        if c == "[":
            return self.arr(i)
        if c == '"':
            return self.string(i)
        j = i
        while j < len(self.s) and self.s[j] not in ",}] \t\r\n":
            j += 1
        return {"t": "lit", "a": i, "b": j, "v": self.s[i:j]}, j

    def string(self, i):
        j, out = i + 1, []
        while self.s[j] != '"':
            if self.s[j] == BS:
                out.append(self.s[j + 1])
                j += 2
            else:
                out.append(self.s[j])
                j += 1
        return {"t": "str", "a": i, "b": j + 1, "v": "".join(out)}, j + 1

    def obj(self, i):
        node = {"t": "obj", "a": i, "k": {}}
        i += 1
        while True:
            i = self.ws(i)
            if self.s[i] == "}":
                node["b"] = i + 1
                return node, i + 1
            if self.s[i] == '"':
                k, i = self.string(i)
                key = k["v"]
            else:
                j = self.s.index(":", i)
                key, i = self.s[i:j].strip(), j
            i = self.ws(i)
            v, i = self.value(i + 1)
            node["k"][key] = v
            i = self.ws(i)
            if self.s[i] == ",":
                i += 1

    def arr(self, i):
        node = {"t": "arr", "a": i, "items": []}
        i += 1
        while True:
            i = self.ws(i)
            if self.s[i] == "]":
                node["b"] = i + 1
                return node, i + 1
            v, i = self.value(i)
            node["items"].append(v)
            i = self.ws(i)
            if self.s[i] == ",":
                i += 1


def _quote(text, like):
    nl = "\r\n" if "\r\n" in like else "\n"
    t = text.replace("\r\n", "\n").replace(BS, BS + BS).replace('"', BS + '"').replace("\n", nl)
    return '"' + t + '"'


def edit_book(raw, new_texts=None, delete=(), titles=None):
    """Modifie un recueil en place.

    new_texts : {index du chant: [texte de chaque strophe]}
    titles    : {index du chant: nouveau titre}
    delete    : index des chants à supprimer
    Renvoie (nouveau texte, nombre de modifications). La date de version est mise à jour
    pour que VideoPsalm préfère ce fichier à une ancienne copie.
    """
    new_texts, titles, delete = new_texts or {}, titles or {}, set(delete)
    root, _ = _Parser(raw).value(0)
    edits = []
    for i, node in enumerate(root["k"]["Songs"]["items"]):
        if i in delete:
            a, b, j = node["a"], node["b"], node["b"]
            while raw[j] in " \t\r\n":
                j += 1
            if raw[j] == ",":
                b = j + 1
            else:
                k = a - 1
                while raw[k] in " \t\r\n":
                    k -= 1
                if raw[k] == ",":
                    a = k
            edits.append((a, b, ""))
            continue
        if i in new_texts and "Verses" in node["k"]:
            for v, txt in zip(node["k"]["Verses"]["items"], new_texts[i]):
                s = v["k"].get("Text")
                if s and s["v"].replace("\r\n", "\n") != txt:
                    edits.append((s["a"], s["b"], _quote(txt, raw[s["a"]:s["b"]])))
        s = node["k"].get("Text")
        if s and i in titles and s["v"] != titles[i]:
            edits.append((s["a"], s["b"], _quote(titles[i], raw[s["a"]:s["b"]])))
    vd = root["k"].get("VersionDate")
    if vd and edits:
        edits.append((vd["a"], vd["b"], '"' + datetime.now().strftime("%Y%m%d%H%M%S") + '"'))
    out = raw
    for a, b, t in sorted(edits, key=lambda e: -e[0]):
        out = out[:a] + t + out[b:]
    return out, len(edits)
