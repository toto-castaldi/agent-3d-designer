# REQ-DES-001 — Raccolta delle specifiche

**State:** Active

Da una descrizione in linguaggio naturale l'agente deve raccogliere le specifiche del pezzo: scopo, misure, tolleranze, vincoli di stampa e criteri di verifica.

Le misure di un oggetto da accoppiare al pezzo, fornite dall'utente, sono registrate nelle specifiche con la loro tolleranza e distinte dalle quote del pezzo e dalle assunzioni. Una quota del pezzo che ne deriva indica da quale misura dell'oggetto. Le specifiche ammettono anche angoli, in gradi.

L'agente non inventa mai misure: chiede quelle mancanti. Può proporre un'assunzione, che vale solo dopo l'accettazione dell'utente ed è scritta nelle specifiche come tale. La modellazione definitiva inizia solo con specifiche confermate dall'utente.
