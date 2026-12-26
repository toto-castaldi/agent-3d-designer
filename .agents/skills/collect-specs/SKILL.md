---
name: collect-specs
description: Raccoglie in dialogo con il maker le specifiche di un pezzo 3D (scopo, misure, tolleranze, vincoli di stampa, criteri di verifica) in projects/<nome>/specs.toml e ne registra la conferma. Da usare quando l'utente descrive un pezzo da progettare, fornisce o corregge misure di un progetto 3D, o chiede di completare, controllare o confermare le specifiche.
---

# Raccogliere le specifiche di un pezzo

Le specifiche di un progetto 3D non sono un item del backlog: non servono branch, item o commit. Se il progetto non esiste ancora, crealo prima con la skill `new-project`.

**Regola principale: non inventare mai una misura.** Un valore entra in `specs.toml` solo se il maker lo ha detto o se ha accettato in modo esplicito una tua proposta. Vale anche per le tolleranze e per le misure "ovvie" o standard. Il silenzio e una risposta su altro non sono un'accettazione.

## 1. Registrare ciò che si sa

Leggi `projects/<nome>/specs.toml` e compilalo con ciò che il maker ha già detto, seguendo i commenti del file:

- `description`: che cos'è il pezzo e a che cosa serve.
- `[measures]`: solo le misure dette dal maker, in millimetri. Se usa un'altra unità, converti e mostragli il valore convertito.
- `[missing]`: ogni altra misura necessaria per modellare il pezzo, con ciò che serve sapere e **senza alcun valore**. Ragiona sulla geometria completa: ingombri, spessori, fori e loro posizione, raggi, giochi con gli oggetti da accoppiare.

Nomi delle misure: minuscole senza accenti, cifre e `_` (`diametro_fori`).

## 2. Chiedere

Chiedi al maker, a piccoli gruppi e con parole semplici:

- ogni misura in `[missing]` e la tolleranza di ogni misura;
- i vincoli di stampa (materiale, piano di stampa, supporti, ugello…): sempre, anche se il pezzo sembra non averne.

Se il maker non sa rispondere puoi proporre un valore con il motivo, dicendo che è una tua proposta. Finché non lo accetta, la misura resta in `[missing]`.

Dopo ogni risposta aggiorna il file:

- misura detta dal maker: da `[missing]` a `[measures]`; se la sua tolleranza è una tua proposta accettata, aggiungi `tolerance_reason` con il motivo;
- proposta accettata: da `[missing]` a `[assumptions]`, con `reason`;
- vincoli: in `constraints`; se il maker dice di non averne, `no_constraints = true`. Non scriverlo senza la sua risposta.

## 3. Criteri di verifica

Scrivi una sezione `[[criteria]]` per ogni cosa da misurare sul modello finito: `check` dice che cosa si misura e dove, `measure` è il nome della misura o assunzione che dà valore atteso e tolleranza. Non ripetere numeri in `check`. Ogni misura deve avere almeno un criterio; se una non è misurabile sul modello, dillo al maker.

## 4. Controllare

```bash
uv run agent-3d check-specs <nome>
```

Il comando elenca ciò che manca: torna al punto 2 finché le specifiche non risultano complete. Non togliere voci né inserire valori solo per far passare il controllo.

## 5. Far confermare

1. Mostra al maker il riepilogo completo: descrizione, misure fornite, assunzioni con il motivo (separate dalle misure, comprese le tolleranze proposte), vincoli di stampa, criteri con valore atteso e tolleranza.
2. Chiedi se conferma e attendi la risposta.
3. Solo dopo un sì esplicito a questo riepilogo esegui:

   ```bash
   uv run agent-3d confirm-specs <nome>
   ```

Non scrivere mai a mano la sezione `[confirmation]`. Se le specifiche cambiano dopo la conferma, questa decade: mostra che cosa è cambiato e chiedi una nuova conferma. Non iniziare la modellazione definitiva finché `check-specs` non risulta superato.
