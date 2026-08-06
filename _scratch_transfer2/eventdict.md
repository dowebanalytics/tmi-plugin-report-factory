---
type: Event Dictionary
title: Piano Eventi Dettagliato — Data Layer
subtitle: Specifica tecnica eventi GA4/GTM — edunext.eu (primo sito della roadmap)
client: Edunext
eyebrow: Event Dictionary
target_url: https://edunext.eu/
period: Agosto 2026
version: "1.0"
date: "6 agosto 2026"
cover: full
profile: tecnico
---

> [!ATTENZIONE] Documento derivato
> Questo documento espande in dettaglio tecnico gli eventi già identificati nel Measurement Plan `[EDUNEXT-EU] measurement plan 20260805` (v1.5, versione interna). Riporta, per ciascun evento, **tutti i parametri** da passare tramite `dataLayer.push()`, con tipo, esempio di valore e note di implementazione. Copre esclusivamente edunext.eu (primo sito della roadmap).

## 1. Convenzioni generali

- **Meccanismo di invio:** tutti gli eventi passano tramite `dataLayer.push({ event: '{event_name}', ...parametri })` esplicito, intercettato da un Custom Event Trigger in GTM. Nessun affidamento a Enhanced Measurement o auto-event su selettori CSS.
- **Naming:** `snake_case` per nomi evento e parametri.
- **Parametri sempre presenti (impliciti, non ripetuti in ogni tabella):** `page_location`, `page_path`, `page_title` sono normalmente disponibili come variabili GTM integrate (`{{Page URL}}`, `{{Page Path}}`, `{{Page Title}}`) e possono essere aggiunti a qualunque tag come parametri comuni, senza necessità di includerli nel payload del singolo evento salvo dove specificato.
- **Tipi dato:** `string`, `number`, `boolean`. I valori enumerati sono indicati tra virgolette con elenco delle opzioni valide.
- **PII:** nessun parametro deve contenere email, nome o altri dati personali in chiaro (vedi §6, Consent Mode/GDPR nel Measurement Plan).

## 2. Dizionario eventi

### 2.1 `page_view`

**Tipo:** Custom (Enhanced Measurement disattivato) · **Trigger:** History Change / caricamento pagina, gestito via GTM (necessario per il comportamento SPA-like del filtro corsi in `/corsi-di-laurea/`)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `page_location` | string | `https://edunext.eu/corsi-di-laurea/` | Sì | `{{Page URL}}` |
| `page_referrer` | string | `https://www.google.com/` | Sì | `{{Referrer}}` |
| `page_title` | string | `Corsi di Laurea` | Sì | `{{Page Title}}` |
| `page_path` | string | `/corsi-di-laurea/` | Sì | dataLayer custom o `{{Page Path}}` |

### 2.2 `generate_lead` (conversione)

**Tipo:** Custom (evento raccomandato GA4) · **Trigger:** submit riuscito di un form contatto (conferma via risposta AJAX o redirect a pagina di ringraziamento — **non** sul click del bottone invio)

> [!NOTA] Due form distinti sul sito
> Individuati due form con struttura diversa: il form generico "Ulteriori informazioni/Contatta Edunext" (presente su più pagine) e il form "Candidatura Ambassador" (solo su `/ambassador/`). Il parametro `lead_type` distingue i due casi — vedi §5 per il dettaglio delle pagine.

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `form_id` | string | `form-contatto-generico` / `form-ambassador` | Sì | attributo `id`/`data-form-id` sul form |
| `form_name` | string | `Contatta Edunext` / `Candidatura Ambassador` | Sì | costante GTM o `data-form-name` |
| `lead_type` | string enum | `informazioni_generiche` / `candidatura_ambassador` | Sì | costante GTM associata a `form_id` |
| `page_path` | string | `/scopri-edunext/` | Sì | `{{Page Path}}` |
| `value` | number | `0` | No (da definire con cliente) | costante, solo se si valorizza l'evento per Google Ads |
| `currency` | string | `EUR` | No | costante, richiesto solo se `value` è presente |

### 2.3 `form_start`

**Tipo:** Custom · **Trigger:** focus sul primo campo del form (campo "Il tuo nome")

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `form_id` | string | `form-contatto-generico` | Sì | stesso valore di `generate_lead` |
| `form_name` | string | `Contatta Edunext` | Sì | stesso valore di `generate_lead` |
| `page_path` | string | `/scopri-edunext/` | Sì | `{{Page Path}}` |

### 2.4 `course_catalog_filter`

**Tipo:** Custom · **Trigger:** applicazione di un filtro su `/corsi-di-laurea/` (Tipologia, Università, Area Scientifica, Regione) — con debounce per evitare eventi multipli su digitazione/click rapidi

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `filter_type` | string enum | `tipologia` / `universita` / `area_scientifica` / `regione` | Sì | dataLayer custom dal componente filtro |
| `filter_value` | string | `Laurea Triennale` | Sì | dataLayer custom |
| `filter_action` | string enum | `add` / `remove` / `reset` | Sì | dataLayer custom |
| `active_filters_count` | number | `2` | No | dataLayer custom, utile per analisi di abbandono filtro |

### 2.5 `course_card_click`

**Tipo:** Custom · **Trigger:** click su una card corso nel catalogo (apertura scheda dettaglio)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `course_name` | string | `Ingegneria della Trasformazione Digitale` | Sì | attributo `data-course-name` sulla card |
| `course_class` | string | `L-8` | Sì | `data-course-class` |
| `course_level` | string enum | `Laurea Triennale` / `Laurea Magistrale` / `Master primo livello` / `Master secondo livello` / `Corso di Perfezionamento` / `Short Master` | Sì | `data-course-level` |
| `university` | string | `Università di Foggia` | Sì | `data-university` |
| `scientific_area` | string | `Informatica e Telecomunicazioni` | Sì | `data-area` |
| `region` | string | `Puglia` | Sì | `data-region` |
| `mode` | string enum | `Mista` / `Prevalentemente Telematica` / `Totalmente Telematica` | Sì | `data-mode` |

### 2.6 `course_external_click` (evento chiave)

**Tipo:** Custom · **Trigger:** click su "Vai alla pagina del corso" nella scheda di dettaglio (link esterno al sito dell'ateneo)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `course_name` | string | `Ingegneria della Trasformazione Digitale` | Sì | `data-course-name` |
| `course_class` | string | `L-8` | Sì | `data-course-class` |
| `university` | string | `Università di Foggia` | Sì | `data-university` |
| `scientific_area` | string | `Informatica e Telecomunicazioni` | Sì | `data-area` |
| `destination_domain` | string | `www.unifg.it` | Sì | estratto da `link_url` via variabile GTM (Regex/URL) |
| `link_url` | string | `https://www.unifg.it/it/studiare/...` | Sì | `{{Click URL}}` |

### 2.7 `portal_click`

**Tipo:** Custom · **Trigger:** click su link verso uno dei 6 sottodomini (LEARN, PRO, OPEN, ONAIR, KB, Passport)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `portal_name` | string enum | `LEARN` / `PRO` / `OPEN` / `ONAIR` / `KB` / `PASSPORT` | Sì | estratto da `link_url` via lookup table GTM |
| `link_url` | string | `https://learn.edunext.eu/` | Sì | `{{Click URL}}` |
| `link_location` | string enum | `header` / `footer` / `homepage_hero` / `homepage_piattaforme` | No (consigliato) | posizione del link nel DOM, da valorizzare via variabile custom |

### 2.8 `phone_click`

**Tipo:** Custom · **Trigger:** click sul numero di telefono (header, `tel:` link)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `phone_number` | string | `+390522522521` | Sì | `{{Click URL}}` (estratto da `tel:`) |
| `link_location` | string | `header` | No | posizione nel DOM |

### 2.9 `email_click`

**Tipo:** Custom · **Trigger:** click su indirizzo email

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `link_location` | string | `footer` | Sì | posizione nel DOM |
| `email_obfuscated` | boolean | `true` | No | indica se il link passa da Cloudflare email-protection |

> [!NOTA] Verifica necessaria in audit
> L'indirizzo email in footer risulta offuscato tramite Cloudflare email-protection (`/cdn-cgi/l/email-protection`): il click potrebbe non essere intercettabile in modo affidabile con un trigger standard su `mailto:`. Da verificare tecnicamente in fase di audit — se confermato, l'evento `email_click` andrà agganciato al click sull'elemento contenitore, non sull'href.

### 2.10 `social_click`

**Tipo:** Custom · **Trigger:** click su icona social (header o footer)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `social_network` | string enum | `facebook` / `instagram` / `youtube` / `linkedin` / `telegram` / `whatsapp` | Sì | estratto da `link_url` via lookup table |
| `link_url` | string | `https://www.instagram.com/edunext_eu` | Sì | `{{Click URL}}` |
| `link_location` | string enum | `header` / `footer` | No | posizione nel DOM |

### 2.11 `news_article_click`

**Tipo:** Custom · **Trigger:** click su card news (homepage o listing `/news/`)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `article_title` | string | `EDUNEXT E-DAYS – presentazione corsi di Laurea` | Sì | `data-article-title` sulla card |
| `article_category` | string enum | `Eventi` / `Formazione` / `Multimedia` | No | `data-article-category`, se disponibile |
| `link_location` | string enum | `homepage` / `listing` | No | pagina di provenienza del click |

### 2.12 `video_start` / `video_progress` / `video_complete`

**Tipo:** Custom (sostituisce Enhanced Measurement) · **Trigger:** listener custom su player video (YouTube API per contenuti embed, listener HTML5 `<video>` per i file `.mp4` autoplay in homepage/scopri-edunext)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `video_title` | string | `homepage-v2-WEB` / `edunext-cities` | Sì | nome file o titolo YouTube |
| `video_provider` | string enum | `html5` / `youtube` | Sì | in base al player |
| `video_percent` | number | `25` / `50` / `75` / `100` | Solo per `video_progress`/`video_complete` | calcolato dal listener |
| `video_duration` | number | `42` (secondi) | No | da player API |
| `video_current_time` | number | `10` (secondi) | No | da player API |
| `video_autoplay` | boolean | `true` | No (consigliato) | per escludere autoplay silenzioso dal conteggio conversioni/engagement (vedi nota su false positive già presente nel Measurement Plan) |

### 2.13 `scroll_depth`

**Tipo:** Custom (sostituisce Enhanced Measurement) · **Trigger:** scroll listener via GTM, soglie configurabili

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `scroll_depth_threshold` | number enum | `25` / `50` / `75` / `90` | Sì | calcolato dal listener |
| `page_path` | string | `/corsi-di-laurea/` | Sì | `{{Page Path}}` |

### 2.14 `file_download`

**Tipo:** Custom (sostituisce Enhanced Measurement) · **Trigger:** click su link a file (estensioni: pdf, doc, docx, xls, xlsx, zip — da confermare quali tipi di file sono effettivamente presenti in audit)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `file_extension` | string | `pdf` | Sì | estratto da `link_url` |
| `file_name` | string | `guida-iscrizioni-edunext.pdf` | Sì | estratto da `link_url` |
| `link_url` | string | `https://edunext.eu/wp-content/uploads/.../guida.pdf` | Sì | `{{Click URL}}` |

### 2.15 `eday_registration`

**Tipo:** Custom (se presente un form dedicato — da confermare in audit: la pagina `/e-day/` attualmente linka ai video di presentazione corso per corso, non è stato individuato un form di iscrizione dedicato in fase di analisi statica)

| Parametro | Tipo | Esempio | Obbligatorio | Fonte |
|---|---|---|---|---|
| `event_name_eday` | string | `EDUNEXT E-DAYS 2026` | Sì | costante o dataLayer dalla pagina evento |
| `event_date` | string | `2026-09-15` (formato ISO 8601) | Sì | costante o dataLayer |
| `course_related` | string | `Ingegneria della Trasformazione Digitale` | No | se l'iscrizione parte da un video/corso specifico |

> [!ATTENZIONE] Evento da confermare
> A differenza degli altri 14 eventi, `eday_registration` non ha un trigger confermato sul sito attuale: la pagina `/e-day/` espone solo link a video di presentazione (`Apri il video`, che aprono `openmedia.edunext.eu`) e non un form di iscrizione visibile nell'analisi statica. Da verificare in audit se esiste un meccanismo di registrazione (anche esterno, es. Zoom/Eventbrite) prima di implementare questo evento.

## 3. Custom Dimensions/Metrics da registrare in GA4

GA4 richiede la registrazione esplicita dei parametri evento come Custom Dimension (testo) o Custom Metric (numero) per poterli usare in report ed esplorazioni — il limite standard è 50 custom dimension e 50 custom metric a livello di property. Priorità di registrazione consigliata (parametri usati per segmentazione/analisi, non solo per debug):

| Parametro | Ambito | Priorità |
|---|---|---|
| `course_name` | Evento | Alta — driver principale di analisi corso |
| `university` | Evento | Alta |
| `scientific_area` | Evento | Alta |
| `course_class` | Evento | Media |
| `course_level` | Evento | Media |
| `region` | Evento | Media |
| `mode` | Evento | Bassa |
| `portal_name` | Evento | Alta — driver principale funnel cross-portale |
| `lead_type` | Evento | Alta — distingue i due form |
| `form_id` / `form_name` | Evento | Media |
| `filter_type` / `filter_value` | Evento | Media — analisi utilizzo filtri |
| `destination_domain` | Evento | Media |
| `video_title` | Evento | Bassa |
| `social_network` | Evento | Bassa |

I parametri non elencati (`page_path`, `link_url`, `phone_number`, ecc.) restano disponibili in DebugView ed Esplorazioni via parametro libero, ma non richiedono necessariamente una Custom Dimension dedicata salvo esigenze di reportistica ricorrente.

## 4. Analisi sito: pagine con form di contatto

Analisi statica condotta su 7 pagine di edunext.eu. **Non è un'analisi esaustiva di tutte le pagine del sito** (in particolare non sono state verificate `/modello-didattico/`, `/universita-e-afam/`, `/vision/`, `/press/`, i singoli articoli `/news/`, e le sotto-pagine di `/ambassador/`) — una verifica completa richiede una scansione sistematica in fase di audit tecnico.

### 4.1 Pagine con form generico "Ulteriori informazioni / Contatta Edunext"

Campi: *Il tuo nome, La tua email, Ente/Istituto/Azienda (facoltativo), Il tuo messaggio, checkbox consenso privacy.*

| Pagina | URL | Note |
|---|---|---|
| Homepage | `https://edunext.eu/` | Form in fondo pagina, prima del footer |
| Scopri Edunext | `https://edunext.eu/scopri-edunext/` | Ancora `#form-contatto`, richiamata da 2 CTA in pagina ("ULTERIORI INFORMAZIONI", "ENTRA IN CONTATTO") |
| FAQ | `https://edunext.eu/faq-studenti/` | Titolo variante: "Vuoi ulteriori informazioni? Contatta Edunext" |

### 4.2 Pagine con form dedicato diverso

| Pagina | URL | Form | Campi |
|---|---|---|---|
| Ambassador | `https://edunext.eu/ambassador/` | Candidatura AMBASSADOR (ancora `#form-ambassador`) | Il tuo nome, La tua email, Istituto di provenienza, Il tuo messaggio (facoltativo), checkbox consenso privacy |

### 4.3 Pagine verificate SENZA form di contatto

| Pagina | URL |
|---|---|
| Corsi di Laurea (catalogo) | `https://edunext.eu/corsi-di-laurea/` |
| E-DAY | `https://edunext.eu/e-day/` |
| Il Progetto | `https://edunext.eu/il-progetto/` |
| Partners | `https://edunext.eu/partner-ab/` |

> [!CONSIGLIO] Prossimo passo
> Il form generico compare con lo stesso markup su almeno 3 pagine distinte (non solo in homepage): questo conferma che **non è un blocco di footer sitewide**, ma un componente inserito selettivamente per pagina. In fase di audit tecnico, verificare via ispezione DOM/ID se tutte le istanze del form generico condividono lo stesso `id`/selettore (necessario per un trigger GTM unico) o se richiedono trigger distinti per pagina.

---

*Documento tecnico derivato dal Measurement Plan `[EDUNEXT-EU] measurement plan 20260805` (v1.5). L'analisi delle pagine con form (§4) è basata su fetch statico di 7 pagine pubbliche del sito e non sostituisce un'ispezione DOM/audit runtime completa.*
