# Invariants and consistency

| Invariante | Dove è applicata |
| --- | --- |
| La geometria si modifica solo nel sorgente parametrico; gli export non si modificano mai a mano | skill di progettazione ed `export-part`; `export` li rigenera sempre |
| Nessuna misura inventata: ogni valore è fornito dal maker o è un'assunzione accettata e registrata | skill `collect-specs` e `model-part`; `check-specs` segnala misure senza valore e assunzioni senza motivo, `check-model` parametri assenti dalle specifiche |
| Ogni quota del pezzo nelle specifiche è un parametro del sorgente con lo stesso nome, valore e unità | skill `model-part`, `check-model` |
| La modellazione definitiva richiede specifiche confermate | skill `model-part`, `check-specs`, `check-model`; la conferma decade se il contenuto cambia |
| Il valore misurato viene sempre da SolidCraft, mai dall'agente | `verify`; `checks.toml` ammette solo interrogazioni |
| La verifica vale solo per le versioni di specifiche e sorgente esaminate | `verify`, `review-renders`, calcolo dello stato |
| Un controllo non eseguito non è mai un controllo superato | `verify`, `review-renders` |
| Nessun export senza verifica valida e superata | `export`, prima di scrivere e prima di pubblicare i file |
| Un export pubblicato ha le dimensioni del modello, entro la tolleranza | `export`, che rilegge ogni file |
| Le misure dell'oggetto da accoppiare non si confrontano con il modello | `check-specs`, che rifiuta un criterio su di esse; `check-model` e `verify`, che non le considerano |
| Lunghezze in millimetri, angoli in gradi | `check-specs`, `check-model`, `verify`; export in millimetri |

Quando possibile l'invariante è applicata dagli script; le istruzioni dell'agente da sole non bastano.
