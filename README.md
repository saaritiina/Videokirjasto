# Videokirjasto
Videokirjasto on Pythonilla, Flaskillä ja SQLite-tietokannalla toteutettu verkkosovellus. Kirjautuneet käyttäjät voivat lisätä verkkosivulinkkejä, antaa niille otsikoita ja luokituksia sekä kommentoida linkkejä. Linkin omistaja voi muokata ja poistaa omia linkkejään. Etusivulla voi hakea linkkejä, ja tulokset näytetään sivutettuina. Käyttäjäsivulla näytetään käyttäjän lisäämiä linkkejä ja toimintatilastoja.

(Sovellus on toteutettu "Tietokannat ja web-ohjelmointi" -opintojaksolla itsenäisenä kurssityönä.)

## Ohjeet käyttöönottoa varten:

Tarvitset Pythonin, Flaskin ja SQLite-komentorivityökalun. Kloonaa repositorio ja suorita komennot projektin juuressa.

Luo ja aktivoi virtuaaliympäristö sekä asenna Flask:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install flask
```

Luo tietokanta skeemasta **vain uutta, tyhjää tietokantaa varten**:

```bash
sqlite3 database.db < schema.sql
```

Käynnistä kehityspalvelin:

```bash
flask run
```
Avaa selaimessa Flaskin ilmoittama paikallinen osoite. Pysäytä kehityspalvelin terminaalissa näppäinyhdistelmällä `Ctrl+C`.

## Sovelluksen testaaminen

1. Rekisteröidy ja kirjaudu sisään.
2. Lisää linkki otsikolla ja `http://`- tai `https://`-osoitteella. Lisää halutessasi luokkia.
3. Hae linkkejä etusivun hakukentällä. Yhdellä sivulla näytetään enintään 20 tulosta; kokeile myös useammalle sivulle ulottuvaa hakua.
4. Avaa linkin oma sivu ja lisää kommentti.
5. Muokkaa ja poista omaa linkkiäsi sekä poista oma kommenttisi.
6. Rekisteröi toinen käyttäjä ja varmista, ettei hän voi muokata tai poistaa ensimmäisen käyttäjän linkkiä.
7. Testaa virheellisiä lomakesyötteitä sekä CSRF-suojausta kehittäjätyökaluilla. POST-pyynnön ilman oikeaa CSRF-tokenia pitää hylkääntyä.

## Suorituskykytesti suurilla tietomäärillä

Testidata luodaan `seed.py`-skriptillä. Skripti lisää `LINK_COUNT`-arvon mukaisen määrän synteettisiä linkkejä käyttäjälle `load_test_user`. Nykyisessä skriptissä määrä on 100 000.

Suorita testidata-skripti projektin juuressa virtuaaliympäristön ollessa aktiivinen:

```bash
python seed.py
```
### Mittaustulokset

- Testidata: 100 000 synteettistä videolinkkiä (`seed.py`)
- Testattu sivu tai kysely: http://127.0.0.1:5000/?query=&page=1
- Mittausmenetelmä ja toistojen määrä: Kehittäjätyökalun Network tietojen kautta sivun päivitykseen jälkeen kulunut latausaika. Välimuisti kytketty pois käytöstä ja mittaus toistettu 5 kertaa.
- Ilman indeksiä: keskiarvo 30 ms
- Indeksin kanssa: keskiarvo 35 ms

Koska indeksin lähtökohtaisesti tulisi nopeuttaa tietyn käyttäjän videioiden hakua, on ymmärrettävää, ettei listauksen ensimmäisen sivun lataus nopeudu indeksillä. Käyttäjäkohtaisten videoiden latauksen nopeuteen vaikutti nopeuttamalla hakuaikaa.

© 2026 Tiina Saari. Kaikki oikeudet pidätetään. Koodi on julkaistu ainoastaan tarkastelua varten.
