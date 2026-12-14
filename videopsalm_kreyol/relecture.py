"""Page HTML de relecture : chaque chant créole, ancien texte / nouveau texte, mot par mot.

Le relecteur coche « Correct » ou écrit la bonne version ; ses réponses restent dans son
navigateur et s'exportent en un fichier JSON.
"""
import difflib
import html
import re

_STYLE = """
body{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:auto;padding:20px;color:#1f2937;background:#fafaf9}
.intro{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:16px 20px}
nav{position:sticky;top:0;background:#fafaf9;padding:8px 0;border-bottom:1px solid #e5e7eb;display:flex;gap:16px;flex-wrap:wrap;z-index:2}
nav a{color:#1d4ed8;text-decoration:none} #prog{margin-left:auto;font-weight:600}
.song{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:12px 16px;margin:14px 0}
.song.done{border-color:#16a34a;background:#f0fdf4} .song.bad{border-color:#dc2626;background:#fef2f2}
.code{background:#1f2937;color:#fff;border-radius:6px;padding:1px 8px;font-size:.8em;margin-right:6px}
table{width:100%;border-collapse:collapse;font-size:15px} td,th{padding:3px 8px;vertical-align:top;border-bottom:1px solid #f3f4f6;text-align:left}
td:first-child{color:#6b7280;white-space:nowrap;width:70px;font-size:13px} td:nth-child(2){color:#6b7280;width:45%}
del{background:#fee2e2;color:#991b1b} ins{background:#dcfce7;color:#166534;text-decoration:none;font-weight:600}
.fb{display:flex;gap:12px;align-items:flex-start;margin-top:8px} textarea{flex:1;min-height:34px;font:inherit;border:1px solid #d1d5db;border-radius:6px;padding:4px 8px}
button{font:inherit;padding:6px 14px;border-radius:8px;border:1px solid #1d4ed8;background:#1d4ed8;color:#fff;cursor:pointer}
"""

_SCRIPT = """
const K='vp-relecture-v1';let st=JSON.parse(localStorage.getItem(K)||'{}');
function save(){localStorage.setItem(K,JSON.stringify(st));upd()}
function upd(){let n=0,b=0;document.querySelectorAll('.song').forEach(s=>{const v=st[s.id]||{};s.classList.toggle('done',!!v.ok&&!v.txt);s.classList.toggle('bad',!!v.txt);if(v.ok||v.txt)n++;if(v.txt)b++});
document.getElementById('prog').textContent=n+' / '+document.querySelectorAll('.song').length+' relus · '+b+' erreur(s)'}
document.querySelectorAll('.ok').forEach(c=>{const i=c.dataset.id;c.checked=!!(st[i]||{}).ok;c.onchange=()=>{st[i]=Object.assign(st[i]||{},{ok:c.checked});save()}});
document.querySelectorAll('textarea').forEach(t=>{const i=t.dataset.id;t.value=(st[i]||{}).txt||'';t.oninput=()=>{st[i]=Object.assign(st[i]||{},{txt:t.value});save()}});
function exp(){const out={};for(const[k,v]of Object.entries(st))if(v.ok||v.txt){out[k]={chant:document.querySelector('#'+CSS.escape(k)+' h3').textContent,correct:!!v.ok&&!v.txt,remarque:v.txt||''}}
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{type:'application/json'}));a.download='remarques-relecture-creole.json';a.click()}
upd();
"""


def _wdiff(a, b):
    wa, wb = re.split(r"(\s+)", a), re.split(r"(\s+)", b)
    A, B = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, wa, wb).get_opcodes():
        x, y = html.escape("".join(wa[i1:i2])), html.escape("".join(wb[j1:j2]))
        if op == "equal":
            A.append(x)
            B.append(y)
        else:
            A.append(f"<del>{x}</del>" if x.strip() else x)
            B.append(f"<ins>{y}</ins>" if y.strip() else y)
    return "".join(A), "".join(B)


def song_section(sid, code, old_title, new_title, old_verses, new_verses, extra=""):
    rows, seen = [], set()
    if new_title.strip() != old_title.strip():
        a, b = _wdiff(old_title.strip(), new_title.strip())
        rows.append(f"<tr><td>Titre</td><td>{a}</td><td>{b}</td></tr>")
    for n, (v, nv) in enumerate(zip(old_verses, new_verses), 1):
        label = "Refrain" if v.get("Tag") else f"Str. {n}"
        for la, lb in zip(v.get("Text", "").split("\n"), nv.split("\n")):
            if la != lb and (la, lb) not in seen:
                seen.add((la, lb))
                a, b = _wdiff(la, lb)
                rows.append(f"<tr><td>{label}</td><td>{a}</td><td>{b}</td></tr>")
    if not rows:
        return ""
    return (f'<section class=song id="{sid}"><h3><span class=code>{html.escape(code)}</span> {html.escape(new_title.strip())}</h3>'
            f"<table><tr><th></th><th>Avant</th><th>Après</th></tr>{''.join(rows)}</table>{extra}"
            f'<div class=fb><label><input type=checkbox data-id="{sid}" class=ok> Correct</label> '
            f'<textarea data-id="{sid}" placeholder="Une erreur ? Écris la bonne version ici…"></textarea></div></section>')


def page(sections_by_book, regles):
    """sections_by_book : [(nom du recueil, [html de chaque chant])]"""
    toc = " ".join(f"<a href='#b{i}'>{html.escape(n)} ({len(s)})</a>" for i, (n, s) in enumerate(sections_by_book))
    body = "".join(f"<h2 id='b{i}'>{html.escape(n)} : {len(s)} chants</h2>{''.join(s)}" for i, (n, s) in enumerate(sections_by_book))
    total = sum(len(s) for _, s in sections_by_book)
    return f"""<!DOCTYPE html><html lang=fr><head><meta charset=utf-8><title>Relecture créole</title><style>{_STYLE}</style></head><body>
<h1>Relecture : passage au créole moderne</h1>
<div class=intro><p>Chaque chant créole, ligne par ligne : <del>ancien texte</del>, <ins>nouveau texte</ins>. Seules les lignes modifiées sont affichées ({total} chants).</p>
<p><b>Règles :</b> {html.escape(regles)}</p>
<p>Coche <b>Correct</b> quand tout est bon, ou écris la bonne version dans la case. Tes réponses restent dans ce navigateur ; à la fin, clique sur <b>Exporter mes remarques</b>.</p>
<button onclick="exp()">Exporter mes remarques</button></div>
<nav>{toc}<span id=prog></span></nav>{body}<script>{_SCRIPT}</script></body></html>"""
