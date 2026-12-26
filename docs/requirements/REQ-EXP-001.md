# REQ-EXP-001 — Export per la stampa 3D

**State:** Active

L'utente deve poter esportare un modello verificato in STL, 3MF e STEP. L'export è rifiutato, con il motivo, se manca una verifica valida e superata.

I file prendono il nome del progetto. Se il modello ha più corpi, ogni corpo ha un file per formato, con il proprio nome aggiunto a quello del progetto.

Ogni file è confrontato con il modello, corpo per corpo: se ingombro o volume superano la tolleranza definita nel design, l'export è rifiutato con il motivo.

I file esportati si generano sempre dal sorgente parametrico e non si modificano a mano.
