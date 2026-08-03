# Deep Research Skill for Claude Code / OpenCode / Codex

[English](README.md) | [Deutsch](README.de.md)

> Wenn dir das Projekt hilft, lass gern einen Star da! :star:

> Inspiriert von [RhinoInsight: Improving Deep Research through Control Mechanisms for Model Behavior and Context](https://arxiv.org/abs/2511.18743)

Ein strukturierter Recherche-Workflow als Skill für Claude Code, OpenCode und Codex. Die Recherche läuft in zwei Phasen: Outline-Generierung (erweiterbar) und Tiefenrecherche. Durch das Human-in-the-Loop-Design behältst du in jeder Phase die genaue Kontrolle.

![Deep Research Skills Workflow](workflow.png)

## Einsatzszenarien

- **Akademische Recherche**: Literaturüberblick, Benchmark-Auswertung, Quellenanalyse
- **Technische Recherche**: Technologievergleich, Framework-Bewertung, Tool-Auswahl
- **Marktrecherche**: Wettbewerbsanalyse, Branchentrends, Produktvergleich
- **Due Diligence**: Unternehmensrecherche, Investitionsanalyse, Risikobewertung

## Installation

### Voraussetzungen

- **Python 3 mit `pyyaml`** — `pip install pyyaml`. Beide mitgelieferten Skripte importieren es. Der Installer führt sie am Ende einmal aus und bricht mit der passenden `pip`-Zeile ab, wenn der Import fehlschlägt. So fällt eine fehlende Abhängigkeit hier auf und nicht mitten in einem Recherche-Batch.
- **Windows**: den Installer aus einer **Git-Bash**-Konsole starten. Nicht aus PowerShell — dort landet `bash` bei `C:\Windows\System32\bash.exe`, dem WSL-Starter, und die Skills liegen dann im Home der Linux-Distribution, wo Claude Code für Windows nie hinsieht. Der Installer erkennt diesen Fall und bricht ab, statt einen Erfolg zu melden, mit dem du nichts anfangen kannst. Läuft Claude Code selbst in WSL, ist genau dieser Pfad richtig: dann `--force` mitgeben.

```bash
git clone https://github.com/Weizhena/deep-research-skills.git
cd deep-research-skills
```

### Claude Code
```bash
bash scripts/install.sh claude de    # oder: en
```

Installiert:

- `skills/research-<lang>` nach `~/.claude/skills/`
- `validate_json.py` und `generate_report.py` nach `~/.claude/skills/research/` — die Skills rufen sie unter genau diesem Pfad auf, und der Report-Generator importiert den Validator, beide müssen also beieinander bleiben
- den Web-Search-Agent und seine Strategiemodule nach `~/.claude/agents/`

`en` und `de` benutzen dieselben Verzeichnisnamen, du bekommst also immer nur eine Sprache. Ein erneuter Lauf mit dem anderen Kürzel tauscht den kompletten Satz aus.

### OpenCode (Standard: gpt-5.4)
```bash
bash scripts/install.sh opencode de    # oder: en

# Erforderlich: Web-Suche für die aktuelle Shell aktivieren
export OPENCODE_ENABLE_EXA=1

# Optional: dauerhaft setzen
echo 'export OPENCODE_ENABLE_EXA=1' >> ~/.bashrc
source ~/.bashrc
```

> **Wichtig**: In OpenCode braucht die Websearch jedes Modells `OPENCODE_ENABLE_EXA=1`. Ein einfaches `export` gilt nur für die aktuelle Shell; erst der Eintrag in `~/.bashrc` ist dauerhaft. Ohne die Variable steht nur `web fetch` zur Verfügung, was für die Tiefenrecherche deutlich schwächer ist.

### Codex
```bash
bash scripts/install.sh codex de    # oder: en
```

Dabei wird der Agent auch in `~/.codex/config.toml` registriert. Gesetzt werden nur die eigenen Keys, der Rest der Datei bleibt unangetastet, und das Original wird vorher nach `~/.codex/config.toml.bak` kopiert. Wer die Datei selbst bearbeiten will:

```toml
suppress_unstable_features_warning = true

[features]
multi_agent = true
default_mode_request_user_input = true

[agents.web_researcher]
description = "Use this agent when you need to research information on the internet, particularly for debugging issues, finding solutions to technical problems, or gathering comprehensive information from multiple sources. This agent excels at finding relevant discussions. Use when you need creative search strategies, thorough investigation, or compilation of findings from multiple sources."
config_file = "agents/web-researcher.toml"
```

Die Codex-Skills und alle drei Agent-Varianten werden beim Installieren aus einer einzigen Quelle erzeugt: `skills/research-<lang>` sowie `agents/web-search-agent.body.md` und die Frontmatter-Vorlagen in `agents/platforms/`.

### Aktualisieren und deinstallieren

Nach einem `git pull` einfach denselben Befehl erneut ausführen. Jeder Lauf hält in `.deep-research-manifest` im Skills-Verzeichnis fest, was er installiert hat, und löscht genau diese Verzeichnisse, bevor der neue Satz kopiert wird. Ein umbenannter oder entfernter Skill bleibt so nicht liegen und auslösbar. Alles, was nicht im Manifest steht, bleibt unberührt.

Zum Deinstallieren die im Manifest genannten Skill-Verzeichnisse löschen, das Manifest selbst und die Agent-Dateien:

```bash
cd ~/.claude/skills && xargs rm -rf < .deep-research-manifest && rm .deep-research-manifest
rm -rf ~/.claude/agents/web-search-agent.md ~/.claude/agents/web-search-modules
```

## Befehle

> **Claude Code 2.1.0+**: Der direkte Aufruf per `/skill-name` wird jetzt unterstützt!
>
> **Ältere Versionen**: Stattdessen das Format `run /skill-name` verwenden.
>
> **Codex**: Du kannst diese Skills über `/skills` -> `List Skills` auslösen oder einfach danach fragen, z. B. `Use the research skill to build an outline for AI Agent Demo 2025`.

| Befehl (2.1.0+) | Beschreibung |
|-----------------|--------------|
| `/research` | Recherche-Outline mit Items und Feldern erzeugen |
| `/research-add` | Weitere Rechercheobjekte oder Felddefinitionen zum bestehenden Outline hinzufügen |
| `/research-deep` | Jedes Item mit parallelen Agents tiefenrecherchieren |
| `/research-report` | Markdown-Bericht aus den JSON-Ergebnissen erzeugen |
| `/research-fill-blocked` | Felder neu feststellen, deren Quellen nicht lesbar waren - aus Text oder Dateien, die du bereitstellst |

## Workflow & Beispiel

> **Beispiel**: Recherche zu "AI Agent Demo 2025"

### Phase 1: Outline erzeugen
```
/research AI Agent Demo 2025
```
💡 **Was passiert**: Du nennst dein Thema → es erstellt dir eine Recherche-Liste

Für Codex kannst du es so formulieren:
```
Use the research skill to build an outline for AI Agent Demo 2025
```

**Du bekommst**: eine Liste von 17 zu recherchierenden AI Agents (ChatGPT Agent, Claude Computer Use, Cursor usw.) + welche Infos je Agent gesammelt werden

### (Optional) Nicht zufrieden? Mehr hinzufügen
```
/research-add
```
💡 **Was passiert**: weitere Rechercheobjekte oder Felddefinitionen ergänzen

### Phase 2: Tiefenrecherche
```
/research-deep
```
💡 **Was passiert**: die KI durchsucht das Web für jedes Item, eines nach dem anderen

**Du bekommst**: Detailinfos zu jedem Agent (Unternehmen, Release-Datum, Preise, technische Daten, Bewertungen ...)

### Phase 3: Bericht erzeugen
```
/research-report
```
💡 **Was passiert**: alle Daten → ein aufbereiteter Bericht

**Du bekommst**: `report.md` - einen vollständigen Markdown-Bericht mit Inhaltsverzeichnis, direkt lesbar oder teilbar

### (Optional) Nicht lesbare Quellen
```
/research-fill-blocked
```
💡 **Was passiert**: Jeder Agent hält Quellen, die er als relevant erkannt, aber nicht vollständig lesen konnte - Bezahlschranken, 403er, Logins, nicht auswertbare PDFs - im Array `access_blocked` fest, und der Bericht listet sie mit den betroffenen Feldern auf. Dieser Befehl geht die Liste durch und fragt pro Quelle nach einem Dateipfad oder eingefügtem Text; danach werden nur die betroffenen Felder daraus neu festgestellt.

**Niemals**: keine Zugangsdaten, keine Logins, keine Anmeldung im Namen des Nutzers. Das PDF nach `{project}/sources/` legen oder den Text einfügen - mehr ist die Schnittstelle nicht.

## Fragen?

Wenn etwas unklar ist, lass dir das Projekt von Claude Code, OpenCode oder Codex erklären:
```
Erkläre mir dieses Projekt: https://github.com/Weizhena/deep-research-skills
```

## Referenzen

- RhinoInsight: Improving Deep Research through Control Mechanisms for Model Behavior and Context

## Lizenz

MIT
