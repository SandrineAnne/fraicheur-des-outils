"""Essais du contrôle, avec des outils inventés. Usage : python3 tests/test_controler.py"""
import datetime as dt, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent)); import controler as c
J = dt.date.fromisoformat
def outil(**f):
    d = pathlib.Path(tempfile.mkdtemp())
    for n, t in f.items(): (d / n.replace('_', '.')).write_text(t, encoding='utf-8')
    return d
def et(**k): return {'id': 'x', 'nom': 'X', 'nature': 'droit', 'pourquoi': '', 'lien': '', **k}
def test_dates_lues():
    assert c.lire_date('2027-12-31') == J('2027-12-31') and c.lire_date('1er janvier 2027') == J('2027-01-01') and c.lire_date('22 décembre 2026') == J('2026-12-22') and c.lire_date('2026') == J('2026-12-31') and c.lire_date('29 février 2028') == J('2028-02-29')
def test_bornes():
    d = outil(a_html='valable : 2027-03-31'); e = et(limite={'fichier': 'a.html', 'motif': r'valable : (\S+)'})
    assert [c.juger(e, d, J(j))['etat'] for j in ('2026-12-31', '2027-01-01', '2027-03-31', '2027-04-01')] == ['vert', 'jaune', 'jaune', 'rouge']
def test_delai_court_alerte_courte():
    d = outil(a_html='le 2026-12-22'); e = et(date={'fichier': 'a.html', 'motif': r'le (\S+)'}, delai=10)
    assert [c.juger(e, d, J(j))['etat'] for j in ('2026-12-22', '2026-12-30', '2027-01-01', '2027-01-02')] == ['vert', 'jaune', 'jaune', 'rouge']
def test_date_introuvable_ou_contradictoire_jamais_devinee():
    d = outil(a_html='rien', b_html='le 2026-01-01 puis le 2026-02-01'); m = r'le (\d{4}-\d\d-\d\d)'
    for f, mot in (('a.html', 'introuvable'), ('b.html', 'plusieurs dates'), ('absent.html', 'absent')):
        r = c.juger(et(limite={'fichier': f, 'motif': m}), d, J('2026-01-01')); assert r['etat'] == 'rouge' and mot in r['anomalie'] and 'limite' not in r, r
def test_deux_endroits_qui_se_contredisent():
    d = outil(a_html='A 2026-12-22 B 21 décembre 2026'); r = c.juger(et(date={'fichier': 'a.html', 'motif': r'A (\S+)'}, delai=10, memes=[{'fichier': 'a.html', 'motif': r'B (\d+ \w+ \d{4})'}]), d, J('2026-12-22')); assert 'contredisent' in r['anomalie']
def test_la_plus_ancienne_des_sources():
    d = outil(e_json=json.dumps({'sources': {'a': {'maj': '2026-12-22'}, 'b': {'maj': '2026-12-01'}}})); assert c.trouver(d, {'fichier': 'e.json', 'json': 'sources.*.maj'}) == J('2026-12-01')
PAGE = '<!doctype html><meta charset=utf-8><body><p id=p>Outil</p><script>if(new Date()>new Date("2027-02-01")&&%s)document.getElementById("p").textContent="données périmées";if(new Date()>new Date("2027-06-01")&&%s)inconnu()</script>'
def voyage(previent, casse):
    d = outil(a_html=PAGE % (previent, casse)); e = [{'id': 'x', 'limite': '2027-02-10'}]; return c.voyager({'dossier': '.', 'pages': [{'page': 'a.html', 'avertit': {'etiquette': 'x', 'motif': 'périmées'}}]}, d, e, J('2026-12-22'))[0]['passages']
def test_voyage_outil_sage(): p = voyage('true', 'false'); assert not any(x['muet'] or x['erreurs'] for x in p) and [x['prevenu'] for x in p] == [False, True, True, True, True], p
def test_voyage_outil_muet(): p = voyage('false', 'false'); assert [x['muet'] for x in p] == [False, True, True, True, True], p
def test_voyage_outil_qui_casse(): p = voyage('true', 'true'); assert [bool(x['erreurs']) for x in p] == [False, False, True, True, True], p
def test_registre_bien_forme():
    r = json.loads((c.R / 'outils.json').read_text(encoding='utf-8'))
    for o in r['outils']:
        ids = [e['id'] for e in o['etiquettes']]; assert len(ids) == len(set(ids))
        for e in o['etiquettes']: assert e['nature'] in c.BIENTOT and ('limite' in e) != ('date' in e and 'delai' in e) and e['lien'].startswith('https://') and e['pourquoi'], (o['nom'], e['id'])
        for p in o['pages']: assert 'avertit' not in p or p['avertit']['etiquette'] in ids, o['nom']
if __name__ == '__main__':
    ko = 0
    for n, f in sorted(globals().items()):
        if n.startswith('test_'):
            try: f(); print('ok  ', n)
            except Exception as x: ko += 1; print('RATÉ', n, repr(x)[:300])
    sys.exit(ko > 0)
