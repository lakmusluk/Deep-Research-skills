---
name: research-add-fields
user-invocable: true
description: Ergänzt ein bestehendes Recherche-Outline um Felddefinitionen.
allowed-tools: Bash, Read, Write, Glob, WebSearch, Task, AskUserQuestion
---

# Research Add Fields - Recherchefelder ergänzen

## Auslöser
`/research-add-fields`

## Ablauf

### Step 1: Fields-Datei automatisch finden
Im aktuellen Arbeitsverzeichnis nach `*/fields.yaml` suchen und die vorhandenen Felddefinitionen automatisch lesen.

### Step 2: Ergänzungsquelle ermitteln
Nutzer wählen lassen:
- **A. Direkte Eingabe**: Der Nutzer gibt Feldnamen und Beschreibungen an
- **B. Web-Suche**: web-search-agent starten und nach den üblichen Feldern dieses Themenfelds suchen

### Step 3: Anzeigen und bestätigen
- Liste der vorgeschlagenen neuen Felder anzeigen
- Nutzer bestätigt, welche Felder aufgenommen werden
- Nutzer legt Feldkategorie und detail_level fest

### Step 4: Aktualisierung speichern
Bestätigte Felder an fields.yaml anhängen, Datei speichern.

## Ausgabe
Aktualisierte Datei `{topic}/fields.yaml` (Änderung an Ort und Stelle, Bestätigung des Nutzers erforderlich)
