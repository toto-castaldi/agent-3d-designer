# Configuration and local runtime

- Python 3.12 e dipendenze gestiti da uv, con versioni bloccate in `uv.lock`; gli strumenti di sviluppo sono nel gruppo `dev`, installato da `uv sync`.
- Il pacchetto è `src/agent_3d_designer/` (distribuzione `agent-3d-designer`), costruito con hatchling. La versione è scritta solo in `__version__` di `src/agent_3d_designer/__init__.py`.
- ruff, mypy (`strict` su `src/` e `tests/`) e pytest sono configurati in `pyproject.toml`; ruff esclude `.agents/`, `.claude/` e `.pi/`, che contengono i file del template, e i file Markdown.
- Esecuzione locale su Linux, senza container; altri sistemi operativi non sono verificati.
- SolidCraft è un prerequisito esterno: la versione supportata è in `docs/design/integrations.md`; il controllo della versione è definito da `TEC-003`.
- La configurazione degli agenti è versionata; le impostazioni personali restano nei file locali ignorati da git.
- Nessuna variabile d'ambiente è richiesta. Se ne serve una, si aggiunge `.env.example`.

I comandi del gate sono in `AGENTS.md` §6.
