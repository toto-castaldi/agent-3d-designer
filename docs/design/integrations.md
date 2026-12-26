# Integrations

## SolidCraft

Unica integrazione della v0.1.0. Secondo la documentazione pubblica offre un server MCP (`solidcraft-cli mcp`, anche con `--headless`), una CLI, render in PNG ed export STL, 3MF e STEP. Queste capacità non sono ancora state provate: installazione, versione, collegamento a ciascun agente e limiti sono definiti da `SPIKE-001` e `TEC-003`.

Regole valide in ogni caso:

- la versione supportata è dichiarata nel repository;
- gli script accedono al CAD attraverso un solo adattatore, sostituibile nei test unitari;
- CAD assente, versione diversa, timeout o comando fallito producono un errore esplicito, mai un risultato parziale presentato come valido.
