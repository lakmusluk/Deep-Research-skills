---
name: research
user-invocable: true
allowed-tools: Read, Write, Glob, WebSearch, Task, AskUserQuestion
description: Erzeugt ein Recherche-Outline mit mehreren Items und einen Feldkontrakt für die spätere Tiefenrecherche in Batches. Nutze es, wenn viele Items anhand derselben Felder verglichen werden sollen - Literaturüberblick, Benchmark-Auswertung, Technologieauswahl, Wettbewerbsvergleich - und nicht, um eine einzelne Frage zu beantworten.
---

# Research Skill - Vorrecherche

## Auslöser
`/research <topic>`

## Ablauf

### Step 1: Erstes Framework aus Modellwissen generieren
Basierend auf dem Topic mit dem vorhandenen Modellwissen generieren:
- Liste der wichtigsten Rechercheobjekte/Items in diesem Themenfeld
- Vorgeschlagenes Framework der Recherchefelder

{step1_output} ausgeben, mit AskUserQuestion bestätigen lassen:
- Müssen Items ergänzt oder entfernt werden?
- Erfüllt das Feld-Framework die Anforderungen?

### Step 2: Ergänzung per Web-Suche
Mit AskUserQuestion den Zeitraum erfragen (z. B. letzte 6 Monate, seit 2024, unbegrenzt).

**Parameter ermitteln**:
- `{topic}`: Vom Nutzer angegebenes Recherchethema
- `{YYYY-MM-DD}`: Aktuelles Datum
- `{step1_output}`: Vollständige Ausgabe aus Step 1
- `{time_range}`: Vom Nutzer angegebener Zeitraum

**Harte Vorgabe**: Der folgende Prompt muss exakt wiedergegeben werden, es dürfen nur die Variablen in {xxx} ersetzt werden. Struktur und Wortwahl nicht ändern.

1 web-search-agent starten (im Hintergrund), **Prompt-Template**:
```text
## Aufgabe
Recherchethema: {topic}
Aktuelles Datum: {YYYY-MM-DD}

Ergänze auf Basis des folgenden ersten Frameworks die neuesten Items und empfohlene Recherchefelder.

## Vorhandenes Framework
{step1_output}

## Ziele
1. Prüfen, ob in den vorhandenen Items wichtige Objekte fehlen
2. Items um die fehlenden Objekte ergänzen
3. Weiter nach Items zu {topic} innerhalb von {time_range} suchen und ergänzen
4. Neue Felder ergänzen

## Anforderungen an die Ausgabe
Strukturierte Ergebnisse direkt zurückgeben (keine Dateien schreiben):

### Ergänzte Items
- item_name: Kurze Begründung (warum es aufgenommen werden sollte)
...

### Empfohlene zusätzliche Felder
- field_name: Feldbeschreibung (warum diese Dimension nötig ist)
...

### Quellen
- [Quelle1](url1)
- [Quelle2](url2)
```

Die Variablen in {xxx} durch die ermittelten Werte ersetzen und den restlichen Text wörtlich übernehmen - nicht umformulieren.

### Step 3: Nutzer nach vorhandenen Feldern fragen
Mit AskUserQuestion fragen, ob der Nutzer eine bereits definierte Felddatei hat. Falls ja, lesen und zusammenführen.

### Step 4: Outline generieren (getrennte Dateien)
{step1_output}, {step2_output} und die vorhandenen Felder des Nutzers zusammenführen, zwei Dateien erzeugen:

**outline.yaml** (Items + Konfiguration):
- topic: Recherchethema
- time_range: der in Step 2 bestätigte Zeitraum, wörtlich (z. B. `letzte 6 Monate`,
  `seit 2024`, `unbegrenzt`). `/research-deep` liest ihn hier - ein Zeitraum, der nur in
  diesem Gespräch steht, bestimmt allein, welche Items gefunden werden, nie wie sie
  recherchiert werden
- items: Liste der Rechercheobjekte
- execution:
  - batch_size: Anzahl paralleler Agents (mit AskUserQuestion bestätigen)
  - items_per_agent: Items pro Agent (mit AskUserQuestion bestätigen)
  - output_dir: Ausgabeverzeichnis der Ergebnisse (Standard: ./results)

**fields.yaml** (Felddefinitionen) - ein Top-Level-Key pro Feldkategorie, jeder mit seiner
eigenen Feldliste. Genau diese Form lesen `validate_json.py` und `generate_report.py`:

```yaml
id_mapping:
  - name: item_id
    description: Stabile Kennung des Items
    detail_level: knapp
  - name: canonical_name
    description: Offizieller Produktname
    detail_level: knapp
    required: false
```

- Jedes definierte Feld ist Pflicht, sofern es nicht `required: false` trägt
- Stufen von detail_level: minimal -> knapp -> detailliert

### Step 5: Ausgeben und bestätigen
- Verzeichnis erstellen: `./{topic_slug}/`
- Speichern: `outline.yaml` und `fields.yaml`
- Dem Nutzer zur Bestätigung anzeigen

## Ausgabepfad
```
{aktuelles Arbeitsverzeichnis}/{topic_slug}/
  ├── outline.yaml    # Items-Liste + execution-Konfiguration
  └── fields.yaml     # Felddefinitionen
```

## Folgebefehle
- `/research-add` - Items oder Felder ergänzen
- `/research-deep` - Tiefenrecherche starten
