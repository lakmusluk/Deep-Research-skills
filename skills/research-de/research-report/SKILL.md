---
name: research-report
user-invocable: true
description: Rendert die Ergebnis-JSONs der Tiefenrecherche in einen Markdown-Bericht, deckt jedes definierte Feld ab und lässt unsichere Werte aus. Setzt die Ergebnis-JSONs voraus, die /research-deep schreibt.
allowed-tools: Read, Write, Glob, Bash, AskUserQuestion
---

# Research Report - Zusammenfassender Bericht

## Auslöser
`/research-report`

## Ablauf

### Step 1: Ergebnisverzeichnis finden
Im aktuellen Arbeitsverzeichnis nach `*/outline.yaml` suchen, topic und output_dir-Konfiguration lesen.

### Step 2: Optionale Übersichtsfelder scannen
Alle JSON-Ergebnisse lesen und Felder extrahieren, die sich für das Inhaltsverzeichnis eignen (numerisch, kurze Kennzahlen), z. B.:
- github_stars
- google_scholar_cites
- swe_bench_score
- user_scale
- valuation
- release_date

Mit AskUserQuestion den Nutzer fragen:
- Welche Felder sollen im Inhaltsverzeichnis zusätzlich zum Item-Namen erscheinen?
- Dynamische Optionsliste anbieten (auf Basis der tatsächlich im JSON vorhandenen Felder)

### Step 3: Bericht erzeugen
Den mitgelieferten Generator ausführen:

```
python ~/.claude/skills/research/generate_report.py \
  -f {topic}/fields.yaml -r {output_dir} -o {topic}/report.md \
  --toc-fields {selected_fields}
```

- `{selected_fields}`: die Auswahl aus Step 2, mit Komma getrennt
- Er liest die Feldstruktur über denselben Parser wie `validate_json.py`, versteht flache
  und nach Kategorien verschachtelte Ergebnis-JSONs, überspringt unsichere und leere
  Werte, erzeugt den Abschnitt zu blockierten Quellen vor den Item-Details und notiert an
  jedem betroffenen Feld, woher sein Wert tatsächlich stammt
- Der Bericht wird bei jedem Lauf neu aus den JSONs gebaut; ein erneuter Lauf nach
  `/research-fill-blocked` übernimmt damit die reparierten Werte

Melden, was das Skript ausgegeben hat. Ein Exit-Code ungleich 0 heißt, dass kein
Ergebnis-JSON gefunden wurde - dann output_dir gegen `execution.output_dir` in
outline.yaml prüfen.

## Ausgabe
- `{topic}/report.md` - Zusammenfassender Bericht
