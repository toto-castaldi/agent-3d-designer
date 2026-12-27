# REQ-VER-001 — Verifica del modello

**State:** Active

L'agente deve verificare il modello rispetto alle specifiche confermate, controllando le misure con le loro tolleranze, la solidità della geometria e i render.

La verifica riguarda le quote del pezzo, compresi gli angoli. Le misure di un oggetto da accoppiare non si misurano sul modello: il rapporto non le dà né come superate né come controlli mancanti.

L'esito è registrato nel progetto con valore atteso, valore misurato e risultato di ogni controllo, ed è legato alla versione del sorgente e delle specifiche verificate: se cambiano, la verifica non è più valida. Un controllo che non può essere eseguito è riportato come non eseguito, mai come superato.
