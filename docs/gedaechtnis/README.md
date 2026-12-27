# Das Projektgedächtnis von NEON FROST

Stand: 2026-12-25. Für die Brüder geschrieben; Agenten beginnen bei `AGENTS.md` im Wurzelordner.

**Wozu.** Ein neuer Chat weiß nichts von den alten. Hier steht verdichtet, was ein Agent nicht aus dem Code ablesen kann: eure Wünsche, Entscheidungen mit Grund, Fallstricke, geprüfte Abläufe und der aktuelle Stand. Bei Widerspruch gilt der Code.

**Was wo liegt.**
- `AGENTS.md` im Wurzelordner: die Einstiegsdatei, die jeder Agent bei jedem Start liest (höchstens 150 Zeilen). `CLAUDE.md` bindet sie für Claude Code ein.
- `STAND.md`: wo das Projekt steht und was als Nächstes kommt. Wird am Ende jeder Sitzung überschrieben.
- `WUENSCHE.md`: eure Wünsche und Regeln im Wortlaut. `entscheidungen/`: je Entscheidung eine Datei mit Grund.
- `LEKTIONEN.md`, `ARCHITEKTUR.md`, `ABLAEUFE.md`, `STELLSCHRAUBEN.md`: das technische Wissen, nach Thema.
- `CODEKARTE.md` und `entscheidungen/INDEX.md`: erzeugt von `tools_codekarte.py`, nicht von Hand ändern. `KALTSTART.md`: Testfragen für einen frischen Agenten.
- `plaene/`: laufende größere Vorhaben. `journal/`: Chronik, wird nur fortgeschrieben.

**Wie es aktuell bleibt.** Agenten tragen neue Wünsche, Entscheidungen und Fallstricke sofort ein und beenden jede Sitzung mit `/sitzung-abschliessen` (Stand, Journal, Code-Karte, Tests). `tools_gedaechtnis_test.py` prüft Größen, Verweise und ob etwas Privates hineingeraten ist. Etwa alle zehn Sitzungen räumt `/gedaechtnis-aufraeumen` auf. Wollt ihr etwas dauerhaft, sagt es im Chat; lest Änderungen an `AGENTS.md` und `WUENSCHE.md` ruhig gegen.

**Auf einen anderen Rechner geben.** Den ganzen Projektordner mitgeben, als ZIP des ganzen Ordners (so am 25.12., E-0069), als Klon oder als `git bundle`; ein Konto oder eine Cloud braucht das Gedächtnis nicht. `.venv/`, `.cache/` und `__pycache__/` können wegbleiben. Dort den Ordner mit Claude Code öffnen und ihm vertrauen, sonst läuft der Start-Hook nicht. Zum Entwickeln braucht der Rechner Python 3.11 und eine neu angelegte `.venv` (die vorhandene lässt sich nicht kopieren; Ablauf in `ABLAEUFE.md`). Nur spielen geht ohne Installation, wenn der Ordner `runtime/` mitkommt: Doppelklick auf `NEON FROST starten.bat`. Das Auto-Memory von Claude Code reist nicht mit, deshalb steht alles hier.

**Was nie hinein darf.** Klarnamen, E-Mail-Adressen, andere persönliche Angaben, absolute Benutzerpfade, Zugangsdaten, Inhalte anderer Projekte. Die Sprach-Transkripte der Spielabende und rohe Chats (nur verdichtetes Spiel-Feedback). Tool-Ausgaben, Zwischenstände und alles, was der Code schon sagt. Dieselbe Tatsache an zwei Stellen.

**Hook abschalten.** Der einzige Hook liest nur und druckt beim Sitzungsstart den Stand. Zum Abschalten den Eintrag `SessionStart` unter `hooks` in `.claude/settings.json` löschen; danach gilt das Sitzungsprotokoll aus `AGENTS.md` von Hand.
