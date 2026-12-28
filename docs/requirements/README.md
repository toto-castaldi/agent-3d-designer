# Requirements — agent-3d-designer

**Target version:** nessuna versione aperta

**State:** baseline

The *what* of the project, one file per requirement (`docs/process/docs.md` §1). The *how* is in `docs/design/`. Every change of scope or behavior is recorded here before updating backlog and implementation (`docs/PROCESS.md` §3, `docs/process/docs.md`). List the requirements with `python3 .agents/tools/backlog.py docs`; read only the files you need.

| File | Content |
| --- | --- |
| `README.md` | goal, actors, scope of the open version, requirement areas |
| `glossary.md` | terms used in requirements, backlog and code |
| `acceptance.md` | release acceptance of the open version |
| `REQ-<AREA>-NNN.md` | one requirement; copy `_TEMPLATE.md` |

## Goal

agent-3d-designer è un ambiente per gestire i propri progetti 3D con l'aiuto di un agente AI. Il maker descrive il pezzo a parole; l'agente raccoglie le misure, lo modella in SolidCraft, lo verifica e lo esporta per la stampa 3D. Progetti e strumenti vivono nello stesso repository.

## Actors

- **Maker:** possiede la propria copia del repository, descrive i pezzi, fornisce le misure, conferma le specifiche e chiede le correzioni.
- **Agente:** Claude Code o pi; raccoglie le specifiche, comanda il CAD, verifica ed esporta seguendo le istruzioni del repository.

## Scope

Nessuna versione è aperta. Ciò che il prodotto fa è descritto dai requisiti; i limiti permanenti sono in `AGENTS.md` §3.

## Areas

Functional requirement IDs: `REQ-<AREA>-NNN`; non-functional: `REQ-NFR-NNN`. Areas used in this project:

| Area | Meaning |
| ---- | ------- |
| `PRJ` | gestione dei progetti 3D |
| `DES` | progettazione agentica |
| `VER` | verifica del modello |
| `EXP` | export |
| `NFR` | non-functional requirements |
