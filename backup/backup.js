document.addEventListener("DOMContentLoaded", () => {
    const startBtn = document.getElementById("startBtn");
    const statusText = document.getElementById("statusText");
    let pollTimer = null;
	var blink = true;

    // Hilfsfunktion zum Starten des 5-Sekunden-Intervalls
    function startPolling() {
        if (!pollTimer) {
            pollTimer = setInterval(loadStatus, 5000);
        }
    }

    // Hilfsfunktion zum Stoppen des Intervalls
    function stopPolling() {
        if (pollTimer) {
            clearInterval(pollTimer);
            pollTimer = null;
        }
    }

    // Status vom Backend abfragen und UI aktualisieren
    async function loadStatus() {
        try {
            const response = await fetch("/plugins/user-backup/api/get_status");
            if (!response.ok) {
                throw new Error(`HTTP-Fehler: ${response.status}`);
            }

            const data = await response.json();

            if (data.status === "busy" || data.status === "started") {
                startBtn.disabled = true;
				if (blink) {
                            statusText.className = "status-box status-run";
				}
				else {
                            statusText.className = "status-box status-ok";
				}
                blink = !blink;
                statusText.textContent = data.info || "Backup läuft, bitte warten...";
                startPolling();
            } else if (data.status === "ok" || data.status === "complete") {
                stopPolling();
                startBtn.disabled = false;
                statusText.className = "status-box status-ok";
                statusText.textContent = data.info || "Ready for Backup.";
				excludedText.textContent = data.ignored || " ";
            } else {
                // Bei "error" oder unbekanntem Status
                stopPolling();
                startBtn.disabled = false;
                statusText.className = "status-box status-err";
                statusText.textContent = data.info || data.message || "Fehler beim Backup.";
            }
        } catch (err) {
            stopPolling();
            startBtn.disabled = false;
            statusText.className = "status-box status-err";
            statusText.textContent = `Status konnte nicht geladen werden: ${err.message}`;
        }
    }

    // App Version abfragen
    async function getVersion() {
        try {
            const response = await fetch("./plugin.json");
            if (!response.ok) {
                throw new Error(`HTTP-Fehler: ${response.status}`);
            }
            const data = await response.json();
			console.log("Backup Plugin Version " + data.version);
        } catch (err) {			
     		console.log(err);
		}        
	}
    getVersion();
	
    // Initialen Status direkt beim Laden der Seite prüfen
    loadStatus();

    // Backup per Button-Klick starten
    startBtn.addEventListener("click", async () => {
        startBtn.disabled = true;
        statusText.className = "status-box status-run";
        statusText.textContent = "Backup started...";

        try {
            const response = await fetch("/plugins/user-backup/api/start_backup");
            if (!response.ok) {
                throw new Error(`HTTP-Error: ${response.status}`);
            }

            const data = await response.json();

            if (data.status === "busy" || data.status === "started") {
                statusText.className = "status-box status-run";
                statusText.textContent = data.info || "Backup running, please wait...";
                startPolling();
				excludedText.textContent = " ";				
            } else if (data.status === "ok" || data.status === "complete") {
                startBtn.disabled = false;
                statusText.className = "status-box status-ok";
                statusText.textContent = data.info || "Backup erfolgreich abgeschlossen.";
            } else {
                startBtn.disabled = false;
                statusText.className = "status-box status-err";
                statusText.textContent = data.info || data.message || "Fehler beim Starten des Backups.";
            }
        } catch (err) {
            startBtn.disabled = false;
            statusText.className = "status-box status-err";
            statusText.textContent = `Error connecting to Plugin: ${err.message}`;
        }
    });
});
