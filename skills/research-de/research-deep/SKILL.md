---
name: research-deep
user-invocable: true
description: Liest das Recherche-Outline und startet für jedes Item einen eigenen Agent zur Tiefenrecherche. Task Output deaktiviert.
allowed-tools: Bash, Read, Write, Glob, WebSearch, Task
---

# Research Deep - Tiefenrecherche

## Auslöser
`/research-deep`

## Ablauf

### Step 1: Outline automatisch finden
Im aktuellen Arbeitsverzeichnis nach `*/outline.yaml` suchen, Items-Liste und execution-Konfiguration (inkl. items_per_agent) lesen.

### Step 2: Wiederaufnahme prüfen
- Bereits fertige JSON-Dateien in output_dir prüfen
- Abgeschlossene Items überspringen

### Step 3: Batch-Ausführung
- Nach batch_size in Batches aufteilen (vor dem nächsten Batch ist die Zustimmung des Nutzers erforderlich)
- Jeder Agent bearbeitet items_per_agent Items
- web-search-agent starten (parallel im Hintergrund, Task Output deaktiviert)

**Parameter ermitteln**:
- `{topic}`: Feld topic aus outline.yaml
- `{item_name}`: Feld name des Items
- `{item_related_info}`: Vollständiger YAML-Inhalt des Items (name + category + description usw.)
- `{output_dir}`: execution.output_dir aus outline.yaml (Standard: ./results)
- `{fields_path}`: Absoluter Pfad zu {topic}/fields.yaml
- `{output_path}`: Absoluter Pfad zu {output_dir}/{item_name_slug}.json (item_name slugifizieren: Leerzeichen durch _ ersetzen, Sonderzeichen entfernen)

**Harte Vorgabe**: Der folgende Prompt muss exakt wiedergegeben werden, es dürfen nur die Variablen in {xxx} ersetzt werden. Struktur und Wortwahl nicht ändern.

**Prompt-Template**:
```python
prompt = f"""## Aufgabe
Recherchiere {item_related_info} und schreibe strukturiertes JSON nach {output_path}

## Felddefinitionen
{fields_path} lesen, um alle Felddefinitionen zu erhalten

## Anforderungen an die Ausgabe
1. JSON gemäß den in fields.yaml definierten Feldern ausgeben
2. Unsichere Feldwerte mit [uncertain] markieren
3. Am Ende des JSON ein Array uncertain ergänzen, das alle unsicheren Feldnamen auflistet
4. Alle Feldwerte müssen auf Deutsch ausgegeben werden (die Recherche selbst darf auf Englisch erfolgen, die endgültigen JSON-Werte sind aber deutsch)

## Ausgabepfad
{output_path}

## Validierung
Nach der JSON-Ausgabe das Validierungsskript ausführen, um die vollständige Feldabdeckung sicherzustellen:
python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {output_path}
Die Aufgabe gilt erst als erledigt, wenn die Validierung erfolgreich ist.
"""
```

**One-shot-Beispiel** (angenommen, recherchiert wird GitHub Copilot):
```
## Aufgabe
Recherchiere name: GitHub Copilot
category: Internationales Produkt
description: Von Microsoft/GitHub entwickelt, erster verbreiteter AI-Coding-Assistent, Marktanteil ca. 40 % und schreibe strukturiertes JSON nach {project_dir}/results/GitHub_Copilot.json

## Felddefinitionen
{project_dir}/fields.yaml lesen, um alle Felddefinitionen zu erhalten

## Anforderungen an die Ausgabe
1. JSON gemäß den in fields.yaml definierten Feldern ausgeben
2. Unsichere Feldwerte mit [uncertain] markieren
3. Am Ende des JSON ein Array uncertain ergänzen, das alle unsicheren Feldnamen auflistet
4. Alle Feldwerte müssen auf Deutsch ausgegeben werden (die Recherche selbst darf auf Englisch erfolgen, die endgültigen JSON-Werte sind aber deutsch)

## Ausgabepfad
{project_dir}/results/GitHub_Copilot.json

## Validierung
Nach der JSON-Ausgabe das Validierungsskript ausführen, um die vollständige Feldabdeckung sicherzustellen:
python ~/.claude/skills/research/validate_json.py -f {project_dir}/fields.yaml -j {project_dir}/results/GitHub_Copilot.json
Die Aufgabe gilt erst als erledigt, wenn die Validierung erfolgreich ist.
```

### Step 4: Warten und überwachen
- Auf den Abschluss des aktuellen Batches warten
- Nächsten Batch starten
- Fortschritt anzeigen

### Step 5: Abschlussbericht
Nach Abschluss aller Batches ausgeben:
- Anzahl abgeschlossener Items
- Fehlgeschlagene / als unsicher markierte Items
- Ausgabeverzeichnis

## Agent-Konfiguration
- Ausführung im Hintergrund: Ja
- Task Output: Deaktiviert (der Agent hat bei Abschluss eine definierte Ausgabedatei)
- Wiederaufnahme: Ja
