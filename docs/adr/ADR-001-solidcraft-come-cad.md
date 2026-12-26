# ADR-001 — SolidCraft come CAD, via MCP e CLI

- **State:** Accepted
- **Date:** 2026-12-26
- **Item:** SPIKE-001
- **Requirements:** REQ-DES-002, REQ-NFR-001, REQ-NFR-002, REQ-NFR-004

## Context

Il progetto ha bisogno di un CAD parametrico che un agente possa comandare senza finestra, con misure, export e accesso ai file controllabili, sia da Claude Code sia da pi.

## Options considered

1. **SolidCraft** — server MCP e CLI ufficiali, limite sulle cartelle incluso, export ripetibili, provato con entrambi gli agenti. È molto giovane e cambia in fretta.
2. **Altri CAD comandabili da programma (FreeCAD, build123d, OpenSCAD)** — non provati: da valutare solo se SolidCraft non soddisfacesse i criteri della spike.

## Decision

Si adotta SolidCraft 0.73.0, con versione fissata. Gli agenti lo comandano con il server MCP `solidcraft-cli mcp --headless`; gli script Python usano la CLI. Evidenze in [SPIKE-001](../spikes/SPIKE-001-solidcraft-comandato-da-agente.md).

## Consequences

- Una sola integrazione per i due agenti, nessuna estensione da mantenere.
- Un aggiornamento di versione è una scelta esplicita, accompagnata dai test di integrazione.
- Il limite sulle cartelle copre solo il server MCP: gli script che usano la CLI controllano i percorsi.
- SolidCraft accetta anche geometrie diverse dalle specifiche: la verifica è degli script del progetto.
