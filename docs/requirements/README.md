# Requirements — agent-3d-designer

**Target version:** v0.1.0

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

La v0.1.0 è riuscita se un supporto per un oggetto reale viene progettato, verificato ed esportato con questo flusso, senza misure inventate.

## Actors

- **Maker:** possiede la propria copia del repository, descrive i pezzi, fornisce le misure, conferma le specifiche e chiede le correzioni.
- **Agente:** Claude Code o pi; raccoglie le specifiche, comanda il CAD, verifica ed esporta seguendo le istruzioni del repository.

## Scope

### In scope for v0.1.0

- Gestione dei progetti 3D: creazione con struttura standard, elenco con stato.
- Progettazione agentica: raccolta delle specifiche, modellazione in SolidCraft, iterazione sulle correzioni.
- Verifica del modello rispetto alle specifiche.
- Export riproducibile in STL, 3MF e STEP.
- Uso dell'ambiente da parte di altri maker in una propria copia: un clone pubblicato su un proprio repository, che riceve gli aggiornamenti dall'originale.
- Vetrina dei progetti stampati: sito statico descrittivo su GitHub Pages, con foto, render, modello 3D ruotabile e descrizione.

### Out of scope for v0.1.0

Do not introduce these without first updating the requirements and the backlog:

- Interfaccia grafica propria, web o desktop, per usare l'ambiente; la vetrina è un sito solo descrittivo.
- Slicing, G-code e invio alla stampante.
- Disegni 2D e tavole quotate con CADCraft.
- Assiemi complessi, cinematica e simulazioni strutturali.

## Areas

Functional requirement IDs: `REQ-<AREA>-NNN`; non-functional: `REQ-NFR-NNN`. Areas used in this project:

| Area | Meaning |
| ---- | ------- |
| `PRJ` | gestione dei progetti 3D |
| `DES` | progettazione agentica |
| `VER` | verifica del modello |
| `EXP` | export |
| `NFR` | non-functional requirements |
