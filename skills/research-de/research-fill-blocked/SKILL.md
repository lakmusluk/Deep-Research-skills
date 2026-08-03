---
name: research-fill-blocked
user-invocable: true
description: Stellt Felder neu fest, deren Quellen nicht lesbar waren - aus Text oder Dateien, die der Nutzer bereitstellt. Nutze es, wenn Ergebnis-JSONs von /research-deep access_blocked-Einträge enthalten; fragt nie nach Zugangsdaten oder einem Login.
allowed-tools: Bash, Read, Write, Glob, Task, AskUserQuestion
---

# Research Fill Blocked - Blockierte Quellen nachliefern

## Auslöser
`/research-fill-blocked`

## Ablauf

### Step 1: Blockierte Quellen sammeln
- Im aktuellen Arbeitsverzeichnis `*/outline.yaml` finden, topic und execution.output_dir lesen
- Jede Ergebnis-JSON in output_dir lesen und die access_blocked-Arrays vereinigen, dabei nach Arbeit gruppieren statt nach url: dieselbe DOI oder derselbe Verlagsdatensatz über einen Mirror-Host ist eine Arbeit mit mehreren urls. Viermal nach derselben Arbeit zu fragen sind vier Gelegenheiten für den Nutzer aufzugeben
- Einträge überspringen, die schon resolved_from enthalten - die wurden in einem früheren Lauf repariert
- Einträge mit read_instead behalten und beim Auflisten die genutzte Kopie benennen: der
  Wert existiert, er beruht nur nicht auf dem kanonischen Text
- Bleibt nichts übrig: "keine offenen blockierten Quellen" melden und beenden

### Step 2: Pro Eintrag fragen
Die Einträge nach reason gruppiert auflisten, jeweils mit allen urls, what_was_visible, read_instead falls gesetzt, sowie den betroffenen Items und Feldern. Dann pro Eintrag mit AskUserQuestion fragen, wie der Nutzer die Quelle bereitstellen kann:
- **Dateipfad**: einen plausiblen Treffer aus `{project_dir}/sources/` als Antwortvorschlag vorbelegen
- **Eingefügter Text**: den Text nach `{project_dir}/sources/{url_slug}.md` schreiben und diesen Pfad verwenden
- **Überspringen**: der Eintrag bleibt offen

**Harte Vorgabe**: niemals nach Zugangsdaten, einem Login oder einem Instituts-Account fragen und niemals anbieten, sich für den Nutzer anzumelden. Brauchbar sind ausschließlich ein lokaler Dateipfad oder eingefügter Text.

### Step 3: Betroffene Items patchen
Pro bereitgestellter Quelle 1 web-search-agent je betroffenem Item starten (im Hintergrund, Task Output deaktiviert).

**Parameter ermitteln**:
- `{source_path}`: absoluter Pfad zur bereitgestellten Datei
- `{url}`: url des access_blocked-Eintrags, der aufgelöst wird
- `{fields_affected}`: fields_affected-Liste dieses Eintrags, beschränkt auf die Felder dieses Items
- `{item_json}`: absoluter Pfad zur Ergebnis-JSON des betroffenen Items
- `{fields_path}`: absoluter Pfad zu {topic}/fields.yaml

**Harte Vorgabe**: Der folgende Prompt muss exakt wiedergegeben werden, es dürfen nur die Variablen in {xxx} ersetzt werden. Struktur und Wortwahl nicht ändern.

**Prompt-Template**:
```text
## Aufgabe
Lies {source_path} und stelle in {item_json} genau diese Felder neu fest: {fields_affected}

## Felddefinitionen
{fields_path} lesen, um die Definition jedes oben genannten Felds zu erhalten

## Anforderungen an die Ausgabe
1. {item_json} neu schreiben, mit den genannten Feldern neu festgestellt aus {source_path}
2. Jedes andere Feld und jeder andere access_blocked-Eintrag muss unverändert bleiben
3. Den access_blocked-Eintrag für {url} behalten. Ihn mit "resolved_from": "{source_path}"
   neu schreiben und url, reason, what_was_visible sowie read_instead falls vorhanden
   beibehalten - der Bericht muss zeigen, dass der Wert aus einer bereitgestellten Kopie
   stammt und nicht von der kanonischen url
4. Aus dem Array uncertain jedes Feld entfernen, das du aus {source_path} feststellen konntest
5. Klärt {source_path} ein genanntes Feld nicht, das Feld unverändert lassen und das in der
   Abschlussmeldung sagen
6. Alle Feldwerte müssen auf Deutsch ausgegeben werden

## Validierung
Nach dem Neuschreiben der Datei ausführen:
python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {item_json}
Die Aufgabe gilt erst als erledigt, wenn die Validierung erfolgreich ist.
```

Die Variablen in {xxx} durch die ermittelten Werte ersetzen und den restlichen Text wörtlich übernehmen - nicht umformulieren.

### Step 4: Bericht
- Pro gepatchtem Item: welche Felder sich geändert haben und auf welcher bereitgestellten Quelle sie jetzt beruhen
- Felder, die die bereitgestellte Quelle nicht geklärt hat
- Vom Nutzer übersprungene Einträge, weiterhin offen
- Hinweis, dass aufgelöste Einträge als Provenienz im Bericht bleiben, jetzt mit resolved_from
- `/research-report` erneut ausführen, um report.md mit den reparierten Werten zu erzeugen

## Agent-Konfiguration
- Ausführung im Hintergrund: Ja
- Task Output: Deaktiviert (der Agent hat bei Abschluss eine definierte Ausgabedatei)
- Ein Agent pro Kombination aus Quelle und Item
