@AGENTS.md

## Nur für Claude Code
- Bei Start, Fortsetzen, Leeren und nach einer Kompaktierung läuft ein SessionStart-Hook (`.claude/settings.json`, Skript `.claude/hooks/sitzungsstart.sh`). Er liest nur und druckt STAND.md, die letzten Commits, einen kurzen `git status` und eine Warnung, wenn STAND.md alt ist.
- Fehlt seine Ausgabe (Ordner noch nicht als vertrauenswürdig bestätigt, Eintrag entfernt oder kein Git Bash; prüfen mit `/hooks`), gilt das Sitzungsprotokoll aus AGENTS.md von Hand.
- Projekt-Skills: `/sitzung-abschliessen` (das Abschlussprotokoll als ein Befehl, auch vor einem manuellen `/compact`) und `/gedaechtnis-aufraeumen` (zusammenführen, ablösen, kürzen, Kaltstart-Test; etwa alle 10 Sitzungen oder wenn ein Größenlimit reißt).
- Das Auto-Memory von Claude Code ist nicht das Projektgedächtnis: Es liegt im Benutzerprofil und reist nicht mit dem Ordner. Was bleiben soll, gehört nach `docs/gedaechtnis/`.
- Aufträge an Subagenten nennen AGENTS.md und `docs/gedaechtnis/STAND.md` als Pflichtlektüre; die eingebauten Explore- und Plan-Agenten bekommen diese Datei nicht automatisch.
