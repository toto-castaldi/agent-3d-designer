# Technical design — agent-3d-designer

**Target version:** v0.1.0

The *how* of the project, one file per topic (`docs/process/docs.md` §2). Requirements are in `docs/requirements/`. Items reference a topic as `design/<topic>` (the file `docs/design/<topic>.md`). Topics grow with the items that introduce or change design choices; relevant decisions with meaningful alternatives go into `docs/adr/`. List the topics with `python3 .agents/tools/backlog.py docs`; read only the files you need.

Add a topic by copying `_TEMPLATE.md` to `<topic>.md` (lowercase kebab-case); split a topic that covers more than one subject.

## Initial architectural decisions

| Decision | Choice | Rationale |
| -------- | ------ | --------- |
| Forma del prodotto | Repository agentico: istruzioni, skill, script e progetti | Nessuna interfaccia da costruire; il maker lavora già con un agente |
| CAD | SolidCraft, da confermare con una prova pratica | CAD 3D parametrico open source con MCP, CLI ed export STL, 3MF e STEP secondo la documentazione; CADCraft è orientato al 2D |
| Posizione dei progetti | `projects/<nome>/` nello stesso repository | Progetti e strumenti versionati insieme; ogni maker ha la propria copia |
| Script di supporto | Python 3.12 con uv | Coerente con la CLI del backlog, ambiente riproducibile |
| Agenti | Claude Code e pi, skill condivise in `.agents/skills/` | Una sola versione delle istruzioni |
| Export | Non versionati | Si rigenerano dal sorgente; niente file disallineati |

## Open decisions

Decisions still to be closed and the backlog items that will close them:

- Adozione definitiva di SolidCraft e versione supportata — `SPIKE-001`
- Modo in cui ciascun agente comanda il CAD (MCP, estensione o CLI) — `SPIKE-001`, `TEC-003`
- Formato delle specifiche e struttura della cartella di progetto — `US-001`
- Rappresentazione dello stato di un progetto — `US-002`
- Controlli di solidità disponibili e formato del rapporto di verifica — `SPIKE-001`, `US-005`
- Tolleranza di confronto degli export rigenerati — `US-006`
- Separazione tra strumenti aggiornabili e progetti propri nelle copie — `US-007`
