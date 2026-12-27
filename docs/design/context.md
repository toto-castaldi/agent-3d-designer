# Context and main flows

Il maker dialoga con un agente (Claude Code o pi) aperto nella propria copia del repository. L'agente segue le skill di progettazione, usa gli script di supporto per le operazioni ripetibili e comanda SolidCraft per la geometria.

```mermaid
flowchart LR
  Maker <--> Agente
  Agente --> Script[Script Python]
  Agente --> CAD[SolidCraft]
  Script --> CAD
  Script --> Progetti[(projects/)]
  CAD --> Progetti
```

## Flusso principale

1. Creazione del progetto 3D.
2. Raccolta delle specifiche e conferma del maker.
3. Modellazione parametrica, render e correzioni; una correzione di misura aggiorna anche le specifiche.
4. Verifica rispetto alle specifiche confermate: l'agente sceglie come misurare ogni criterio, lo script misura con SolidCraft, l'agente guarda i render.
5. Export in STL, 3MF e STEP del modello verificato: lo script rilegge i file e li confronta con il modello prima di pubblicarli.

Una modifica a specifiche o sorgente riporta il progetto prima della verifica.

## Vetrina

Fuori dal flusso principale, il maker può pubblicare foto, render e modello 3D di un pezzo stampato in un sito descrittivo su GitHub Pages (`docs/design/showcase.md`). La vetrina richiede una verifica superata, ma non cambia lo stato dei progetti.

## Confini

L'agente gestisce dialogo e modellazione. Gli script Python gestiscono ciò che deve essere deterministico: struttura, stato, controlli ed export. Il lavoro termina con i file esportati: slicing e stampa sono esterni.
