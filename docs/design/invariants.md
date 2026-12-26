# Invariants and consistency

| Invariante | Dove è applicata |
| --- | --- |
| La geometria si modifica solo nel sorgente parametrico; gli export non si modificano mai a mano | skill di progettazione, script di export |
| Nessuna misura inventata: ogni valore è fornito dal maker o è un'assunzione accettata e registrata | skill `collect-specs` e `model-part`; `check-specs` segnala misure senza valore e assunzioni senza motivo, `check-model` parametri assenti dalle specifiche |
| Ogni misura delle specifiche è un parametro del sorgente con lo stesso nome e valore | skill `model-part`, `check-model` |
| La modellazione definitiva richiede specifiche confermate | skill `model-part`, `check-specs`, `check-model`; la conferma decade se il contenuto cambia |
| La verifica vale solo per le versioni di specifiche e sorgente esaminate | script di verifica, calcolo dello stato |
| Un controllo non eseguito non è mai un controllo superato | script di verifica |
| Nessun export senza verifica valida e superata | script di export |
| Tutte le misure sono in millimetri | specifiche, parametri, verifica, export |

Quando possibile l'invariante è applicata dagli script; le istruzioni dell'agente da sole non bastano.
