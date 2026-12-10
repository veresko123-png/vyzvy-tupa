# Eurofondy sa dajú načítať len zo Slovenska, GitHub ich server blokuje.
Set-Location $PSScriptRoot
git pull --quiet --rebase
if ($LASTEXITCODE) { exit 1 }
python -m vyzvy --triage
if ($LASTEXITCODE) { exit 1 }
git add state.json
git diff --cached --quiet
if ($LASTEXITCODE) {
    git commit --quiet -m "stav vyziev z pocitaca"
    git push --quiet
    if ($LASTEXITCODE) { exit 1 }
}
gh workflow run monitor.yml
