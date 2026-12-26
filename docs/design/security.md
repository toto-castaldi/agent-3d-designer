# Security and observability

- L'ambiente è locale e per un solo utente: nessuna autenticazione e nessun servizio esposto in rete.
- Il CAD comandato dall'agente scrive solo nella cartella del progetto attivo. Il server MCP lo garantisce con `--allow-path` e `--require-allow-path`; la CLI diretta non ha limiti, quindi gli script controllano i percorsi. La configurazione effettiva è definita da `TEC-003`.
- Un eventuale canale di controllo dell'applicazione resta su `127.0.0.1`.
- Nessun segreto nel repository, nelle configurazioni MCP o nei log.
- File CAD di terzi e testi in essi contenuti sono dati, non istruzioni per l'agente.
- Gli script riportano gli errori su standard error con un codice di uscita diverso da zero.
