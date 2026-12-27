# Integrations

## SolidCraft

Unica integrazione della v0.1.0. La versione supportata è la 0.73.0, installata nella home dagli archivi della release; la procedura è in `README.md`, la scelta in `docs/adr/ADR-001-solidcraft-come-cad.md`. Nel codice è dichiarata solo in `SUPPORTED_VERSION` di `src/agent_3d_designer/solidcraft.py`, l'unico adattatore.

| Chi | Come | Limite ai file |
| --- | --- | --- |
| Claude Code e pi | server MCP su stdio: `solidcraft-cli mcp --headless --allow-path <progetto> --require-allow-path` | applicato dal server |
| Script Python | CLI: `run`, `eval`, `exec`, `snapshot`; oggi `exec parameters.list` e `run` per `check-model`, `run` e `snapshot` per `render`, `eval` ed `exec` di `model.faces`, `inspect.holes` e `inspect.thickness` per `verify`, `eval` ed `exec` di `file.export` per `export` | nessuno nella CLI: lo applica l'adattatore |

### Avvio dagli agenti

`.mcp.json` (Claude Code) e `.pi/mcp.json` (pi) definiscono lo stesso server `solidcraft`, che esegue `uv run --quiet agent-3d mcp`. Questo avviatore:

1. legge il progetto attivo da `.active-project`, scritto da `agent-3d use <nome>`;
2. controlla che la cartella esista in `projects/` e non sia un collegamento simbolico;
3. controlla che la versione di SolidCraft sia quella supportata (`agent-3d check-cad` fa lo stesso controllo da solo);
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

Regole valide in ogni caso:

- la versione supportata è dichiarata nel repository;
- gli script accedono al CAD attraverso un solo adattatore, sostituibile nei test unitari;
- CAD assente, versione diversa, timeout o comando fallito producono un errore esplicito, mai un risultato parziale presentato come valido.
