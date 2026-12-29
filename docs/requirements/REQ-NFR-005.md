# REQ-NFR-005 — Aggiornamento automatico di SolidCraft e Blender

**State:** Active

Quando il maker avvia Claude Code o pi nel repository, l'ambiente controlla da solo le versioni installate di SolidCraft e Blender e, se ne esiste una stabile più recente, la installa senza chiedere.

- **SolidCraft:** la nuova versione si adotta solo se supera i test di integrazione del progetto; altrimenti resta in uso quella di prima. Se SolidCraft manca, si installa.
- **Blender:** si aggiorna all'ultima versione stabile solo se è già installato, perché è facoltativo.
- **Avvio:** il controllo non ritarda né blocca l'agente. Senza rete, o se qualcosa fallisce, si continua con le versioni presenti.
- **Esito:** l'agente informa il maker di aggiornamenti in corso, riusciti o non adottati, con il motivo.
- **Sicurezza:** si scarica solo dalle fonti ufficiali e si installa solo ciò che corrisponde alla somma di controllo pubblicata; non servono privilegi di amministratore. Le versioni precedenti non si cancellano.
- **Repository:** l'aggiornamento non modifica file versionati e non crea commit. La versione adottata vale solo per quel computer.

Il maker può disattivare l'automatismo e può lanciare lo stesso controllo a mano.
