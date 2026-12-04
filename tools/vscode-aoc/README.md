# Advent of Code — barre latérale VS Code

Extension locale (JS brut, sans build) qui pilote `<année>/fetch.py` et `day_N/code.py`.

Installation / mise à jour :

    cd tools/vscode-aoc && npx @vscode/vsce package --allow-missing-repository -o aoc.vsix && code --install-extension aoc.vsix

puis « Developer: Reload Window ».

Le panneau n'apparaît que si `"aoc.enabled": true` (dans `.vscode/settings.json` de ce dépôt) :
dans les autres projets, l'étoile disparaît de la barre d'activité.
