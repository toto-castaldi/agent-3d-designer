# Technical design — agent-3d-designer

**Target version:** v0.2.0

The *how* of the project, one file per topic (`docs/process/docs.md` §2). Requirements are in `docs/requirements/`. Items reference a topic as `design/<topic>` (the file `docs/design/<topic>.md`). Topics grow with the items that introduce or change design choices; relevant decisions with meaningful alternatives go into `docs/adr/`. List the topics with `python3 .agents/tools/backlog.py docs`; read only the files you need.

Add a topic by copying `_TEMPLATE.md` to `<topic>.md` (lowercase kebab-case); split a topic that covers more than one subject.

## Initial architectural decisions

| Decision | Choice | Rationale |
| -------- | ------ | --------- |
| Forma del prodotto | Repository agentico: istruzioni, skill, script e progetti | Nessuna interfaccia da costruire; il maker lavora già con un agente |
| CAD | SolidCraft 0.73.0 o una versione successiva adottata dopo i test, via MCP per gli agenti e CLI per gli script (`ADR-001`) | CAD 3D parametrico open source, provato senza finestra con Claude Code e pi; CADCraft è orientato al 2D |
| Posizione dei progetti | `projects/<nome>/` nello stesso repository | Progetti e strumenti versionati insieme; ogni maker ha la propria copia |
| Copie dei maker | Clone con l'originale come remote `upstream`, aggiornato con `git merge` (`design/configuration`) | Funziona con ogni servizio git e con repository privati; la storia comune evita conflitti |
| Specifiche | Un solo file `specs.toml` per progetto (`design/data-model`) | Leggibile dal maker e dagli script senza dipendenze aggiuntive |
| Stato di un progetto | Ricavato dai file a ogni lettura, mai salvato (`design/data-model`) | Non può restare indietro rispetto a specifiche e sorgente |
| Script di supporto | Python 3.12 con uv, un solo comando `agent-3d` con sottocomandi | Coerente con la CLI del backlog, ambiente riproducibile |
| Agenti | Claude Code e pi, skill condivise in `.agents/skills/` | Una sola versione delle istruzioni |
| Vetrina | Voci in `showcase/<account>/<progetto>/`, pagina generata e pubblicata da GitHub Actions (`design/showcase`) | `docs/` non finisce online, niente HTML in git, nessun conflitto nelle copie |
| Licenza | PolyForm Noncommercial 1.0.0 per il codice, CC BY-NC 4.0 per il resto; ripartizione in `LICENSE.md` | Testi standard, ognuno adatto al suo materiale; l'uso commerciale richiede un accordo |
| Export | Non versionati | Si rigenerano dal sorgente; niente file disallineati |

## Open decisions

Nessuna.
