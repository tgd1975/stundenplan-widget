"""MkDocs-Hooks: was auf mehreren Seiten gleich steht, kommt aus einer Quelle (mkdocs.yml, „hooks“)."""
import posixpath

# Seite, Titel, ein Satz – für die Karten auf der Startseite und im Überblick
WIDGETS = [
    ("stundenplan", "Stundenplan", "Dein Schultag mit Entfall, Vertretung und Raumänderungen."),
    ("hausuebungen", "Hausübungen", "Was offen ist und bis wann."),
    ("tests", "Tests", "Die nächsten Tests und Schularbeiten."),
    ("klassenbuch", "Klassenbuch", "Abwesenheiten, Verspätungen und Einträge."),
    ("sammelwidget", "Sammelwidget", "Stundenplan, Hausübungen, Tests und Klassenbuch an einem Platz."),
    ("uebersicht", "Übersicht", "Nur das, worum du dich kümmern solltest."),
]
MARKE = "<!-- widget-karten -->"


def karten(seite: str) -> str:
    """Die sechs Karten, mit Pfaden relativ zur Seite `seite` (Quelldatei unter docs/)."""
    ordner = posixpath.dirname(seite) or "."
    pfad = lambda ziel: posixpath.relpath(ziel, ordner)
    zeilen = ['<div class="grid cards sw-karten" markdown>', ""]
    for name, titel, satz in WIDGETS:
        ziel = pfad(f"widgets/{name}.md")
        bilder = " ".join(
            f"![](" + pfad(f"assets/bilder/android-{name}-standard-{modus}.png") + f"#only-{thema})"
            for modus, thema in (("hell", "light"), ("dunkel", "dark")))
        zeilen += [f"- [{bilder}]({ziel})", "", f"    **[{titel}]({ziel})**: {satz}", ""]
    return "\n".join(zeilen + ["</div>"])


def on_page_markdown(markdown, *, page, **kwargs):
    return markdown.replace(MARKE, karten(page.file.src_uri))
