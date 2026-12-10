# Výzvy pre obec Tupá

Stránka s otvorenými výzvami, o ktoré môže obec žiadať. Obnovuje sa raz denne.

## Spustenie na počítači

```powershell
python -m vyzvy
```

Výsledok je v `site/index.html`.

## Nasadenie na GitHub

1. Vytvorte verejný repozitár a nahrajte doň tento priečinok (bez `site/` a `state.json`).
2. V repozitári: Settings → Pages → Source: **GitHub Actions**.
3. Actions → Monitor výziev → Run workflow.

Adresu stránky ukáže dokončený beh. Skript potom beží denne sám.

## Obmedzenia

- Sledované zdroje: ITMS21+, Environmentálny fond, Ministerstvo financií (§ 2), Nitriansky samosprávny kraj.
- Pri výzvach mimo eurofondov a ministerstva sa termín overuje na stránke výzvy.
- GitHub vypne denné spúšťanie po 60 dňoch bez aktivity v repozitári; zapne sa znova v Actions.
