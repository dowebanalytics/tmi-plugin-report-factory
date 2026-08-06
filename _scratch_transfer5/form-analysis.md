---
type: Site Analysis
title: Analisi Sito — Pagine con Form di Contatto
subtitle: Mappatura dei form di lead generation su edunext.eu
client: EDUNEXT-EU
eyebrow: Analisi Sito
target_url: https://edunext.eu/
period: Agosto 2026
version: "1.0"
date: "6 agosto 2026"
cover: full
profile: tecnico
---

> [!ATTENZIONE] Perimetro dell'analisi
> Analisi statica condotta su 7 pagine di edunext.eu. **Non è un'analisi esaustiva di tutte le pagine del sito** (in particolare non sono state verificate `/modello-didattico/`, `/universita-e-afam/`, `/vision/`, `/press/`, i singoli articoli `/news/`, e le sotto-pagine di `/ambassador/`) — una verifica completa richiede una scansione sistematica in fase di audit tecnico.

## 1. Pagine con form generico "Ulteriori informazioni / Contatta Edunext"

Campi: *Il tuo nome, La tua email, Ente/Istituto/Azienda (facoltativo), Il tuo messaggio, checkbox consenso privacy.*

| Pagina | URL | Note |
|---|---|---|
| Homepage | `https://edunext.eu/` | Form in fondo pagina, prima del footer |
| Scopri Edunext | `https://edunext.eu/scopri-edunext/` | Ancora `#form-contatto`, richiamata da 2 CTA in pagina ("ULTERIORI INFORMAZIONI", "ENTRA IN CONTATTO") |
| FAQ | `https://edunext.eu/faq-studenti/` | Titolo variante: "Vuoi ulteriori informazioni? Contatta Edunext" |

## 2. Pagine con form dedicato diverso

| Pagina | URL | Form | Campi |
|---|---|---|---|
| Ambassador | `https://edunext.eu/ambassador/` | Candidatura AMBASSADOR (ancora `#form-ambassador`) | Il tuo nome, La tua email, Istituto di provenienza, Il tuo messaggio (facoltativo), checkbox consenso privacy |

## 3. Pagine verificate SENZA form di contatto

| Pagina | URL |
|---|---|
| Corsi di Laurea (catalogo) | `https://edunext.eu/corsi-di-laurea/` |
| E-DAY | `https://edunext.eu/e-day/` |
| Il Progetto | `https://edunext.eu/il-progetto/` |
| Partners | `https://edunext.eu/partner-ab/` |

> [!CONSIGLIO] Prossimo passo
> Il form generico compare con lo stesso markup su almeno 3 pagine distinte (non solo in homepage): questo conferma che **non è un blocco di footer sitewide**, ma un componente inserito selettivamente per pagina. In fase di audit tecnico, verificare via ispezione DOM/ID se tutte le istanze del form generico condividono lo stesso `id`/selettore (necessario per un trigger GTM unico) o se richiedono trigger distinti per pagina.

## 4. Implicazioni per il Measurement Plan Dettagliato

I due form individuati (§1 e §2) hanno struttura di campi diversa e vanno distinti nell'evento `generate_lead` tramite il parametro `lead_type` (`informazioni_generiche` vs `candidatura_ambassador`) — vedi `[EDUNEXT-EU] measurement plan dettagliato 20260806` per il dettaglio dei parametri evento.

---

*Analisi basata su fetch statico di 7 pagine pubbliche del sito e non sostituisce un'ispezione DOM/audit runtime completa.*
