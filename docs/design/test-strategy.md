# Test strategy

| Livello | Che cosa prova | Quando |
| --- | --- | --- |
| Unitario | regole su specifiche, stato, verifica ed export, con filesystem e CAD sostituiti da implementazioni in memoria | gate di chiusura |
| Integrazione (`integration`) | filesystem reale e SolidCraft reale: misure, solidità, export | durante gli item che li toccano e alla chiusura della versione |
| Prova con agente | flusso completo con Claude Code e con pi | item sul flusso agentico, con esito scritto nell'item |
| Controllo manuale | apertura dell'export nello slicer, aspetto del pezzo | richiesto al maker come manual check |

- I test unitari sono in `tests/unit/`; quelli di integrazione in `tests/integration/`, con il marcatore `integration` che li esclude dal gate.
- Le asserzioni sulla geometria non si dichiarano verificate con un CAD simulato.
- I test di integrazione falliscono, e non vengono saltati in silenzio, se SolidCraft manca.
- I test usano cartelle temporanee e non modificano `projects/`.
