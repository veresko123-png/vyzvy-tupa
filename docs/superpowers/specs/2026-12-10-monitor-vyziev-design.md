# Monitor výziev pre obec Tupá – návrh

Dátum: 2026-12-10. Stav: schválený (zmena na stránku namiesto e-mailu schválená v ten istý deň).

## Zámer

Obec Tupá (okres Levice, Nitriansky kraj, približne 560 obyvateľov) sa chce uchádzať o všetky dostupné výzvy a neplatiť za službu na ich sledovanie. Skript raz denne skontroluje verejné zdroje a obnoví webovú stránku, ktorú vidí každý, kto má odkaz.

## Ciele

- Zobraziť každú otvorenú výzvu, o ktorú môže obec žiadať, každú iba raz.
- Nové výzvy týždeň označiť „NOVÉ“, po termíne ich odstrániť.
- Beží bez zapnutého počítača a bez poplatkov.

## Čo nerobíme

E-maily (dajú sa doplniť neskôr), AI vyhodnocovanie, prihlasovanie, databázu.

## Prístupy

E-mail (správy sa môžu stratiť, treba schránku a heslo), **stránka (vybraná)**, stránka s e-mailom (viac nastavovania). Stránka sama neupozorní; niekto sa na ňu musí pozerať.

## Riešenie

- Python bez externých knižníc, denne cez GitHub Actions, zverejnenie na GitHub Pages. Repozitár je pri bezplatnom pláne verejný; tajomstvá neobsahuje.
- Stránka má `noindex`. Odkaz nie je zabezpečený.
- `state.json`: dátum prvého videnia výzvy, posledné úspešne načítané výzvy každého zdroja, počítadlo porúch.
- Poškodený `state.json` zastaví beh.
- Ak zdroj zlyhá, zostanú jeho posledné výzvy; po 3 dňoch porúch sa na stránke zobrazí upozornenie.

## Zdroje (1. etapa)

- ITMS21+ API: neukončené výzvy, medzi žiadateľmi obec, miesto realizácie zahŕňa Nitriansky kraj. Chýbajúci údaj výzvu nevylučuje.
- Environmentálny fond a Nitriansky samosprávny kraj: odkazy na výzvy zo zoznamov; termín treba overiť na ich stránke.
- Ministerstvo financií: § 2 Dotácia na individuálne potreby obcí (§ 1 je pre obce vylúčený).

2. etapa: MIRRI, Úrad vlády, fondy na šport a umenie, ministerstvá vnútra a práce, Plán obnovy, nadácie.
