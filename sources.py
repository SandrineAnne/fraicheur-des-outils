"""La forme des sources : chaque jour, un petit test par source de données publiques, avant que quelqu'un en ait besoin.
Pour chacune : répond-elle, et les colonnes que l'outil lit portent-elles toujours le même nom ? Seule la description est demandée, jamais le fichier entier.

Dans sources.json, quatre genres :
  ods        portail Opendatasoft (OFGL, Caf, DGFiP, Éducation nationale…) : adresse du portail et nom du jeu
  csv        fichier plat : seul le début est lu, pour l'en-tête
  datagouv   fichier dont l'adresse change à chaque parution : retrouvé par son titre dans le jeu de data.gouv.fr
  json       une petite réponse d'exemple : les noms du premier élément (ou, avec « valeurs », la liste des identifiants attendus)
Règle : les colonnes vues sont retenues d'un jour à l'autre (etat.json). Une colonne qui disparaît est nommée le jour même. Une source muette ne donne l'alerte que le deuxième jour. Le premier, elle est comptée à part : ni bonne, ni mauvaise."""
import concurrent.futures, csv, datetime as dt, io, json, re, time, urllib.request, zlib
UA = {'User-Agent': 'fraicheur-des-outils (github.com/SandrineAnne/fraicheur-des-outils)', 'Accept-Encoding': 'identity'}
PAUSES = (4, 12)  # deux nouveaux essais avant de dire qu'une source ne répond pas

def deplier(b):
    """Certains portails compressent leur réponse même quand on demande l'inverse. Un début de fichier compressé se lit aussi."""
    return zlib.decompressobj(47).decompress(b) if b[:2] == b'\x1f\x8b' else b

def prendre(url, debut=None):
    for k in range(len(PAUSES) + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **({'Range': f'bytes=0-{debut - 1}'} if debut else {})}), timeout=60) as r: return deplier(r.read(debut) if debut else r.read())
        except Exception as e:
            if k == len(PAUSES) or getattr(e, 'code', 500) in (400, 401, 403, 404, 410): raise
            time.sleep(PAUSES[k])

def entete(url):
    """La première ligne d'un fichier plat, quel que soit son séparateur."""
    t = prendre(url, 65536).decode('utf-8-sig', 'replace').split('\n', 1)[0].rstrip('\r')
    return next(csv.reader(io.StringIO(t), delimiter=max(';,|\t', key=t.count)))

def noms(s):
    """Les noms de colonnes d'une source aujourd'hui."""
    if s['genre'] == 'ods': return [f['name'] for f in json.loads(prendre(f'{s["portail"]}/api/explore/v2.1/catalog/datasets/{s["jeu"]}'))['fields']]
    if s['genre'] == 'csv': return entete(s['url'])
    if s['genre'] == 'datagouv':
        L = [r for r in json.loads(prendre(f'https://www.data.gouv.fr/api/1/datasets/{s["jeu"]}/'))['resources'] if re.search(s['titre'], r.get('title') or '')]
        if not L: raise LookupError('fichier introuvable dans le jeu : son titre a changé')
        return entete(max(L, key=lambda r: (r['title'] if s.get('dernier') == 'titre' else '', r.get('last_modified') or ''))['url']) if s['colonnes'] else []
    d = json.loads(prendre(s['url']))
    for c in s.get('dans', '').split('.') if s.get('dans') else []: d = d[c]
    if 'valeurs' in s: return [x.get(s['valeurs']) for x in d]
    return list(d[0] if isinstance(d, list) else d)

def page(s):
    if s.get('page'): return s['page']
    return f'{s["portail"]}/explore/dataset/{s["jeu"]}/' if s['genre'] == 'ods' else f'https://www.data.gouv.fr/datasets/{s["jeu"]}/' if s['genre'] == 'datagouv' else s['url']

def lire(s):
    try: return set(noms(s))
    except Exception as e: return e

def juger(s, avant, jour, lu=None):
    """avant : ce que le passage précédent a retenu de cette source. Rend l'état du jour et de quoi s'en souvenir."""
    r = {'nom': s['nom'], 'producteur': s['producteur'], 'lien': page(s), 'etat': 'vert'}; vues = avant.get('vues') or []
    presentes = e = lire(s) if lu is None else lu
    if isinstance(e, LookupError): return {**r, 'etat': 'rouge', 'dit': str(e) if not isinstance(e, KeyError) else f'la réponse a changé de forme ({e} introuvable)', 'vues': vues}
    if isinstance(e, Exception):
        depuis = avant.get('muette') or jour.isoformat(); n = (jour - dt.date.fromisoformat(depuis)).days + 1; perdue = getattr(e, 'code', 0) in (404, 410)
        motif = 'adresse introuvable' if perdue else 'accès refusé' if getattr(e, 'code', 0) in (401, 403) else f'erreur {e.code}' if hasattr(e, 'code') else 'réponse illisible' if isinstance(e, ValueError) else 'trop lente ou injoignable'
        return {**r, 'vues': vues, 'muette': depuis, 'detail': f'{type(e).__name__} : {e}'[:160], **({'etat': 'rouge' if perdue else 'jaune', 'dit': f'ne répond pas depuis {n} jours : {motif}'} if n > 1 else {'etat': 'attente', 'dit': f'n’a pas répondu aujourd’hui : {motif}'})}
    lues = s['colonnes']; perdues = [c for c in lues if c in vues and c not in presentes]; jamais = [c for c in lues if c not in vues and c not in presentes]; r['vues'] = [c for c in lues if c in presentes or c in vues]
    if perdues: return {**r, 'etat': 'rouge', 'dit': 'a changé de forme, introuvable : ' + ', '.join(perdues)}
    if jamais: return {**r, 'etat': 'jaune', 'dit': 'colonne attendue et jamais vue : ' + ', '.join(jamais)}
    return r

def controler(registre, avant, jour):
    """{dépôt: [sources]}. Une source partagée par plusieurs outils n'est demandée qu'une fois."""
    memoire = {(d, s['nom']): s for d, L in avant.items() for s in L}; T = [(d, s) for d, L in registre.items() for s in L]
    cle = lambda s: json.dumps({k: v for k, v in s.items() if k not in ('nom', 'producteur', 'page', 'colonnes')} | {'vide': not s['colonnes']}, sort_keys=True); uniques = {cle(s): s for _, s in T}
    with concurrent.futures.ThreadPoolExecutor(6) as x: lus = dict(zip(uniques, x.map(lire, uniques.values())))
    R = [juger(s, memoire.get((d, s['nom'])) or {}, jour, lus[cle(s)]) for d, s in T]
    out = {}
    for (d, _), r in zip(T, R): out.setdefault(d, []).append(r)
    return out
