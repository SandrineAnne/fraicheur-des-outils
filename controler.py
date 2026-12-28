#!/usr/bin/env python3
"""Fraîcheur des outils : lit les dates DANS chaque outil, ouvre chaque page à des dates futures, vérifie la forme de chaque source (sources.py), écrit etat.json, site/index.html et bilan.md.
Usage : python3 controler.py <dossier des copies> [--jour AAAA-MM-JJ] [--sans-voyage] [--sans-reseau]
Règle : aucune date n'est recopiée à la main. Une date introuvable dans l'outil est une anomalie, jamais une supposition."""
import argparse, base64, datetime as dt, functools, http.server, json, pathlib, re, subprocess, sys, threading, urllib.request
R = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(R)); import sources
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
BIENTOT = {'droit': 90, 'annuel': 60, 'liste': 90, 'automatique': 0}  # jours d'avance de l'alerte jaune : un choix ; jamais plus du tiers du délai de l'étiquette
VOYAGES = [0, 91, 182, 365, 730]  # aujourd'hui, 3 mois, 6 mois, 1 an, 2 ans
RANG = {'vert': 0, 'gris': 0, 'jaune': 1, 'rouge': 2}

def lire_date(t):
    """« 2027-12-31 », « 31 décembre 2027 » ou « 2026 » (fin de l'exercice)."""
    t = str(t).strip()
    if re.fullmatch(r'\d{4}', t): return dt.date(int(t), 12, 31)
    m = re.fullmatch(r'(\d{1,2})(?:er)? (\w+) (\d{4})', t)
    if m and m[2].lower() in MOIS: return dt.date(int(m[3]), MOIS.index(m[2].lower()) + 1, int(m[1]))
    return dt.date.fromisoformat(t)

def trouver(dossier, ou):
    """La date écrite dans l'outil. Plusieurs dates différentes pour un même motif : anomalie."""
    f = dossier / ou['fichier']
    if not f.is_file(): raise ValueError(f'fichier absent : {ou["fichier"]}')
    texte = f.read_text(encoding='utf-8')
    if 'json' in ou:
        v = [json.loads(texte)]
        for cle in ou['json'].split('.'): v = [y for x in v for y in (x.values() if cle == '*' else [x[cle]] if cle in x else [])]
        v = [x for x in v if x]
    else: v = re.findall(ou['motif'], texte)
    if not v: raise ValueError(f'date introuvable dans {ou["fichier"]}')
    dates = {lire_date(x) for x in v}
    if 'json' not in ou and len(dates) > 1: raise ValueError(f'plusieurs dates dans {ou["fichier"]} : ' + ', '.join(sorted(map(str, dates))))
    return min(dates)

def juger(e, dossier, jour):
    r = {k: e[k] for k in ('id', 'nom', 'nature', 'pourquoi', 'lien')}
    try:
        if 'limite' in e: limite = trouver(dossier, e['limite'])
        else: d = trouver(dossier, e['date']); r['date'] = d.isoformat(); limite = d + dt.timedelta(days=e['delai'])
        for m in e.get('memes', []):
            autre = trouver(dossier, m)
            if autre != d: raise ValueError(f'dates qui se contredisent : {d} et {autre} ({m["fichier"]})')
        reste = (limite - jour).days; alerte = min(BIENTOT[e['nature']], e.get('delai', 10 ** 6) // 3); r.update(limite=limite.isoformat(), alerte=alerte, etat='rouge' if reste < 0 else 'jaune' if reste < alerte else 'vert')
    except (ValueError, KeyError, json.JSONDecodeError) as x: r.update(etat='rouge', anomalie=str(x))
    return r

class Muet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Serveur(http.server.ThreadingHTTPServer):
    def handle_error(self, *a): pass  # page fermée avant la fin d'un téléchargement : sans importance

def voyager(outil, dossier, etiquettes, jour):
    """Ouvre chaque page aujourd'hui puis dans le futur. Relève les erreurs qu'aujourd'hui n'a pas, et l'absence d'avertissement."""
    from playwright.sync_api import sync_playwright
    s = Serveur(('127.0.0.1', 0), functools.partial(Muet, directory=str(dossier / outil['dossier']))); threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{s.server_port}/'; sortie = []; limites = {e['id']: e.get('limite') for e in etiquettes}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for pg in outil['pages']:
            depart = None; a = pg.get('avertit'); passages = []
            for n in VOYAGES:
                quand = jour + dt.timedelta(days=n); c = b.new_context(viewport={'width': 1280, 'height': 900}, locale='fr-FR', timezone_id='Europe/Paris'); g = c.new_page(); erreurs = []
                g.on('pageerror', lambda x: erreurs.append(str(x)[:160])); g.route('**/*', lambda r: r.continue_() if r.request.url.startswith((base, 'data:', 'blob:')) else r.abort())
                g.clock.set_fixed_time(quand.isoformat() + 'T10:00:00')
                try: g.goto(base + pg['page'], wait_until='load', timeout=60000); g.wait_for_timeout(2500); texte = g.inner_text('body')
                except Exception as x: erreurs.append('ne s’ouvre pas : ' + str(x).split('\n')[0][:120]); texte = ''
                c.close(); depart = set(erreurs) if n == 0 else depart; l = limites.get(a['etiquette']) if a else None
                prevenu = bool(a and re.search(a['motif'], texte)); perime = bool(l and quand > dt.date.fromisoformat(l))
                passages.append({'jour': quand.isoformat(), 'erreurs': erreurs if n == 0 else [e for e in erreurs if e not in depart], 'prevenu': prevenu, 'perime': perime, 'muet': bool(a and perime and not prevenu)})
            sortie.append({'page': pg['page'], 'passages': passages})
        b.close()
    s.shutdown(); return sortie

def en_ligne(url):
    try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'fraicheur-des-outils'}), timeout=30).status == 200
    except Exception: return False

def controler(registre, copies, jour, voyage=True, reseau=True, avant=None):
    outils = []; retenu = {o['depot']: o.get('sources') or [] for o in (avant or {}).get('outils', [])}  # sans réseau, le dernier état connu des sources reste
    vues = sources.controler({o['depot']: o['sources'] for o in registre['outils'] if o.get('sources')}, retenu, jour) if reseau else retenu
    for o in registre['outils']:
        d = copies / o['depot']; r = {k: o.get(k, '') for k in ('nom', 'sert', 'depot', 'site')}; r['problemes'] = []; r['sources'] = vues.get(o['depot'], [])
        if not d.is_dir(): r.update(etat='rouge', etiquettes=[], pages=[]); r['problemes'].append('Dépôt introuvable.'); outils.append(r); continue
        r['modifie'] = subprocess.run(['git', '-C', str(d), 'log', '-1', '--format=%cs'], capture_output=True, text=True).stdout.strip()
        r['etiquettes'] = [juger(e, d, jour) for e in o['etiquettes']]; r['pages'] = []
        r['problemes'] += [f'{e["nom"]} : {e["anomalie"]}.' for e in r['etiquettes'] if 'anomalie' in e]
        if reseau and o.get('site') and not en_ligne(o['site']): r['problemes'].append('Le site ne répond pas.')
        if voyage and o['pages']:
            if o.get('preparer'): subprocess.run(o['preparer'], cwd=d, check=True, capture_output=True)
            r['pages'] = voyager(o, d, r['etiquettes'], jour)
            for p in r['pages']:
                for x in p['passages']:
                    if x['erreurs']: r['problemes'].append(f'{p["page"]} : erreur au {fr(x["jour"])} ({x["erreurs"][0]}).'); break
                m = next((x for x in p['passages'] if x['muet']), None)
                if m: r['problemes'].append(f'{p["page"]} : ouverte à la date du {fr(m["jour"])}, données dépassées sans avertissement.')
        # Une source qui change n'arrête pas l'outil : ses données sont déjà dedans. Il est « à revoir » avant la prochaine mise à jour, jamais « à traiter ».
        etats = [e['etat'] for e in r['etiquettes']] + ['jaune' for s in r['sources'] if s['etat'] in ('jaune', 'rouge')] + (['rouge'] if any('avertissement' not in x for x in r['problemes']) else ['jaune'] if r['problemes'] else [])
        r['etat'] = max(etats, key=RANG.get) if etats else 'gris'; outils.append(r)
    return {'jour': jour.isoformat(), 'outils': outils}

def fr(j): d = dt.date.fromisoformat(j); return f'{"1er" if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}'
def bilan(e):
    mot = {'vert': '🟢 À jour', 'jaune': '🟡 À revoir bientôt', 'rouge': '🔴 À traiter', 'gris': '⚪ Sans donnée datée'}
    L = [f'## Contrôle du {fr(e["jour"])}', '', '| Outil | État | Prochaine date limite | Sources en forme |', '|---|---|---|---|']
    for o in e['outils']:
        lim = sorted((x['limite'], x['nom']) for x in o['etiquettes'] if 'limite' in x and x['nature'] != 'automatique') or sorted((x['limite'], x['nom']) for x in o['etiquettes'] if 'limite' in x)
        L.append(f'| {o["nom"]} | {mot[o["etat"]]} | {fr(lim[0][0]) + " : " + lim[0][1] if lim else "aucune"} | {f"{sum(s['etat'] == 'vert' for s in o['sources'])} sur {len(o['sources'])}" if o.get('sources') else ""} |')
    p = [f'- **{o["nom"]}** : {x}' for o in e['outils'] for x in o['problemes']]
    p += [f'- **{o["nom"]}** : la source [{s["nom"]}]({s["lien"]}) ({s["producteur"]}) {s["dit"]}. L’outil marche toujours. À corriger avant la prochaine mise à jour de ses données.' for o in e['outils'] for s in o.get('sources', []) if s['etat'] in ('jaune', 'rouge')]
    q = [f'- [{s["nom"]}]({s["lien"]}) ({s["producteur"]}), pour {o["nom"]} : {s["dit"].split(" : ")[-1]}.' for o in e['outils'] for s in o.get('sources', []) if s['etat'] == 'attente']
    if q: p = (p or ['Rien.']) + ['', '### Sources sans réponse aujourd’hui', '', 'À confirmer demain : une panne d’un jour ne donne pas l’alerte.', ''] + q
    return '\n'.join(L + ['', '### À regarder', ''] + (p or ['Rien.'])) + '\n'
def page(e):
    t = (R / 'gabarit/index.html').read_text(encoding='utf-8')
    return t.replace('@@POLICE@@', base64.b64encode((R / 'gabarit/figtree.woff2').read_bytes()).decode()).replace('@@ETAT@@', json.dumps(e, ensure_ascii=False).replace('<', '\\u003c'))
def signature(e): return sorted((o['depot'], x) for o in e['outils'] for x in o['problemes'] + [f'{i["nom"]} : {i["etat"]}' for i in o['etiquettes'] if i['etat'] != 'vert'] + [f'{s["nom"]} : {s["dit"].split(" depuis ")[0]}' for s in o.get('sources', []) if s['etat'] in ('jaune', 'rouge')])

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('copies', type=pathlib.Path); a.add_argument('--jour', type=dt.date.fromisoformat, default=dt.date.today()); a.add_argument('--sans-voyage', action='store_true'); a.add_argument('--sans-reseau', action='store_true'); a = a.parse_args()
    f = R / 'etat.json'; hier = json.loads(f.read_text(encoding='utf-8')) if f.exists() else None; avant = signature(hier) if hier else None
    registre = json.loads((R / 'outils.json').read_text(encoding='utf-8')); S = json.loads((R / 'sources.json').read_text(encoding='utf-8'))
    for o in registre['outils']: o['sources'] = S.get(o['depot'], [])
    e = controler(registre, a.copies.resolve(), a.jour, not a.sans_voyage, not a.sans_reseau, hier)
    f.write_text(json.dumps(e, ensure_ascii=False, indent=1) + '\n', encoding='utf-8'); (R / 'site').mkdir(exist_ok=True); (R / 'site/index.html').write_text(page(e), encoding='utf-8'); (R / 'bilan.md').write_text(bilan(e), encoding='utf-8')
    print(bilan(e)); print('CHANGEMENT' if signature(e) != avant else 'PAREIL')
