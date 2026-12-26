# agent-3d-designer

Un ambiente per gestire i propri progetti 3D con un agente AI. Descrivi il pezzo a parole: l'agente raccoglie le misure, lo modella in SolidCraft, lo verifica e lo esporta per la stampa 3D.

## Stato

In sviluppo verso la v0.1.0: per ora il repository contiene requisiti, design e backlog. Le funzioni descritte qui sotto non sono ancora disponibili.

## Che cosa farà la v0.1.0

- creare ed elencare i progetti 3D, uno per cartella in `projects/`;
- progettare in dialogo con l'agente, senza misure inventate;
- verificare il modello rispetto alle specifiche;
- esportare in STL, 3MF e STEP.

Slicing, stampa, disegni 2D, assiemi e un'interfaccia grafica propria non fanno parte di questa versione.

## Prerequisiti

- Linux
- Python 3.12 e [uv](https://docs.astral.sh/uv/)
- Claude Code o pi
- SolidCraft: versione e installazione sono ancora da definire

I comandi di installazione e uso saranno aggiunti insieme alle funzioni.

## Documentazione

- [Requisiti](docs/requirements/README.md)
- [Design tecnico](docs/design/README.md)
- [Changelog](CHANGELOG.md)
