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
- Die access_blocked-Arrays aller JSONs vereinigen und die Einträge nach Arbeit
  gruppieren, nicht nach url: dieselbe DOI oder derselbe Verlagsdatensatz über einen
  Mirror-Host ist eine Arbeit mit mehreren urls, und viermal gelistet liest sich das wie
  vier unzugängliche Quellen. Vor den Item-Details einen Abschnitt "Blockierte Quellen"
  erzeugen: nach reason gruppiert, je Arbeit mit allen urls, what_was_visible, den
  betroffenen Items und Feldern sowie der stattdessen gelesenen Kopie, falls read_instead
  gesetzt ist. Ist die Vereinigung leer, "Keine blockierten Quellen - jede als relevant
  erkannte Quelle war vollständig lesbar" ausgeben. Eine Zeile ergänzen, dass die Liste
  auf Selbstauskunft beruht: ein Agent, der nicht bemerkt hat, dass er nur ein Abstract
  gelesen hat, taucht hier nicht auf
- Jedes Feld, das in fields_affected eines access_blocked-Eintrags genannt ist, an der
  Stelle seines Werts mit einer kurzen Notiz versehen: reason, was sichtbar war und
  woher der Wert tatsächlich stammt - read_instead, wenn der Agent eine andere Kopie der
  Arbeit genutzt hat, resolved_from, wenn der Nutzer eine bereitgestellt hat, sonst die
  blockierte url selbst. Der Abschnitt und diese Notizen werden von den folgenden
  uncertain-Regeln nie übersprungen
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

Suchreihenfolge für Felder: oberste Ebene -> Key der Kategoriegruppe -> alle verschachtelten Dicts durchlaufen

**2. Kategorien zur Laufzeit auflösen (kein hartcodiertes Mapping)**
Niemals eine Mapping-Tabelle für Kategorien hartcodieren. Die Gruppennamen unterscheiden sich je Thema (z. B. `id_mapping`, `yocto_correctness`, `cicd`); eine feste Tabelle verwirft stillschweigend jedes Feld, das unter einem ihr unbekannten Namen verschachtelt ist. Zur Laufzeit ableiten, gleiche Regel wie in `validate_json.py`:
```python
# Kategorienamen und ihre Felder kommen aus fields.yaml, nie aus einer literalen Tabelle.
all_fields = {field["name"] for category in categories for field in category["fields"]}

def is_category_group(key, value):
    """Ein dict-Wert ist eine Kategoriegruppe, sofern sein Key kein definiertes Feld ist."""
    return isinstance(value, dict) and key not in all_fields
```
Kategorienamen aus fields.yaml gegen die JSON-Keys ohne Beachtung von Groß-/Kleinschreibung sowie von Leerzeichen und Unterstrichen abgleichen, damit ein übersetztes Kategorie-Label seinen snake_case-JSON-Key findet.

**3. Formatierung komplexer Werte**
- list of dicts (z. B. key_events, funding_history): jedes Dict als eine Zeile formatieren, Key/Value mit ` | ` trennen
- Normale list: kurze Listen mit Komma verbinden, lange Listen mit Zeilenumbrüchen darstellen
- Verschachteltes dict: rekursiv formatieren, mit Semikolon oder Zeilenumbruch darstellen
- Lange Textwerte (über 100 Zeichen): Zeilenumbruch `<br>` einfügen oder Blockquote-Format nutzen, um die Lesbarkeit zu erhöhen

**4. Zusätzliche Felder erfassen**
Felder erfassen, die im JSON vorhanden, aber nicht in fields.yaml definiert sind, und in die Kategorie "Weitere Infos" einsortieren. Dabei filtern:
- Interne Felder: `_source_file`, `uncertain`, `access_blocked`
- Top-Level-Keys der verschachtelten Struktur: die aus fields.yaml gelesenen Namen der Kategoriegruppen, wie sie in diesem Thema auch heißen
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
