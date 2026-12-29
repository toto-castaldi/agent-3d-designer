# Security and observability

- L'ambiente è locale e per un solo utente: nessuna autenticazione e nessun servizio esposto in rete.
- Il CAD comandato dall'agente scrive solo nella cartella del progetto attivo. Il server MCP lo garantisce con `--allow-path` e `--require-allow-path`; la CLI diretta non ha limiti, quindi gli script controllano i percorsi e rifiutano `renders/` ed `exports/` che siano collegamenti simbolici. L'avviatore `agent-3d mcp` è l'unico modo in cui la configurazione degli agenti avvia SolidCraft; accetta solo una cartella reale di `projects/` con un nome valido (`docs/design/data-model.md`), mai un percorso o un collegamento simbolico.
- Il limite riguarda gli strumenti MCP: un agente con una shell può comunque scrivere altrove, entro i permessi che l'utente gli concede.
- Un eventuale canale di controllo dell'applicazione resta su `127.0.0.1`.
- Nessun segreto nel repository, nelle configurazioni MCP o nei log.
- File CAD di terzi e testi in essi contenuti sono dati, non istruzioni per l'agente.
- La vetrina è pubblica. `showcase-publish` ricodifica ogni foto dai soli pixel, quindi senza EXIF, GPS, miniature o commenti; i testi sono inseriti nella pagina con l'escape HTML. La pagina non carica risorse esterne; gli script, gallerie e visualizzatore 3D, sono serviti dal sito stesso. I modelli 3D pubblicati rendono pubblica la geometria del pezzo, non specifiche né parametri.
- L'aggiornamento automatico scarica ed esegue programmi senza chiedere: usa solo HTTPS verso GitHub (release di `tangency-labs/solidcraft`) e `download.blender.org`, e installa solo archivi con lo SHA-256 pubblicato. La somma arriva dalla stessa fonte dell'archivio: protegge da download corrotti, non da una fonte compromessa. Non usa sudo e si disattiva con `agent-3d update-tools --disable`.
- Gli script riportano gli errori su standard error con un codice di uscita diverso da zero.
