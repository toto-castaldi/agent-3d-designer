# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows [Semantic Versioning](https://semver.org/). Entries are written in the project language and reference the backlog item ID. Each section is generated from the backlog when the version closes (`backlog changelog`); `[Unreleased]` stays empty, and `backlog changelog` shows the open version.

## [Unreleased]

## [0.1.0] - 2026-12-28

### Added

- creazione di un progetto 3D, a parole con l'agente o con "uv run agent-3d new <nome>", con specifiche in millimetri (US-001)
- comando agent-3d list, che elenca i progetti 3D con descrizione e stato di avanzamento (US-002)
- raccolta delle specifiche in dialogo con l'agente, con controllo di completezza e conferma del maker (US-003)
- modellazione del pezzo con l'agente dalle specifiche confermate, con render e correzioni a parole (US-004)
- verifica del modello rispetto alle specifiche, con rapporto di misure, solidità e render (US-005)
- export del modello verificato in STL, 3MF e STEP, con confronto delle dimensioni con il modello (US-006)
- guida per creare la propria copia, arrivare al primo pezzo esportato e ricevere gli aggiornamenti (US-007)
- progetto di esempio supporto-puckman, un supporto da libreria per un vecchio gioco elettronico (US-008)
- le specifiche registrano le misure dell'oggetto da accoppiare e gli angoli, verificati sul modello in gradi (US-009)
- vetrina pubblica dei pezzi stampati, con foto e descrizione, aggiornabile chiedendolo all'agente (US-010)
- la vetrina mostra un pezzo alla volta, con foto, render e modello 3D da ruotare e ingrandire nel browser (US-011)
- documentazione di base del progetto con requisiti, design tecnico e backlog della v0.1.0 (TEC-001)
- Claude Code e pi comandano SolidCraft 0.73.0 nella sola cartella del progetto attivo, scelto con agent-3d use (TEC-003)

### Changed

- agent-3d use accetta solo nomi in kebab-case come agent-3d new e propone la forma corretta (TEC-004)
