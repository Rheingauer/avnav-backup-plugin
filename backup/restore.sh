#!/bin/bash

RESTORE_DIR="/home/pi/avnav/restore"
DATA_DIR="/home/pi/avnav/data"
INFO_FILE="files_not_included_in_this_backup.txt"

# Funktion für den Hilfetext
zeige_hilfe() {
    cat << EOF
Verwendung: $0 <pfad/zur/backup-datei.zip>

Entpackt ein AvNav-Backup und stellt die Daten nach Rückfrage wieder her.

Parameter:
  <pfad/zur/backup-datei.zip>   Pfad zur ZIP-Backup-Datei

Beispiel:
  $0 /home/pi/downloads/avnav_backup.zip
EOF
}

# 1. Parameter- und Dateiprüfung
if [ "$#" -eq 0 ]; then
    echo "Fehler: Kein Parameter übergeben."
    echo ""
    zeige_hilfe
    exit 1
fi

if [ "$#" -gt 1 ]; then
    echo "Fehler: Zu viele Parameter übergeben."
    echo ""
    zeige_hilfe
    exit 1
fi

ZIP_DATEI="$1"

if [ ! -f "$ZIP_DATEI" ]; then
    echo "Fehler: Die Datei '$ZIP_DATEI' wurde nicht gefunden."
    echo ""
    zeige_hilfe
    exit 1
fi

# 2. Verzeichnis erstellen und ZIP-Datei entpacken
mkdir -p "$RESTORE_DIR"
# Vorherige Reste im Restore-Ordner bereinigen, falls vorhanden
rm -rf "${RESTORE_DIR:?}"/*

echo "Entpacke '$ZIP_DATEI' nach '$RESTORE_DIR'..."
if ! unzip -q "$ZIP_DATEI" -d "$RESTORE_DIR"; then
    echo "Fehler: Die ZIP-Datei '$ZIP_DATEI' konnte nicht entpackt werden."
    echo ""
    zeige_hilfe
    exit 1
fi

# Textdatei anzeigen (sucht auch in eventuellen Unterordnern des Backups)
GEFUNDENE_INFO=$(find "$RESTORE_DIR" -name "$INFO_FILE" | head -n 1)
if [ -n "$GEFUNDENE_INFO" ] && [ -f "$GEFUNDENE_INFO" ]; then
    echo "------------------------------------------------------------"
    echo "Hinweis aus $INFO_FILE:"
    cat "$GEFUNDENE_INFO"
    echo ""
    echo "------------------------------------------------------------"
else
    echo "Hinweis: Die Datei '$INFO_FILE' wurde im Backup nicht gefunden."
fi

# 3. Sicherheitsabfrage beim User
ZIP_NAME=$(basename "$ZIP_DATEI")
read -r -p "Wollen Sie die AvNav Installation durch das Backup $ZIP_NAME ersetzen? [y/n] " ANTWORT

case "$ANTWORT" in
    [yY]|[yY][eE][sS]|[jJ]|[jJ][aA])
        # 4. AvNav stoppen und Daten kopieren
        echo "Stoppe AvNav..."
        sudo systemctl stop avnav

        echo "Kopiere entpackte Daten nach '$DATA_DIR'..."
        mkdir -p "$DATA_DIR"
        if ! cp -a "$RESTORE_DIR"/. "$DATA_DIR"/; then
            echo "Fehler: Beim Kopieren der Daten nach '$DATA_DIR' ist ein Fehler aufgetreten."
            echo ""
            zeige_hilfe
            exit 1
        fi

        # 5. AvNav starten und Restore-Verzeichnis aufräumen
        echo "Starte AvNav wieder..."
        sudo systemctl start avnav

        echo "Lösche entpackte Dateien in '$RESTORE_DIR'..."
        rm -rf "${RESTORE_DIR:?}"/*

        echo "Erfolg: Das Backup '$ZIP_NAME' wurde erfolgreich wiederhergestellt und AvNav neu gestartet."
        ;;
    *)
        echo "Abbruch: Der Anwender hat das Programm beendet."
        exit 0
        ;;
esac

# 6. Ende
exit 0
