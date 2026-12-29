# REQ-PRJ-004 — Vetrina dei progetti stampati

**State:** Active

Il maker deve poter pubblicare su un sito pubblico, ospitato da GitHub Pages del repository, l'elenco dei propri progetti stampati. Il README contiene un link al sito.

Per ogni progetto il sito mostra nome, descrizione e sempre tutte e tre queste sezioni, in un solo riquadro in cui si passa dall'una all'altra con i pulsanti che ne portano il nome:

- **Foto:** una o più immagini fornite dal maker, nell'ordine scelto da lui; almeno una è una fotografia vera del pezzo stampato, le altre possono essere foto sintetiche;
- **Modello 3D:** un modello per ogni corpo del pezzo, che il visitatore può ruotare e ingrandire nel browser, da computer e da telefono, senza installare nulla;
- **Render:** un render 3D isometrico per ogni corpo del pezzo.

Una sezione con più elementi ne mostra uno alla volta e ha al suo interno le frecce sinistra e destra per scorrerli; con un solo elemento le frecce non compaiono. Le frecce non cambiano mai sezione.

All'arrivo il sito mostra il catalogo: una griglia con miniatura e titolo di tutti i progetti, in ordine alfabetico, leggibile da telefono e da computer anche con decine di progetti e senza scorrimento orizzontale. Scegliendo un progetto si apre la sua scheda, l'unica visibile, da cui si torna al catalogo o si passa al progetto precedente o successivo. Un indirizzo che indica un progetto apre direttamente la sua scheda. Con un solo progetto si vede subito la scheda, senza catalogo.

Una voce a cui manca una delle tre sezioni, o il modello o il render di un corpo, non si pubblica. Render e modelli 3D sono ricavati dal sorgente verificato, mai preparati a mano, e si rigenerano a ogni aggiornamento della voce. I modelli 3D del sito servono solo a guardare il pezzo: non sono un export per la stampa.

Il maker chiede all'agente di aggiungere o aggiornare un progetto indicando una o più fotografie; l'agente ricava render e modelli 3D, aggiorna il sito e lo pubblica senza un item di backlog né un branch. L'aggiornamento modifica soltanto i file della vetrina.

Le fotografie pubblicate non contengono metadati, in particolare posizione e data dello scatto, e sono ridimensionate per il web. Le fotografie originali non entrano nel repository.

Una **foto sintetica** è un'immagine fotorealistica del pezzo ambientato, per esempio montato sull'oggetto a cui serve, che l'agente prepara con Blender quando il maker la chiede. Usa la geometria del modello verificato, non di una sua imitazione, e la descrizione della voce dice quale immagine è sintetica. Blender è facoltativo: senza, tutto il resto funziona e l'agente dice che la foto sintetica non si può fare.

Il sito non carica risorse da servizi di terzi.

La vetrina è solo descrittiva: non mostra lo stato dei progetti, non modifica specifiche, modelli o verifiche e non offre comandi.
