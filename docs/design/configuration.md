# Configuration and local runtime

- Python 3.12 e dipendenze gestiti da uv, con versioni bloccate in `uv.lock`; gli strumenti di sviluppo sono nel gruppo `dev`, installato da `uv sync`.
- Il pacchetto è `src/agent_3d_designer/` (distribuzione `agent-3d-designer`), costruito con hatchling. La versione è scritta solo in `__version__` di `src/agent_3d_designer/__init__.py`.
- La licenza del codice e quella di `model-viewer`, incluso nel pacchetto, sono dichiarate in `pyproject.toml`; i testi entrano in wheel e sdist con `license-files`. La ripartizione per cartella è in `LICENSE.md`.
- ruff, mypy (`strict` su `src/` e `tests/`) e pytest sono configurati in `pyproject.toml`; ruff esclude `.agents/`, `.claude/` e `.pi/`, che contengono i file del template, e i file Markdown.
- Esecuzione locale su Linux, senza container; altri sistemi operativi non sono verificati.
- Pillow è l'unica dipendenza di esecuzione: prepara foto e render della vetrina.
- SolidCraft è un prerequisito esterno: le versioni accettate sono in `docs/design/integrations.md`; `agent-3d check-cad` le controlla.
- Blender è un prerequisito esterno facoltativo, usato solo dall'agente per le foto sintetiche della vetrina (`docs/design/showcase.md`); nessuna versione è imposta. L'aggiornamento automatico di entrambi è in `docs/design/integrations.md`. Provato con la 5.2.6 e la 5.3.1.
- Un solo comando, `agent-3d`, con un sottocomando per funzione: `src/agent_3d_designer/cli.py` interpreta gli argomenti, la logica sta in moduli separati. Gli errori previsti derivano da `Agent3dError`.
- Il progetto attivo è il nome scritto in `.active-project`, alla radice del repository, ignorato da git perché vale per la singola copia.
- La configurazione degli agenti è versionata, compresi i server MCP in `.mcp.json` e `.pi/mcp.json`; le impostazioni personali restano nei file locali ignorati da git.
- Lo stato dell'aggiornamento automatico è fuori dal repository, in `~/.local/state/agent-3d-designer/`, perché i programmi sono comuni a tutti i cloni.
- Nessuna variabile d'ambiente è richiesta. Se ne serve una, si aggiunge `.env.example`.

I comandi del gate sono in `AGENTS.md` §6.

## Copia del maker

La procedura per il maker è in `docs/guide.md`.

- `origin` è il repository del maker, `upstream` l'originale; gli aggiornamenti arrivano con `git merge upstream/main`.
- Strumenti e progetti sono separati per cartella: il maker scrive solo in `projects/<nome>/` dei propri progetti e, con `showcase-publish`, in `showcase/<account>/`; i comandi `agent-3d` non modificano altri file versionati. Un nuovo strumento non deve scrivere altrove file versionati, per esempio un indice dei progetti: ogni aggiornamento andrebbe in conflitto.
- I progetti di esempio stanno in `projects/` come gli altri. Il maker evita nomi uguali con un proprio prefisso.
- Un esempio si rimuove con `git sparse-checkout`, non con `git rm`: una cancellazione versionata va in conflitto quando l'originale modifica l'esempio. La scelta vale per il singolo clone.
