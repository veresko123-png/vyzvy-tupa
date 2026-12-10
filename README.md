# Výzvy pre obec Tupá

Stránka s otvorenými výzvami, o ktoré môže obec žiadať. Obnovuje sa raz denne.

## Spustenie na počítači

```powershell
python -m vyzvy
```

Výsledok je v `site/index.html`.

## Eurofondy sa obnovujú z počítača

Server ITMS21+ neprijíma spojenia z GitHubu. Aspoň raz za tri dni preto treba spustiť:

```powershell
powershell -ExecutionPolicy Bypass -File D:\AI\Grant\obnovit.ps1
```

Na tomto počítači to robí úloha Windows `Vyzvy Tupa - obnova` denne o 9:00 (po zapnutí ju dobehne). Záznam posledného behu je v `obnovit.log`.

Ostatné zdroje obnovuje GitHub sám každý deň.

## Hodnotenie cez Claude

Nové výzvy hodnotí `claude` z príkazového riadka pri behu `obnovit.ps1`. Musí byť prihlásený (`claude auth login`). Kým nie je, nové výzvy sú v časti „Zatiaľ neposúdené“.

## Nasadenie na GitHub

1. Vytvorte verejný repozitár a nahrajte doň tento priečinok (bez `site/`).
2. V repozitári: Settings → Pages → Source: **GitHub Actions**.
3. Actions → Monitor výziev → Run workflow.

Adresu stránky ukáže dokončený beh. Skript potom beží denne sám.

## Obmedzenia

- Sledované zdroje: ITMS21+, Environmentálny fond, Ministerstvo financií (§ 2), Nitriansky samosprávny kraj, MIRRI, Ministerstvo vnútra, Ministerstvo kultúry, Fond na podporu umenia.
- Nesledované (nedajú sa spoľahlivo čítať): Fond na podporu športu, Plán obnovy, Úrad vlády, nadácie.
- Pri výzvach mimo eurofondov a ministerstva sa termín overuje na stránke výzvy.
- GitHub vypne denné spúšťanie po 60 dňoch bez aktivity v repozitári; zapne sa znova v Actions.
