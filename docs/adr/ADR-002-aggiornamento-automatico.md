# ADR-002 — Aggiornamento automatico di SolidCraft e Blender

- **State:** Accepted
- **Date:** 2026-12-29
- **Item:** US-016
- **Requirements:** REQ-NFR-005, REQ-NFR-004

## Context

ADR-001 adotta una versione fissata di SolidCraft e rende ogni aggiornamento una scelta esplicita. SolidCraft pubblica però versioni stabili quasi ogni giorno, e il maker vuole lavorare con programmi recenti senza occuparsene.

## Options considered

1. **Allineare alla versione dichiarata e avvisare delle nuove** — prevedibile e uguale su ogni computer, ma ogni aggiornamento richiede un item.
2. **Installare sempre l'ultima** — semplice, ma una versione incompatibile bloccherebbe modelli e verifiche.
3. **Installare l'ultima solo se supera i test di integrazione** — aggiornamento senza interventi con un controllo reale; costa qualche minuto in background e computer diversi possono avere versioni diverse.

## Decision

Si adotta l'opzione 3 per SolidCraft, su scelta del maker. Blender, facoltativo e usato solo per le foto sintetiche, si aggiorna all'ultima stabile senza prove. L'adozione è registrata sul computer e non modifica il repository.

## Consequences

- Sostituisce la conseguenza di ADR-001 sull'aggiornamento come scelta esplicita; il resto di ADR-001 resta valido.
- I test di integrazione decidono che cosa entra in uso: un comportamento non coperto può cambiare senza essere notato.
- Due computer possono produrre export con versioni diverse: contano dimensioni e volume entro la tolleranza, non i byte.
- Si esegue software appena pubblicato, protetto solo da HTTPS e dalla somma di controllo della stessa fonte.
- Le versioni precedenti occupano spazio finché il maker non le cancella.
