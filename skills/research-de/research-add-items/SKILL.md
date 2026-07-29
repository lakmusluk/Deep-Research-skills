---
name: research-add-items
user-invocable: true
description: Ergänzt ein bestehendes Recherche-Outline um Items (Rechercheobjekte).
allowed-tools: Bash, Read, Write, Glob, WebSearch, Task, AskUserQuestion
---

# Research Add Items - Rechercheobjekte ergänzen

## Auslöser
`/research-add-items`

## Ablauf

### Step 1: Outline automatisch finden
Im aktuellen Arbeitsverzeichnis nach `*/outline.yaml` suchen und automatisch lesen.

### Step 2: Ergänzungsquellen parallel ermitteln
Gleichzeitig:
- **A. Nutzer fragen**: Welche Items sollen ergänzt werden? Gibt es konkrete Namen?
- **B. Nach Web-Suche fragen**: Soll ein Agent nach weiteren Items suchen?

### Step 3: Zusammenführen und aktualisieren
- Neue Items an outline.yaml anhängen
- Dem Nutzer zur Bestätigung anzeigen
- Dubletten vermeiden
- Aktualisiertes Outline speichern

## Ausgabe
Aktualisierte Datei `{topic}/outline.yaml` (Änderung an Ort und Stelle)
