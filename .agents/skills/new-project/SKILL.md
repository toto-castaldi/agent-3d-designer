---
name: new-project
description: Crea un nuovo progetto 3D del maker in projects/<nome>/ con la struttura standard. Da usare quando l'utente chiede, anche a parole sue, di creare, iniziare o preparare un progetto 3D o un nuovo pezzo da progettare (per esempio "crea un progetto per una staffa da mensola").
---

# Creare un progetto 3D

Un progetto 3D non è un item del backlog: non servono branch, item o commit.

1. **Nome.** Deve essere in kebab-case: minuscole senza accenti, cifre, trattini (`staffa-mensola`).
   - L'utente ha indicato un nome valido: usalo così com'è.
   - Il nome indicato non è valido: non convertirlo da solo. Proponi la forma corretta e attendi conferma.
   - Non ha indicato un nome: proponine uno ricavato dal pezzo e attendi conferma.
2. **Creazione.** Dalla cartella del repository esegui:

   ```bash
   uv run agent-3d new <nome>
   ```

   Non creare la struttura a mano. Se il comando fallisce, riporta l'errore all'utente e chiedi come procedere: non cancellare né sovrascrivere un progetto esistente.
3. **Esito.** Comunica la cartella creata e che `specs.toml` è da compilare, in millimetri e gradi. Non inserire misure che l'utente non ha fornito. Per compilarlo si usa la skill `collect-specs`: se l'utente ha già descritto il pezzo, prosegui con quella.
