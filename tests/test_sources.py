"""Essais du contrôle des sources, avec un faux portail sur ce poste. Usage : python3 tests/test_sources.py"""
import datetime as dt, http.server, json, pathlib, sys, threading
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R)); import controler as c, sources as s
J = dt.date.fromisoformat; s.PAUSES = (0, 0); PAGES, DEMANDES = {}, []
class Portail(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        DEMANDES.append(self.path); v = PAGES.get(self.path); b = v if isinstance(v, bytes) else json.dumps(v).encode() if v is not None else b''
        if isinstance(v, int): self.send_response(v); self.end_headers(); return
        self.send_response(200 if v is not None else 404); self.end_headers()
        try: self.wfile.write(b)
        except OSError: pass  # lecture arrêtée après l'en-tête : voulu
    def log_message(self, *a): pass
P = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Portail); threading.Thread(target=P.serve_forever, daemon=True).start(); U = f'http://127.0.0.1:{P.server_port}'
JEU = '/api/explore/v2.1/catalog/datasets/comptes'; ods = {'nom': 'Comptes', 'producteur': 'OFGL', 'genre': 'ods', 'portail': U, 'jeu': 'comptes', 'colonnes': ['siren', 'montant']}
champs = lambda *n: {'fields': [{'name': x} for x in n]}
def suite(source, *jours):
    """Plusieurs jours de suite : chaque jour se souvient du précédent."""
    a, L = {}, []
    for jour, chemin, v in jours: PAGES[chemin] = v; a = s.juger(source, a, J(jour)); L.append(a)
    return L
def test_colonne_renommee_dite_le_jour_meme():
    a, b, d, e = suite(ods, ('2027-01-01', JEU, champs('siren', 'montant', 'autre')), ('2027-01-02', JEU, champs('siren', 'montant_eur')), ('2027-01-03', JEU, champs('siren', 'montant_eur')), ('2027-01-04', JEU, champs('montant', 'siren')))
    assert a['etat'] == 'vert' and b['etat'] == 'rouge' and 'introuvable : montant' in b['dit'] and 'siren' not in b['dit'], b
    assert d['etat'] == 'rouge' and e['etat'] == 'vert' and 'dit' not in e, 'elle reste signalée tant que rien ne change, puis se referme'
def test_colonne_ajoutee_sans_importance(): assert suite(ods, ('2027-01-01', JEU, champs('siren', 'montant')), ('2027-01-02', JEU, champs('z', 'montant', 'y', 'siren')))[1]['etat'] == 'vert'
def test_colonne_jamais_vue(): r = suite(ods, ('2027-01-01', JEU, champs('siren')))[0]; assert r['etat'] == 'jaune' and 'jamais vue : montant' in r['dit'], r
def test_panne_d_un_jour_silencieuse():
    a, b, d, e = suite(ods, ('2027-01-01', JEU, champs('siren', 'montant')), ('2027-01-02', JEU, 503), ('2027-01-03', JEU, 503), ('2027-01-04', JEU, champs('siren', 'montant')))
    assert b['etat'] == 'attente' and 'aujourd’hui : erreur 503' in b['dit'] and d['etat'] == 'jaune' and '2 jours' in d['dit'] and e['etat'] == 'vert' and 'muette' not in e, (b, d, e)
def test_panne_n_efface_pas_la_memoire(): L = suite(ods, ('2027-01-01', JEU, champs('siren', 'montant')), ('2027-01-02', JEU, 500), ('2027-01-03', JEU, champs('siren'))); assert L[2]['etat'] == 'rouge' and 'montant' in L[2]['dit'], L[2]
def test_adresse_supprimee(): L = suite(ods, ('2027-01-01', JEU, champs('siren', 'montant')), ('2027-01-02', JEU, None), ('2027-01-03', JEU, None)); assert L[1]['etat'] == 'attente' and L[2]['etat'] == 'rouge' and 'adresse introuvable' in L[2]['dit'], L
def test_reponse_d_une_autre_forme(): L = suite(ods, ('2027-01-01', JEU, champs('siren', 'montant')), ('2027-01-02', JEU, {'autre': []})); assert L[1]['etat'] == 'rouge' and 'changé de forme' in L[1]['dit'], L[1]
def test_fichiers_plats():
    for sep in ';,|\t':
        f = {'nom': 'F', 'producteur': 'X', 'genre': 'csv', 'url': U + '/f.csv', 'colonnes': ['Métier', "Lieu d'affectation"]}; tete = f'\ufeff"Métier"{sep}Lieu d\'affectation{sep}Autre\r\n'
        PAGES['/f.csv'] = tete.encode() + b'a' * 3_000_000; assert s.juger(f, {}, J('2027-01-01'))['etat'] == 'vert', sep
    PAGES['/f.csv'] = 'Metier;Lieu\n'.encode(); assert s.juger(f, {'vues': f['colonnes']}, J('2027-01-01'))['etat'] == 'rouge'
def test_reponse_compressee_sans_l_avoir_demande():
    import gzip; PAGES[JEU] = gzip.compress(json.dumps(champs('siren', 'montant')).encode()); assert s.juger(ods, {}, J('2027-01-01'))['etat'] == 'vert'
    PAGES['/g.csv'] = gzip.compress(('Métier;Lieu\n' + ''.join(f'{i};{i * 7919}\n' for i in range(400000))).encode()); assert len(PAGES['/g.csv']) > 65536; assert s.juger({'nom': 'G', 'producteur': 'X', 'genre': 'csv', 'url': U + '/g.csv', 'colonnes': ['Métier', 'Lieu']}, {}, J('2027-01-01'))['etat'] == 'vert'
    PAGES[JEU] = b'<html>maintenance</html>'; r = s.juger(ods, {}, J('2027-01-01')); assert r['etat'] == 'attente' and 'illisible' in r['dit'], r
def test_petite_reponse_et_catalogue():
    PAGES['/c.json'] = [{'nom': 'Adon', 'code': '45001'}]; j = {'nom': 'C', 'producteur': 'X', 'genre': 'json', 'url': U + '/c.json', 'colonnes': ['nom', 'code']}; assert s.juger(j, {}, J('2027-01-01'))['etat'] == 'vert'
    PAGES['/k.json'] = [{'identifier': 'DS_A'}, {'identifier': 'DS_B'}]; k = {**j, 'url': U + '/k.json', 'valeurs': 'identifier', 'colonnes': ['DS_A', 'DS_B']}; assert s.juger(k, {}, J('2027-01-01'))['etat'] == 'vert'
    PAGES['/k.json'] = [{'identifier': 'DS_A'}]; assert 'DS_B' in s.juger(k, {'vues': ['DS_A', 'DS_B']}, J('2027-01-01'))['dit']
def test_fichier_retrouve_par_son_titre():
    vrai = s.prendre; s.prendre = lambda u, debut=None: vrai(u.replace('https://www.data.gouv.fr', U), debut); d = {'nom': 'D', 'producteur': 'X', 'genre': 'datagouv', 'jeu': 'offres', 'titre': r'^offres-\d{8}\.csv$', 'colonnes': ['Métier'], 'dernier': 'titre'}
    try:
        PAGES['/a.csv'], PAGES['/b.csv'] = 'Métier\n'.encode(), 'Metier\n'.encode(); L = [{'title': 'offres-20270101.csv', 'url': U + '/a.csv'}, {'title': 'offres-20261231.csv', 'url': U + '/b.csv'}, {'title': 'notice.pdf', 'url': U + '/n'}]
        PAGES['/api/1/datasets/offres/'] = {'resources': L}; assert s.juger(d, {}, J('2027-01-01'))['etat'] == 'vert'
        PAGES['/api/1/datasets/offres/'] = {'resources': L[2:]}; r = s.juger(d, {}, J('2027-01-02')); assert r['etat'] == 'rouge' and 'titre a changé' in r['dit'], r
    finally: s.prendre = vrai
def test_une_source_partagee_demandee_une_fois():
    PAGES[JEU] = champs('siren', 'montant'); DEMANDES.clear(); r = s.controler({'a': [ods], 'b': [{**ods, 'nom': 'Autre nom', 'colonnes': ['siren']}]}, {}, J('2027-01-01')); assert len(DEMANDES) == 1 and r['a'][0]['etat'] == r['b'][0]['etat'] == 'vert', DEMANDES
def test_du_registre_au_bilan():
    import tempfile; d = pathlib.Path(tempfile.mkdtemp()); (d / 'o').mkdir(); reg = {'outils': [{'nom': 'Outil', 'sert': '', 'depot': 'o', 'etiquettes': [], 'pages': [], 'sources': [ods]}]}
    PAGES[JEU] = champs('siren', 'montant'); a = c.controler(reg, d, J('2027-01-01'), voyage=False); PAGES[JEU] = champs('siren'); b = c.controler(reg, d, J('2027-01-02'), voyage=False, avant=json.loads(json.dumps(a)))
    assert a['outils'][0]['etat'] == 'gris' and b['outils'][0]['etat'] == 'jaune', 'une source qui change ne met jamais l’outil au rouge'
    t = c.bilan(b); assert '🟡' in t and '0 sur 1' in t and 'introuvable : montant' in t and 'L’outil marche toujours' in t and '🔴' not in t, t
    assert c.signature(a) != c.signature(b) and c.controler(reg, d, J('2027-01-03'), voyage=False, reseau=False, avant=b)['outils'][0]['sources'] == b['outils'][0]['sources']
def test_silence_d_un_jour_ni_bon_ni_mauvais():
    import tempfile; d = pathlib.Path(tempfile.mkdtemp()); (d / 'o').mkdir(); reg = {'outils': [{'nom': 'Outil', 'sert': '', 'depot': 'o', 'etiquettes': [], 'pages': [], 'sources': [ods]}]}
    PAGES[JEU] = 503; a = c.controler(reg, d, J('2027-01-01'), voyage=False); t = c.bilan(a); assert a['outils'][0]['etat'] == 'gris' and '0 sur 1' in t and 'sans réponse aujourd’hui' in t and '🟡' not in t and '🔴' not in t, t
def test_la_page_s_ouvre_et_dit_juste():
    """La page publiée, dans un vrai navigateur : aucune erreur, chaque outil affiché, et les bons mots pour chaque cas."""
    from playwright.sync_api import sync_playwright
    x = lambda n, e, dit=None: {'nom': n, 'producteur': 'P', 'lien': 'https://exemple.fr/', 'etat': e, **({'dit': dit} if dit else {})}; o = lambda n, e, *S: {'nom': n, 'sert': 's', 'depot': n, 'site': '', 'problemes': [], 'modifie': '2027-01-01', 'etiquettes': [], 'pages': [], 'sources': list(S), 'etat': e}
    cas = [([o('A', 'gris', x('S1', 'vert'), x('S2', 'vert'))], '2 sources publiques vérifiées, toutes en forme', '2 sources, toutes en forme', False), ([o('A', 'gris', x('S1', 'vert'), x('S2', 'attente', 'n’a pas répondu'))], '1 source publique en forme sur 2, 1 n’a pas répondu', '1 sans réponse', False),
           ([o('A', 'jaune', x('S1', 'rouge', 'a changé de forme'), x('S2', 'vert'))], 'sur 2.', '1 à regarder', True), ([o('A', 'gris')], '', None, None)]
    with sync_playwright() as p:
        b = p.chromium.launch()
        for outils, tete, resume, ouvert in cas:
            g = b.new_page(); E = []; g.on('pageerror', lambda e: E.append(str(e))); g.set_content(c.page({'jour': '2027-01-02', 'outils': outils})); assert not E, E; assert g.locator('.outils>li').count() == len(outils) and tete in g.inner_text('#quand'), g.inner_text('header')
            assert (g.locator('.src').count() == 0) if resume is None else (resume in g.inner_text('.src summary') and g.evaluate("document.querySelector('.src').open") == ouvert), g.inner_text('.outils')
        vraie = b.new_page(); E = []; vraie.on('pageerror', lambda e: E.append(str(e))); vraie.set_content(c.page(json.loads((R / 'etat.json').read_text(encoding='utf-8')))); assert not E and vraie.locator('.outils>li').count() >= 10, E
        b.close()
def test_registre_bien_forme():
    S, depots = json.loads((R / 'sources.json').read_text(encoding='utf-8')), {o['depot'] for o in json.loads((R / 'outils.json').read_text(encoding='utf-8'))['outils']}; assert set(S) <= depots
    for d, L in S.items():
        assert len({x['nom'] for x in L}) == len(L), d
        for x in L: assert x['genre'] in ('ods', 'csv', 'datagouv', 'json') and x['nom'] and x['producteur'] and s.page(x).startswith('https://') and len(set(x['colonnes'])) == len(x['colonnes']) and (x['colonnes'] or x['genre'] == 'datagouv'), (d, x['nom'])
if __name__ == '__main__':
    ko = 0
    for n, f in sorted(globals().items()):
        if n.startswith('test_'):
            try: f(); print('ok  ', n)
            except Exception as x: ko += 1; print('RATÉ', n, repr(x)[:400])
    sys.exit(ko > 0)
