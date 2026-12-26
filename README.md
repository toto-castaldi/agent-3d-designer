# agent-3d-designer

Un ambiente per gestire i propri progetti 3D con un agente AI. Descrivi il pezzo a parole: l'agente raccoglie le misure, lo modella in SolidCraft, lo verifica e lo esporta per la stampa 3D.

## Stato

In sviluppo verso la v0.1.0: per ora si può creare un progetto 3D; le altre funzioni descritte qui sotto non sono ancora disponibili.

## Che cosa farà la v0.1.0

- creare ed elencare i progetti 3D, uno per cartella in `projects/`;
- progettare in dialogo con l'agente, senza misure inventate;
- verificare il modello rispetto alle specifiche;
- esportare in STL, 3MF e STEP.

Slicing, stampa, disegni 2D, assiemi e un'interfaccia grafica propria non fanno parte di questa versione.

## Prerequisiti

- Linux
- [uv](https://docs.astral.sh/uv/) e Python 3.12 (se manca, lo scarica uv)
- Claude Code o pi
- SolidCraft: versione e installazione sono ancora da definire

## Preparazione

Da un clone del repository:

```bash
uv sync
```

Il comando crea l'ambiente in `.venv/` con le versioni bloccate in `uv.lock`. Per controllare che funzioni:

```bash
uv run pytest -m "not integration"   # test unitari
uv run pytest -m integration         # test di integrazione
```

## Creare un progetto 3D

Chiedilo all'agente a parole, per esempio «crea un progetto per una staffa da mensola», oppure usa il comando:

```bash
uv run agent-3d new staffa-mensola
```

Il comando crea `projects/staffa-mensola/` con le specifiche da compilare (`specs.toml`, in millimetri), le note (`notes.md`) e la cartella degli export. Il nome ammette solo lettere minuscole senza accenti, cifre e trattini.

## Documentazione

- [Requisiti](docs/requirements/README.md)
- [Design tecnico](docs/design/README.md)
- [Changelog](CHANGELOG.md)
