# REQ-PRJ-004 — Vetrina dei progetti stampati

**State:** Active

Il maker deve poter pubblicare su un sito pubblico, ospitato da GitHub Pages del repository, l'elenco dei propri progetti stampati. Il README contiene un link al sito.

Per ogni progetto il sito mostra nome, descrizione e sempre tutte e tre queste viste, in un solo riquadro in cui si passa dall'una all'altra:

- la fotografia del pezzo stampato;
- il render 3D del modello;
- il modello 3D, con tutti i suoi corpi, che il visitatore può ruotare e ingrandire nel browser, da computer e da telefono, senza installare nulla.

La pagina mostra un solo progetto alla volta e un selettore per passare agli altri. All'arrivo ne mostra uno casuale; un indirizzo che indica un progetto apre quello.

Una voce a cui manca una delle tre non si pubblica. Render e modello 3D sono ricavati dal sorgente verificato, mai preparati a mano, e si rigenerano a ogni aggiornamento della voce. Il modello 3D del sito serve solo a guardare il pezzo: non è un export per la stampa.

Il maker chiede all'agente di aggiungere o aggiornare un progetto indicando la fotografia; l'agente ricava render e modello 3D, aggiorna il sito e lo pubblica senza un item di backlog né un branch. L'aggiornamento modifica soltanto i file della vetrina.

Le fotografie pubblicate non contengono metadati, in particolare posizione e data dello scatto, e sono ridimensionate per il web. La fotografia originale non entra nel repository.

Il sito non carica risorse da servizi di terzi.

La vetrina è solo descrittiva: non mostra lo stato dei progetti, non modifica specifiche, modelli o verifiche e non offre comandi.
