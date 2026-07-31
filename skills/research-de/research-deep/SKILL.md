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
- Liegt in output_dir noch kein JSON, direkt zu Step 3
- Sonst validieren, was schon dort liegt:
  `python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {output_dir}/*.json`
- Items überspringen, deren Datei bestanden hat. Jedes Item neu einreihen, dessen Datei
  fehlgeschlagen ist oder fehlt - eine vorhandene Datei ist keine vollständige Datei, und
  ein Agent, der beim Schreiben abgebrochen ist, hinterlässt genau so eine; wer nur auf
  Existenz prüft, lässt sie für immer defekt liegen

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
4. Am Ende des JSON ein Array access_blocked ergänzen. Für jede Quelle, die du als
   relevant erkannt, aber nicht vollständig lesen konntest, einen Eintrag ergänzen:
   {"url": "...",
    "reason": "paywall | 403 | robots | login_required | fetch_failed | pdf_unreadable | rate_limited | geo_blocked | js_required, oder eine kurze Beschreibung, falls nichts davon passt",
    "what_was_visible": "nothing | title_only | abstract_only | partial",
    "fields_affected": ["field_name", ...],
    "read_instead": "url oder Pfad der Kopie, die du tatsächlich gelesen hast, weglassen wenn es keine gab"}
   Beruht ein Feldwert nur auf Abstract, Zusammenfassung, Zitation oder Sekundär-
   berichterstattung einer Quelle, die du nicht vollständig lesen konntest, dann das Feld
   in fields_affected auflisten - auch wenn du dir beim Wert sicher bist.
   Hast du diese Felder aus einer anderen Kopie derselben Arbeit festgestellt - Preprint,
   Mirror, vom Autor bereitgestelltes PDF -, dann diese Kopie in read_instead benennen,
   damit festgehalten ist, auf welchem Text der Wert wirklich beruht.
   Wenn nichts blockiert war, ein leeres Array ausgeben.
5. Alle Feldwerte müssen auf Deutsch ausgegeben werden (die Recherche selbst darf auf Englisch erfolgen, die endgültigen JSON-Werte sind aber deutsch)

## Ausgabepfad
{output_path}

## Validierung
Nach der JSON-Ausgabe das Validierungsskript ausführen, um die vollständige Feldabdeckung sicherzustellen:
python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {output_path}
Die Aufgabe gilt erst als erledigt, wenn die Validierung erfolgreich ist.
"""
```

Die Variablen in {xxx} durch die ermittelten Werte ersetzen und den restlichen Text wörtlich übernehmen - nicht umformulieren.

### Step 4: Warten und überwachen
- Auf den Abschluss des aktuellen Batches warten
- Den Batch selbst nachvalidieren, statt den Abschlussmeldungen der Agents zu glauben:
  `python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {output_dir}/*.json`
  Der Aufruf endet mit einem Fehlercode, wenn einer Datei ein Pflichtfeld fehlt, das
  Array uncertain oder access_blocked fehlt, oder die Datei gar nicht geschrieben wurde.
  Melden, was fehlgeschlagen ist, und es vor dem nächsten Batch beheben lassen - dass ein
  Agent Erfolg meldet, ist kein Beleg dafür, dass die Datei auf der Platte vollständig ist.
- Das Array access_blocked jeder vom Batch geschriebenen JSON-Datei lesen. Vorhandene
  Einträge nach reason gruppiert auflisten, jeweils mit url, what_was_visible,
  fields_affected und read_instead falls gesetzt, bevor die Freigabe für den nächsten
  Batch erfragt wird. In einer Zeile
  festhalten, wenn der Batch nichts blockiert hat. Nicht darauf warten, dass der Nutzer
  etwas bereitstellt - das ist ein Bericht, kein Gate.
- Niemals nach Zugangsdaten, einem Login oder einem Instituts-Account fragen und niemals
  anbieten, sich anzumelden. Brauchbar sind nur eingefügter Text oder ein Dateipfad;
  `/research-fill-blocked` ist der Befehl, der beides verarbeitet.
- Nächsten Batch starten
- Fortschritt anzeigen

### Step 5: Abschlussbericht
Nach Abschluss aller Batches ausgeben:
- Anzahl abgeschlossener Items
- Fehlgeschlagene / als unsicher markierte Items
- Ausgabeverzeichnis
- Blockierte Quellen: die access_blocked-Arrays aller Ergebnis-JSONs vereinigen und die
  Einträge nach Arbeit gruppieren, nicht nach url - dieselbe DOI oder derselbe
  Verlagsdatensatz über einen Mirror-Host ist eine Arbeit mit mehreren urls. Nach reason
  gruppiert darstellen, je Arbeit mit allen urls, den betroffenen Items und Feldern sowie
  der stattdessen gelesenen Kopie, falls eine genutzt wurde. Ausdrücklich sagen, wenn die
  Vereinigung leer ist - "keine blockierten Quellen" ist ein Ergebnis, Schweigen ist
  mehrdeutig.

Danach das Aggregat in `{topic}/fields.yaml` schreiben, jeweils neu aus allen JSONs in
output_dir berechnet und nicht angehängt, damit der erneute Lauf eines einzelnen Items
sich selbst korrigiert:
- uncertain: Feldname -> Anzahl der Items, für die das Feld unsicher war
- access_blocked: ein Eintrag pro Arbeit, jeweils mit urls (allen für sie gesehenen urls),
  reason, what_was_visible, den betroffenen Items und Feldern, read_instead falls eine
  Ersatzkopie genutzt wurde, sowie resolved_from, falls die Quelle später bereitgestellt
  wurde

Einmal schreiben, nach dem letzten Batch. Agents lesen fields.yaml als Eingabe, deshalb
dürfen frühere Batches niemals die Ergebnisse späterer Batches sehen.

## Agent-Konfiguration
- Ausführung im Hintergrund: Ja
- Task Output: Deaktiviert (der Agent hat bei Abschluss eine definierte Ausgabedatei)
- Wiederaufnahme: Ja
