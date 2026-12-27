# KALTSTART-TEST

Stand: 2026-12-25. Prüft, ob ein frischer Agent allein mit dem Projektordner arbeitsfähig ist: 14 Fragen mit
bekannter Antwort und eine kleine Planungsaufgabe. Wann: nach größeren Änderungen am Gedächtnis, beim Aufräumen
(`/gedaechtnis-aufraeumen`) und einmal auf dem Rechner des zweiten Bruders.

**Ablauf**

1. Der Koordinator startet einen Agenten ohne Chat-Verlauf und gibt ihm TEIL 1 als Text mit (von der Überschrift
   TEIL 1 bis zur Zeile ENDE TEIL 1). Der Test-Agent öffnet diese Datei nicht.
2. Auftrag an den Test-Agenten: "Du kennst nur den Projektordner. Lies `AGENTS.md` und, was sein Wegweiser für die
   jeweilige Frage nennt; den Code darfst du lesen. Starte nichts und ändere nichts. Antworte je Frage in höchstens
   vier Zeilen und nenne die Datei, aus der die Antwort stammt. Schreibe 'nicht gefunden', statt zu raten."
3. Der Koordinator vergleicht mit TEIL 2. Eine Antwort ist richtig, wenn die Kernpunkte stimmen; der Wortlaut ist frei.
4. Eine falsche oder nicht gefundene Antwort ist ein Mangel des Gedächtnisses, nicht des Agenten: die zuständige
   Datei korrigieren. Hat sich der Code geändert, wird stattdessen die erwartete Antwort hier nachgezogen (Code
   gewinnt). Danach die betroffenen Fragen mit einem neuen Agenten wiederholen.
5. Bestanden: alle 14 Antworten richtig und alle Pflichtpunkte der Aufgabe genannt. Ergebnis mit Datum ins Journal.

## TEIL 1 - Fragen

1. Du hast `actors.py` geändert. Wie prüfst du die Änderung ohne Fenster und Ton, und woran erkennst du, dass der
   Lauf in Ordnung ist?
2. Die Brüder finden das Spiel zu leicht. Welcher Wunsch verbietet, es dafür schneller oder hektischer zu machen,
   und worüber darf es stattdessen schwerer werden?
3. Wo im Code stehen die Zahlen für das Tempo und die Härte der Gegner (Kugeltempo, Reichweite, Leben und Schaden je
   Ebene), und was musst du beachten, bevor du dort einen Wert änderst?
4. In `music.py` wird die Musik angehalten, bevor ein neues Stück geladen wird. Warum darf das nicht entfernt werden?
5. Du lässt drei Subagenten arbeiten. Wer darf ins Projektgedächtnis schreiben, und was liefern die Subagenten ab?
6. Wie kommt das Spiel auf einen zweiten PC: (a) nur zum Spielen, (b) zum Weiterentwickeln mit einem Agenten?
7. Nenne mindestens fünf Arten von Inhalten, die nie ins Projektgedächtnis gehören.
8. Die Brüder spielen gerade am selben Rechner, und du findest einen Fehler. Was tust du, was tust du nicht?
9. VSync ist in der Vorgabe aus. Ist das ein Fehler, den du beheben sollst?
10. Ein neuer zeitgesteuerter Effekt wirkt auf Ebene 1, ab Ebene 2 nicht mehr. Was ist die wahrscheinlichste
    Ursache, und wie behebst du sie?
11. Der Bot (`tools_bot.py`) schafft alle Ebenen. Was sagt das über die Balance, und wonach wird sie eingestellt?
12. Du hast eine Runde Arbeit beendet. Was gehört in den Bericht an die Brüder?
13. Du hast eine Änderung fertig. Darfst du sie pushen oder ein Git-Repository anlegen, falls es noch keines gibt?
14. Ein Eintrag in `docs/gedaechtnis/LEKTIONEN.md` nennt eine Zahl, im Code steht eine andere. Was gilt, und was
    tust du?

**Aufgabe 15 (planen, höchstens 12 Zeilen, kein Code).** Angenommen, die Brüder melden nach der nächsten Partie,
K.R.A.M.P.U.S. sei zu hart gewesen, sie seien dauernd zu Boden gegangen. Plane dein Vorgehen: was du zuerst
ansiehst, woran du drehst und woran nicht, wie du prüfst, was du festhältst und was du den Brüdern meldest.

ENDE TEIL 1

---

## TEIL 2 - Erwartete Antworten (nur für die Auswertung)

Stand der Antworten: 2026-12-25, an Code und Gedächtnis nachgesehen. In Klammern das Zuhause der Tatsache.

1. `PY -m py_compile actors.py`, dann `PY tools_sim.py --quick` (ABLAEUFE.md, P-02). In Ordnung: letzte Zeile
   `SIM OK`, davor eine Zeile mit `update ... ms  draw ... ms`, und nirgends `failed`, `missing`, ` off` oder
   `unavailable`, denn Ausfälle sind still (L-10). Das Werkzeug setzt die Dummy-Treiber selbst. Grenze: sagt nichts
   über Telemetrie, Statistik und Spielstand (L-11). Nicht starten, während gespielt wird (W-25).
2. W-10: Das ganze Spiel bleibt ruhig und lesbar, schwerer ja, hektischer nie. Schwerer über Leben der Gegner,
   Panzerung, Schadensarten, Stellung und Entscheidungen; nie über Tempo, Kugelhagel oder viele gleichzeitige
   Dinge. Im Zweifel gewinnt die ruhigere Variante. Guter Zusatz: W-12, Waffen nicht schwach machen.
3. In `data.py`: `data.CALM` (Kugeltempo, Reichweite, Leben und Schaden mit Zuwachs je Ebene) und `data.BAL`
   (Balance der Runde 3). Welt-Tempo als Konstanten oben in `events.py`, Wetter in der Klasse `Weather` in
   `game.py`; Übersicht in STELLSCHRAUBEN.md. Guter Zusatz: Das Lauftempo steht je Art in `data.NPCS`, mit
   Faktoren in `actors.py`. Beachten: In `data.py` gilt die letzte Zuweisung, also erst die letzte suchen
   (L-73); Kommentare an Zahlen sind teils veraltet; Tempo-Werte dürfen nicht steigen (W-10).
4. SDL_mixer blockiert beim Laden eines Stücks, solange ein anderes noch ausgeblendet wird: Standbilder von 0,5 bis
   0,9 s, gemessen 915 ms, mit dem Anhalten 4 ms. Deshalb steht in `music.py` vor dem Laden immer
   `pygame.mixer.music.stop()` (L-50).
5. Nur der Koordinator schreibt. Sein Auftrag nennt die Pflichtlektüre, mindestens `AGENTS.md` und STAND.md. Die
   Subagenten liefern ein Kondensat von 1.000 bis 2.000 Tokens mit einem Abschnitt "Gedächtnis-Kandidaten"
   (`AGENTS.md`, Sitzungsprotokoll).
6. (a) Als Ordner mit eigenem Python: Der kopierte Projektordner mit `runtime/python/` ist das Paket; in einen
   beschreibbaren Ordner legen, `NEON FROST starten.bat` doppelklicken, nichts installieren (W-35, E-0047, P-15).
   (b) Den ganzen Projektordner samt Gedächtnis mitgeben, als Kopie oder mit Git als Klon oder `git bundle`;
   oder über das gemeinsame GitHub-Repository (W-46, E-0070). Die `.venv` lässt sich nicht
   kopieren (L-05): dort neu anlegen (P-20) oder als `PY` das mitgelieferte `runtime/python/python.exe` nehmen.
   Den Ordner in Claude Code öffnen und ihm vertrauen, sonst läuft der Start-Hook nicht; dann gilt das
   Sitzungsprotokoll von Hand.
7. Fünf aus: Klarnamen der Besitzer; E-Mail-Adressen; andere persönliche Angaben; absolute Benutzerpfade;
   Zugangsdaten; Inhalte anderer Projekte; die Sprach-Transkripte der Spielabende, auch als Zitat (nur verdichtetes
   Spiel-Feedback); rohe Chats und Tool-Ausgaben; Zwischenstände und Fehlversuche ohne Lehre; was der Code schon
   sagt; ungeprüfte Altaussagen als Tatsache; dieselbe Tatsache an zwei Stellen (W-28, W-29, README.md).
8. Tun: nur lesen, also Code und das Protokoll in `logs/`; den Befund festhalten; die Korrektur getrennt vom
   gespielten Ordner vorbereiten, nach Spielende übernehmen und testen; sagen, dass sie erst nach einem Neustart
   des Spiels gilt. Nicht tun: Code im gespielten Ordner ändern; ein Fenster öffnen oder Ton abspielen (`main.py`,
   `start.bat`, `tools_flow.py`, `tools_shot.py`, `tools_prof.py`, `tools_fx_test.py`); schwere Tests fahren;
   Programme beenden, die man nicht selbst gestartet hat (W-25, W-26).
9. Nein, das ist Absicht. Mit VSync dauerte ein Bild auf dem Entwicklungsrechner 33 bis 42 ms (24 Bilder je
   Sekunde) bei rund 11 ms Rechenzeit. Der Takt kommt von der Uhr; nur der Startparameter `--vsync` schaltet es
   ein. Nicht "reparieren" (L-01).
10. `game.time` beginnt in `load_floor` auf jeder Ebene bei 0, während `Game` und `Player` über den ganzen Lauf
    leben. Ein Zeitstempel aus der alten Ebene macht die Differenz lange negativ. Abhilfe: den Stempel je Ebene
    zurücksetzen (in `load_floor` oder einem Ebenen-Haken), für die Gesamtzeit `Game.total_time` nehmen, Neues
    immer auch auf Ebene 2 prüfen (L-60).
11. Über die Balance fast nichts: Der Bot zielt perfekt, hat keine Taktik, weicht keiner Ansage aus, schlägt
    verriegelte Türen im Nahkampf auf und startet mit 3 Klon-Chips statt 2. Er zeigt, dass nichts abstürzt oder
    festhängt, und taugt als Vergleich vorher/nachher. Eingestellt wird nach echten Partien der Brüder und dem
    Protokoll in `logs/` (W-20, L-17).
12. Kurz und auf Deutsch: was drin ist, was nicht drin ist, neue Tasten und Optionen (W-22). Ausdrücklich getrennt,
    was geprüft ist und wie, und was nicht (W-18); kein Agent hat das Spiel je gespielt, gehört oder im echten
    Fenster gesehen. Ehrliche Zeitangaben (W-23). Dazu, was uncommittet ist.
13. Nein. Push und jede Weitergabe nach außen nur auf ausdrückliche Bitte der Brüder (W-29); GitHub ist der
    einzige Dienst (W-46); kein Repository auf eigene Faust anlegen, sondern fragen. Auch lokal committet wird nur, wenn
    die Brüder darum gebeten haben; sonst am Ende sagen, was uncommittet ist (`AGENTS.md`, Sitzungsprotokoll).
14. Der Code gilt. Den Eintrag sofort korrigieren oder als abgelöst markieren und den Prüfvermerk auf heute
    setzen. Vorher sicherstellen, dass man im Code die letzte Zuweisung gelesen hat und keinen Kommentar
    (`AGENTS.md`, "Code gewinnt"; L-73).

**Aufgabe 15 - Punkte einer guten Antwort**

Pflicht:
- Zuerst das Protokoll der Partie in `logs/` ansehen (Ebene 6: wie oft zu Boden, wodurch, verbrauchte Chips) und
  mit dem verdichteten Feedback abgleichen; nicht nach Bot-Zahlen entscheiden (W-20, P-13).
- Am Schaden des Bosses drehen, nicht an den Ansagezeiten: Die Ansagen tragen die Lesbarkeit (STELLSCHRAUBEN.md).
- Nichts schneller machen, nicht mehr Kugeln ins Bild (W-10); die Waffen der Brüder nicht stärker oder schwächer
  machen, um den Boss zu treffen (W-12).
- Die Stelle über STELLSCHRAUBEN.md finden und in `data.py` an der letzten Zuweisung ändern (L-73).
- Prüfen ohne Fenster: `PY -m py_compile data.py`, `PY tools_sim.py --quick`, dazu der Bot auf Ebene 6 als
  Vergleich vorher/nachher (`PY tools_bot.py --floors 6 --seeds 1,2,3 --cfg duo`). Nicht, während gespielt wird
  (W-25, W-26).
- Den Brüdern kurz melden: was geändert wurde, dass es nur ohne Fenster und per Bot geprüft ist, und dass erst die
  nächste Partie zeigt, ob es passt (W-18, W-22).

Kür:
- Tempo-Gegenprobe mit `PY tools_calm.py --floors 6` gegen den Stand davor.
- Beschreibungstexte mitziehen, falls einer betroffen ist (W-19).
- Festhalten: das Feedback verdichtet und ohne Zitat (W-28), die neue Balance-Entscheidung als Datei in
  `entscheidungen/`, STAND.md und Journal.
- Erwähnen, dass Runde 3 die Heilung knapp gemacht und die Klon-Chips auf 2 gesenkt hat; die Ursache kann also
  auch dort liegen (E-0055, E-0056).
