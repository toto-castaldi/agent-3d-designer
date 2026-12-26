# Integrations

## SolidCraft

Unica integrazione della v0.1.0. La versione supportata è la 0.73.0, installata nella home dagli archivi della release; la procedura è nel report `docs/spikes/SPIKE-001-solidcraft-comandato-da-agente.md`, la scelta in `docs/adr/ADR-001-solidcraft-come-cad.md`.

| Chi | Come | Limite ai file |
| --- | --- | --- |
| Claude Code e pi | server MCP su stdio: `solidcraft-cli mcp --headless --allow-path <progetto> --require-allow-path` | applicato dal server |
| Script Python | CLI: `run`, `eval`, `exec`, `snapshot` | nessuno nella CLI: lo applica l'adattatore |

La configurazione versionata per i due agenti è definita da `TEC-003`. L'applicazione con finestra è facoltativa e serve al maker per vedere il modello.

- **Sorgente:** `.sc` è un archivio ZIP; `solidcraft-cli textconv` lo mostra come testo in `git diff`.
- **Misure e controlli:** `eval` dà volume, ingombro e `closed`; `inspect.holes`, `inspect.thickness` e `inspect.overhang.report` danno fori, spessori e sbalzi.
- **Un comando riuscito non prova che il pezzo sia corretto:** la CLI può uscire con 0 ed esportare anche una superficie aperta o fori fuori posto. La correttezza si stabilisce solo confrontando le misure con le specifiche.
- **Export:** a parità di versione, sorgente e nome del file sono identici; il nome è scritto dentro STEP e STL, quindi è fisso. STEP e 3MF dichiarano i millimetri, STL non ha unità e contiene coordinate in millimetri.

Regole valide in ogni caso:

- la versione supportata è dichiarata nel repository;
- gli script accedono al CAD attraverso un solo adattatore, sostituibile nei test unitari;
- CAD assente, versione diversa, timeout o comando fallito producono un errore esplicito, mai un risultato parziale presentato come valido.
