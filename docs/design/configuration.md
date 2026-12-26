# Configuration and local runtime

- Python 3.12 e dipendenze gestiti da uv, con versioni bloccate in `uv.lock`.
- Esecuzione locale su Linux, senza container; altri sistemi operativi non sono verificati.
- SolidCraft è un prerequisito esterno: la versione supportata è in `docs/design/integrations.md`; il controllo della versione è definito da `TEC-003`.
- La configurazione degli agenti è versionata; le impostazioni personali restano nei file locali ignorati da git.
- Nessuna variabile d'ambiente è richiesta. Se ne serve una, si aggiunge `.env.example`.

I comandi del gate sono in `AGENTS.md` §6.
