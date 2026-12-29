# Integrations

## SolidCraft

Unica integrazione con un CAD. La versione dichiarata è la 0.73.0, installata nella home dagli archivi della release; la procedura è in `README.md`, le scelte in `docs/adr/ADR-001-solidcraft-come-cad.md` e `docs/adr/ADR-002-aggiornamento-automatico.md`. Nel codice è dichiarata solo in `SUPPORTED_VERSION` di `src/agent_3d_designer/solidcraft.py`, l'unico adattatore, che accetta anche le versioni adottate su quel computer ([Aggiornamento automatico](#aggiornamento-automatico)).

| Chi | Come | Limite ai file |
| --- | --- | --- |
| Claude Code e pi | server MCP su stdio: `solidcraft-cli mcp --headless --allow-path <progetto> --require-allow-path` | applicato dal server |
| Script Python | CLI: `run`, `eval`, `exec`, `snapshot`. Usa `exec parameters.list` e `run` per `check-model`, `run` e `snapshot` per `render`, `eval` ed `exec` di `model.faces`, `inspect.holes` e `inspect.thickness` per `verify`, `eval` ed `exec` di `file.export` per `export` | nessuno nella CLI: lo applica l'adattatore |

### Avvio dagli agenti

`.mcp.json` (Claude Code) e `.pi/mcp.json` (pi) definiscono lo stesso server `solidcraft`, che esegue `uv run --quiet agent-3d mcp`. Questo avviatore:

1. legge il progetto attivo da `.active-project`, scritto da `agent-3d use <nome>`;
2. controlla che la cartella esista in `projects/` e non sia un collegamento simbolico;
3. controlla che la versione di SolidCraft sia quella dichiarata o una adottata (`agent-3d check-cad` fa lo stesso controllo da solo);
4. si sostituisce con il server MCP, limitato a quella cartella.

Se un passo fallisce il server non parte e il motivo è su standard error. Il server parte dalla radice del repository, quindi i percorsi sono relativi a essa: `projects/<nome>/…`. Il progetto è fissato all'avvio: per cambiarlo si esegue `use` e si riconnette il server MCP.

L'applicazione con finestra è facoltativa e serve al maker per vedere il modello.

- **Sorgente:** `.sc` è un archivio ZIP; `solidcraft-cli textconv` lo mostra come testo in `git diff`.
- **Misure e controlli:** `eval` dà volume, ingombro e `closed`; `inspect.holes`, `inspect.thickness` e `inspect.overhang.report` danno fori, spessori e sbalzi.
- **Facce:** `model.faces` dà nome, piano o cilindro di ogni faccia; il nome (`F1:+z`) resta lo stesso al variare dei parametri, ma una faccia divisa in due ne riceve di nuovi.
- **Fori sul bordo:** `inspect.holes` può riconoscere ancora un foro che sfonda un fianco: la posizione si controlla con le distanze.
- **Un comando riuscito non prova che il pezzo sia corretto:** la CLI può uscire con 0 ed esportare anche una superficie aperta o fori fuori posto. La correttezza si stabilisce solo confrontando le misure con le specifiche.
- **Render:** `snapshot` esce con 0 anche se una feature è in errore o non ci sono corpi; per questo l'adattatore ricostruisce prima il modello con `run --in`, che fallisce, e conta i corpi.
- **Parametri:** `parameters.list` dà valore, in millimetri o in gradi (`deg`), unità, espressione e `used_by`, che comprende anche le posizioni delle feature.
- **Export:** a parità di versione, sorgente e nome del file sono identici; il nome è scritto dentro STEP e STL, quindi è fisso. STEP e 3MF dichiarano i millimetri, STL non ha unità e contiene coordinate in millimetri. `eval` rilegge tutti e tre i formati e ne misura ingombro e volume. `curved_faces: chord` riduce molto i tempi delle mesh a parità di precisione.

### Aggiornamento automatico

Vale per SolidCraft e Blender: `src/agent_3d_designer/updates.py`, comando `agent-3d update-tools`. All'avvio l'hook `SessionStart` di Claude Code e l'estensione `.pi/extensions/update-tools/` di pi lo eseguono con `--startup`: consegna gli avvisi in attesa, lancia un processo staccato e termina subito.

Il processo, uno solo per computer grazie a un lock:

1. legge l'ultima release stabile dal reindirizzamento di `releases/latest` di GitHub e la confronta con quella in uso;
2. scarica l'archivio, ne controlla lo SHA-256 con `SHA256SUMS.txt` e lo mette in `~/.local/opt/solidcraft-<versione>/`;
3. clona il commit corrente in una cartella temporanea ed esegue lì i test di integrazione con la nuova versione, tre file alla volta e a bassa priorità;
4. se passano registra la versione tra le adottate e sposta i collegamenti in `~/.local/bin/`, anche quello dell'applicazione con finestra se c'è; se falliscono ripete quei file con la versione in uso: se falliscono anche così la prova non vale e si ripete all'avvio successivo, altrimenti la nuova versione è scartata e non più provata;
5. per Blender confronta le pagine di `download.blender.org/release/`, controlla lo SHA-256, installa accanto alla versione attuale e sposta il collegamento `blender`; se manca o non è in una cartella `blender-X.Y.Z-linux-x64` scrivibile, non fa nulla.

Un collegamento è sostituito in un solo passo e un'installazione termina con una rinomina: un'interruzione lascia in uso la versione precedente. Un server MCP già aperto continua con la sua versione fino alla riconnessione.

Lo stato è in `~/.local/state/agent-3d-designer/` (o in `$XDG_STATE_HOME`), comune a tutti i cloni: `solidcraft-adopted`, `updates.json` con attivazione, versioni scartate e avvisi, `updates.log`. Gli errori, compresa la rete assente, vanno solo nel registro.

La versione dichiarata nel repository cambia solo con un item: vale per chi installa da capo o disattiva l'automatismo.

Regole valide in ogni caso:

- la versione dichiarata è nel repository, quelle adottate nello stato del computer;
- gli script accedono al CAD attraverso un solo adattatore, sostituibile nei test unitari;
- CAD assente, versione diversa, timeout o comando fallito producono un errore esplicito, mai un risultato parziale presentato come valido.
