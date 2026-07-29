---
name: research-report
user-invocable: true
description: Fasst die Ergebnisse der Tiefenrecherche in einem Markdown-Bericht zusammen, deckt alle Felder ab, überspringt unsichere Werte.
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

### Step 3: Python-Konvertierungsskript generieren
Im Verzeichnis `{topic}/` die Datei `generate_report.py` erzeugen. Anforderungen an das Skript:
- Alle JSON-Dateien aus output_dir lesen
- fields.yaml lesen, um die Feldstruktur zu erhalten
- Alle Feldwerte jedes JSON abdecken
- Felder überspringen, deren Wert [uncertain] enthält
- Felder überspringen, die im Array uncertain aufgeführt sind
- Markdown-Bericht erzeugen: Inhaltsverzeichnis (mit Ankerlinks + den vom Nutzer gewählten Übersichtsfeldern) + Detailinhalte (nach Feldkategorie)
- Speichern unter `{topic}/report.md`

**Anforderungen an das Inhaltsverzeichnis**:
- Muss jedes Item enthalten
- Pro Item anzeigen: Nummer, Name (Ankerlink), die vom Nutzer gewählten Übersichtsfelder
- Beispiel: `1. [GitHub Copilot](#github-copilot) - Stars: 10k | Score: 85%`

#### Technische Vorgaben für das Skript (verbindlich)

**1. Kompatibilität der JSON-Struktur**
Zwei JSON-Strukturen unterstützen:
- Flache Struktur: Felder direkt auf oberster Ebene `{"name": "xxx", "release_date": "xxx"}`
- Verschachtelte Struktur: Felder im Sub-Dict der Kategorie `{"basic_info": {"name": "xxx"}, "technical_features": {...}}`

Suchreihenfolge für Felder: oberste Ebene -> Key aus dem Kategorie-Mapping -> alle verschachtelten Dicts durchlaufen

**2. Mehrsprachiges Kategorie-Mapping**
Die Kategorienamen in fields.yaml und die JSON-Keys können beliebig kombiniert sein (DE-DE, DE-EN, EN-DE, EN-EN). Es muss ein bidirektionales Mapping aufgebaut werden:
```python
CATEGORY_MAPPING = {
    "Basisinfos": ["basic_info", "Basisinfos"],
    "Technische Merkmale": ["technical_features", "technical_characteristics", "Technische Merkmale"],
    "Leistungskennzahlen": ["performance_metrics", "performance", "Leistungskennzahlen"],
    "Bedeutung als Meilenstein": ["milestone_significance", "milestones", "Bedeutung als Meilenstein"],
    "Geschäftsinfos": ["business_info", "commercial_info", "Geschäftsinfos"],
    "Wettbewerb & Ökosystem": ["competition_ecosystem", "competition", "Wettbewerb & Ökosystem"],
    "Historie": ["history", "Historie"],
    "Marktpositionierung": ["market_positioning", "market", "Marktpositionierung"],
}
```

**3. Formatierung komplexer Werte**
- list of dicts (z. B. key_events, funding_history): jedes Dict als eine Zeile formatieren, Key/Value mit ` | ` trennen
- Normale list: kurze Listen mit Komma verbinden, lange Listen mit Zeilenumbrüchen darstellen
- Verschachteltes dict: rekursiv formatieren, mit Semikolon oder Zeilenumbruch darstellen
- Lange Textwerte (über 100 Zeichen): Zeilenumbruch `<br>` einfügen oder Blockquote-Format nutzen, um die Lesbarkeit zu erhöhen

**4. Zusätzliche Felder erfassen**
Felder erfassen, die im JSON vorhanden, aber nicht in fields.yaml definiert sind, und in die Kategorie "Weitere Infos" einsortieren. Dabei filtern:
- Interne Felder: `_source_file`, `uncertain`
- Top-Level-Keys der verschachtelten Struktur: `basic_info`, `technical_features` usw.
- Array `uncertain`: jeden Feldnamen in einer eigenen Zeile anzeigen, nicht in eine Zeile zusammenfassen

**5. Unsichere Werte überspringen**
Bedingungen zum Überspringen:
- Feldwert enthält die Zeichenfolge `[uncertain]`
- Feldname steht im Array `uncertain`
- Feldwert ist None oder ein leerer String

### Step 4: Skript ausführen
`python {topic}/generate_report.py` ausführen

## Ausgabe
- `{topic}/generate_report.py` - Konvertierungsskript
- `{topic}/report.md` - Zusammenfassender Bericht
