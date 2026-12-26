# REQ-NFR-002 — Accesso ai file e segreti

**State:** Active

Durante la progettazione il CAD comandato dall'agente deve poter scrivere solo nella cartella del progetto 3D attivo. Nel repository non devono esserci segreti, credenziali o token.

Si verifica tentando una scrittura fuori dalla cartella del progetto, che deve essere rifiutata.
