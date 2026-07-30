---
name: research-add
user-invocable: true
description: Ergänzt ein bestehendes Recherche-Outline um Rechercheobjekte oder Felddefinitionen.
allowed-tools: Read, Write, Glob, WebSearch, Task, AskUserQuestion
---

# Research Add - Items oder Felder ergänzen

## Auslöser
`/research-add`

## Ablauf

### Step 1: Outline automatisch finden
Im aktuellen Arbeitsverzeichnis nach `*/outline.yaml` und `*/fields.yaml` suchen, beide automatisch lesen.

### Step 2: Fragen, was ergänzt wird
Mit AskUserQuestion fragen: Items (Rechercheobjekte, werden an outline.yaml angehängt) oder Felder (Felddefinitionen, werden an fields.yaml angehängt)? Beides ist eine gültige Antwort - dann die folgenden Schritte je Auswahl einmal durchlaufen.

### Step 3: Ergänzungsquelle ermitteln
Nutzer wählen lassen:
- **A. Direkte Eingabe**: Der Nutzer gibt die Item-Namen an, oder die Feldnamen mit Beschreibungen
- **B. Web-Suche**: web-search-agent starten und nach weiteren Items suchen, oder nach den üblichen Feldern dieses Themenfelds

### Step 4: Anzeigen und bestätigen
- Liste der Vorschläge anzeigen
- Nutzer bestätigt, welche davon aufgenommen werden
- Bei Feldern: Nutzer legt Feldkategorie und detail_level fest
- Dubletten zum bereits vorhandenen Inhalt vermeiden

### Step 5: Aktualisierung speichern
Die bestätigten Einträge an outline.yaml oder fields.yaml anhängen, Datei speichern.

## Ausgabe
Aktualisierte Datei `{topic}/outline.yaml` und/oder `{topic}/fields.yaml` (Änderung an Ort und Stelle, Bestätigung des Nutzers erforderlich)
