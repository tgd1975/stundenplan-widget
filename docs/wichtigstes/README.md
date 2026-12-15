# Das Wichtigste je Version

Für jede Version, die einen Text für Leser bekommt, liegt hier eine Datei mit der Version als Name:
`2.0.0.md` für eine stabile Version, `2.0.0-beta.17.md` für eine Vorabversion. Sie enthält ein
paar Sätze oder Punkte für Leser, nach den Regeln der Website (`docs/entwicklung/website.md`, „Für
wen“), ohne Überschrift. `tools/versionen.py` setzt sie in die Release-Notizen und auf die Seite
„Was ist neu“. Ohne Datei stehen dort nur die Commit-Texte nach `feat`, `fix` und `perf`. Es
schreibt sie, wer eine Vorabversion mit großen Neuerungen vorbereitet oder den Schritt zur stabilen
Version macht; sie muss vor dem Release auf `main` sein. Welche Nummer das nächste Release bekommt,
sagt `python3 tools/versionen.py plan`; ändert sie sich, wird die Datei umbenannt.
