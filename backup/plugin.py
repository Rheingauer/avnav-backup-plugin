import re
import threading
import time
import zipfile
from datetime import datetime
from pathlib import Path
import copy


class Plugin(object):
    # Konfigurationswerte anpassen
    AVNAV_DATA_DIR = Path('/home/pi/avnav/data')
    QUELL_ORDNER = AVNAV_DATA_DIR
    ZIEL_ORDNER = AVNAV_DATA_DIR / 'user' / 'images'
    DEFAULT_MAX_MB = 10
    IGNORIERTE_DATEIEN = {'core'} # core sind Speicherdumps
    IGNORIERTE_ORDNER = {'__pycache__', '_TMP', 'cache_data'}  # tmp-Ordner von ochartsng und der Kartencache von mapproxy
    BACKUP_MUSTER = re.compile(r'^backup_\d{8}-\d{4}')
    CHART_MUSTER = re.compile(r"\.(mbtiles|gemf(-\d+)?)$", re.IGNORECASE)

    # Definition des editierbaren Parameters für die AvNav-Weboberfläche
    CONFIG_PARAMS = [
        {
            'name': 'maxSizeMB',
            'description': 'Maximale Dateigröße in MB (größere Dateien werden ignoriert)',
            'type': 'NUMBER',
            'default': DEFAULT_MAX_MB
        }
    ]

    @classmethod
    def pluginInfo(cls):
        return {
            'description': 'Erstellt gefilterte ZIP-Backups per API-Aufruf'
        }

    def __init__(self, api):
        self.api = api
        self._is_running = False
        self._lock = threading.Lock()
        self._last_result = {
            'status': 'ok',
            'info': 'ready'
        }
        self.file_count = 0

        # Parameter in der AvNav-UI registrieren und Live-Übernahme aktivieren
        self.api.registerEditableParameters(self.CONFIG_PARAMS, self._on_config_change)
        self.api.registerRestart(self._on_restart)
        self.api.registerRequestHandler(self.handleApiRequest)

        self.api.registerUserApp(
            url=self.api.getBaseUrl() + "/backup.html",
            iconFile="backup.png",
            title="Backup"
        )

    def _on_config_change(self, new_config):
        # Wird aufgerufen, wenn der User in der Weboberfläche auf Speichern klickt
        self.api.saveConfigValues(new_config)

    def _on_restart(self):
        # Optionaler Hook bei Plugin-Neustart über die UI
        pass

    def _get_max_bytes(self):
        # Liest den aktuellen Wert aus der AvNav-Konfiguration und wandelt MB in Bytes um
        try:
            mb = float(self.api.getConfigValue('maxSizeMB', self.DEFAULT_MAX_MB))
            if mb <= 0:
                mb = self.DEFAULT_MAX_MB
        except (ValueError, TypeError):
            mb = self.DEFAULT_MAX_MB
        return int(mb * 1024 * 1024)

    def generate_not_included_text(self, max_size, dateiliste, chartliste):
        zeile1 = "The following large files are not included in this backup"
        zeile2 = "because exceeding the maximum file size of " + str(int(max_size / 1048576)) + " Mbytes:"
        chart1 = "The following chart files are not included in this backup:"
        zeilen = [zeile1, zeile2, " "] + dateiliste + [" ", " ", chart1, " "] + chartliste
        inhalt = "\n".join(zeilen) + "\n"
        return inhalt
 
 
    def run(self):
        self.api.setStatus('NMEA', 'ready, status ok')

        while not self.api.shouldStopMainThread():
            time.sleep(1)

    def handleApiRequest(self, url, handler, args):
        # 1. Backup starten
        if 'start_backup' in args or url == 'start_backup':
            with self._lock:
                if self._is_running:
                    return {'status': 'busy', 'info': 'Backup already running...'}
                self._is_running = True

            thread = threading.Thread(target=self._run_backup, daemon=True)
            thread.start()
            return {'status': 'started', 'info': 'Backup started...'}

        # 2. Status abfragen
        if 'get_status' in args or url == 'get_status':
            with self._lock:
                if self._is_running:
                    return {
                        'status': 'busy',
                        'info': 'Backup running... ' + str(self.file_count) + " files added"
                    }
                return dict(self._last_result)

        return {'status': 'error', 'info': 'ERROR: Unknown request'}

    def _run_backup(self):
        try:
            self.api.setStatus('STARTED', 'backup running...')
            self.ZIEL_ORDNER.mkdir(parents=True, exist_ok=True)
            jetzt = datetime.now()
            zeitstempel_datei = jetzt.strftime('%Y%m%d-%H%M')
            zip_file = f'backup_{zeitstempel_datei}.zip'
            zip_pfad = self.ZIEL_ORDNER / f'backup_{zeitstempel_datei}.zip'
            max_groesse_bytes = self._get_max_bytes()
            ignore_liste=[]
            chart_liste=[]
            not_included_text=""
            self.file_count = 0

            self.api.log(f'Starte Backup nach {zip_pfad} (Max. Dateigröße: {max_groesse_bytes / (1024 * 1024):.1f} MB)...')

            with zipfile.ZipFile(zip_pfad, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for datei in self.QUELL_ORDNER.rglob('*'):
                    if datei.is_file():
                        if datei.resolve() == zip_pfad.resolve():
                            continue

                        relativer_pfad = datei.relative_to(self.QUELL_ORDNER)

                        if any(teil in self.IGNORIERTE_ORDNER for teil in relativer_pfad.parts):
                            continue

                        if datei.name in self.IGNORIERTE_DATEIEN:
                            continue

                        if relativer_pfad.parts[0] == "charts" and self.CHART_MUSTER.search(relativer_pfad.name):
                            chart_liste.append(str(relativer_pfad))
                            continue

                        if self.BACKUP_MUSTER.match(datei.name):
                            continue

                        if datei.stat().st_size >= max_groesse_bytes:
                            ignore_liste.append(str(relativer_pfad))
                            continue

                        zipf.write(datei, arcname=relativer_pfad)
                        self.file_count +=1
            
                not_included_text = self.generate_not_included_text(max_groesse_bytes, ignore_liste, chart_liste)
                zipf.writestr("files_not_included_in_this_backup.txt", not_included_text)

            zeit_status = datetime.now().strftime('%Y-%m-%d at %H:%M')
            datei_groesse = zip_pfad.stat().st_size

            try:
                rel_link = zip_pfad.relative_to(self.AVNAV_DATA_DIR).as_posix()
            except ValueError:
                rel_link = zip_pfad.name

            with self._lock:
                self._last_result = {
                    'status': 'complete',
                    'info': 'Last Backup file completed ' + zeit_status + ". File size " + str(int(datei_groesse / 1048576)) + " Mbytes." +
                            " File name <" + zip_file + ">" ,
                    'time': zeit_status,
                    'size': datei_groesse,
                    'link': rel_link,
                    'ignored': not_included_text,
                }

            self.api.log(f'Backup successful completed: {zip_pfad}')
            self.api.setStatus('NMEA', f'ready, last backup successful ({zeit_status})')

        except Exception as e:
            zeit_status = datetime.now().strftime('%Y-%m-%d at %H:%M')
            with self._lock:
                self._last_result = {
                    'status': 'error',
                    'info': str(e),
                    'time': zeit_status
                }
            self.api.error(f'Error while running backup: {e}')
            self.api.setStatus('ERROR', f'ready, error on last run ({e}) ({zeit_status})')

        finally:
            with self._lock:
                self._is_running = False
