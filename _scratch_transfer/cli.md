---
type: Measurement Plan
title: Measurement Plan — Edunext
subtitle: Piano di misurazione GA4 / GTM — edunext.eu (primo sito della roadmap)
client: Edunext
eyebrow: Measurement Plan
target_url: https://edunext.eu/
period: Agosto 2026
version: "1.4"
date: "5 agosto 2026"
cover: full
profile: tecnico
---

> [!ATTENZIONE] Ambito di questo documento: primo sito di una roadmap
> Questo piano di misurazione copre **edunext.eu**, il primo sito su cui si lavora. Il progetto include altri 4 siti in ambito di implementazione (LEARN, PRO, OPEN, ONAIR), ciascuno con **container GTM e presumibilmente property GA4 distinte e indipendenti** (confermato dal cliente): **verranno affrontati anch'essi, un sito alla volta**, non in parallelo. KB e Passport sono invece **fuori ambito**: compaiono solo come destinazioni di click, senza implementazione dedicata. Ogni sito in ambito avrà il proprio piano di misurazione dedicato quando arriverà il suo turno nella roadmap.

## 1. Contesto e obiettivi di business

Edunext è un Digital Education Hub: la rete aggrega **35 atenei italiani** (+ 5 AFAM) e **45 corsi di laurea/master** in modalità blended/telematica (modello ECOBI/BIP). L'hub **edunext.eu** è il punto di ingresso principale — vetrina, catalogo corsi, lead generation, news — e instrada il traffico verso 6 sottodomini applicativi, di cui 4 in coda nella roadmap di implementazione dopo questo primo piano (KB e Passport restano fuori ambito):

| Portale (prossime fasi della roadmap) | URL | Ambito progetto |
|---|---|---|
| LEARN | learn.edunext.eu | In ambito — implementazione tracking prevista |
| PRO | pro.edunext.eu | In ambito — implementazione tracking prevista |
| OPEN | open.edunext.eu | In ambito — implementazione tracking prevista |
| ONAIR | onair.edunext.eu | In ambito — implementazione tracking prevista |
| KB | kb.edunext.eu | Fuori ambito — solo destinazione di click, nessuna implementazione |
| Passport | passport.edunext.eu | Fuori ambito — solo destinazione di click, nessuna implementazione |

> [!NOTA] Perimetro di implementazione del progetto
> Il progetto copre l'implementazione del tracking su 5 siti in totale: edunext.eu (questo documento) + LEARN, PRO, OPEN, ONAIR (roadmap successiva). KB e Passport sono esclusi dall'implementazione — compaiono nel piano solo come destinazioni dell'evento `portal_click`, ma non riceveranno container GTM configurati né misurazione dedicata in questo progetto.

In questo primo documento, questi portali compaiono **solo come destinazioni di click in uscita da edunext.eu**: la loro misurazione interna sarà oggetto dei rispettivi piani, quando verrà il loro turno.

**GTM container di edunext.eu:** `GTM-PTWQRK9N`, dedicato all'hub. Confermato dal cliente: ogni sito/sottodominio ha un container GTM proprio — quindi la misurazione qui descritta riguarda solo lo stream/property GA4 associato a `GTM-PTWQRK9N`.

### Obiettivi di business (ipotesi da validare con il cliente)

1. **Lead generation** — raccogliere contatti qualificati (studenti prospect, aziende/enti partner) tramite il form "Ulteriori informazioni" in home e pagine corso.
2. **Discovery-to-application funnel** — portare l'utente dal catalogo corsi (filtro per tipologia/università/area/regione) alla pagina del singolo ateneo per l'immatricolazione (evento di **uscita verso dominio esterno**, non tracciabile oltre l'handoff).
3. **Instradamento verso i portali applicativi** — misurare (lato edunext.eu) quanto traffico viene generato verso LEARN/PRO/OPEN/ONAIR (in ambito) e KB/Passport (fuori ambito, solo destinazione), senza entrare nel merito di cosa succede una volta atterrati lì.
4. **Brand awareness / content engagement** — news, E-DAYS, podcast ONAIR (contenuti ospitati su edunext.eu).
5. **Partnership/istituzionale** — sezione partner (55 partner istituzionali, 6 regioni, CNR, INDIRE).

> Da validare in kickoff: quali di questi obiettivi hanno una KPI economica diretta (es. costo per iscrizione influenzata) e quali sono puramente di awareness/istituzionali.

## 2. KPI primari e secondari

| Livello | KPI | Fonte |
|---|---|---|
| North Star (proxy) | Click su "Vai alla pagina del corso" (uscita verso sito ateneo) per corso/università/area | GA4 evento custom (`course_external_click`) + Outbound click nativo |
| Primario | Invii form contatto (lead) | GA4 conversione |
| Primario | Click verso portali in ambito (LEARN/PRO/OPEN/ONAIR) da hub | GA4 evento custom (`portal_click`) + Outbound click nativo |
| Secondario | Utilizzo filtri catalogo corsi (engagement funnel) | GA4 evento custom |
| Secondario | Iscrizioni/interazioni E-DAYS | GA4 evento custom + eventuale form dedicato |
| Secondario | Engagement contenuti News/Podcast | GA4 evento custom (scroll, video — vedi §4) |
| Secondario | Tempo di permanenza in pagina | GA4 evento custom via GTM (`time_on_page`) |
| Diagnostico | Bounce/engagement rate su landing da paid (se attive campagne Google/Meta Ads) | GA4 |

## 3. Struttura del sito e mappa eventi per sezione

### 3.1 Homepage
- Hero CTA multiple ("Scopri l'offerta formativa", "Scopri Edunext", link ai 5 portali)
- Video autoplay (mp4 homepage + mp4 "edunext-cities")
- Sezione News (3 card + link "tutte le news")
- Blocco statistiche (35 università, 45 corsi, 5 AFAM, 25.000 docenti, 700.000 studenti) — non tracciabile se statico, valutare se interattivo
- Form contatto: Nome, Email, Ente/Istituto (opzionale), Messaggio, checkbox privacy

### 3.2 Catalogo corsi (`/corsi-di-laurea/`)
- Filtro interattivo lato client (Tipologia, Università, Area Scientifica, Regione) — probabile componente JS/React, verificare se aggiorna URL (query string) o solo DOM
- Card corso → apertura scheda dettaglio (probabile modale o pagina, da verificare in fase tecnica)
- CTA "Vai alla pagina del corso" → **link esterno al sito dell'ateneo**, rilevato sia da Outbound click nativo GA4 sia da evento custom `course_external_click` (con parametri corso/università)

### 3.3 Click-through verso i portali applicativi (misurati solo fino al click)
- Link dall'hub verso i 6 sottodomini (4 in ambito di implementazione + KB/Passport come sole destinazioni): rilevati sia da Outbound click nativo GA4 sia da evento custom `portal_click`. Ciò che avviene dopo l'atterraggio è materia del piano dedicato a quel portale, quando sarà il suo turno in roadmap — per KB e Passport non è previsto un piano dedicato.

### 3.4 News/Eventi/E-DAYS
- Lista articoli, categorie (Eventi, Formazione, Multimedia)
- Pagina E-DAYS con presumibile iscrizione evento

### 3.5 Footer/Social
- Link social (Facebook, Instagram, YouTube, LinkedIn, Telegram, WhatsApp Channel)
- Link telefono (click-to-call)
- Email (offuscata via Cloudflare email-protection — verificare tracciamento click)

## 4. Piano eventi GA4 (dettaglio)

Convenzione naming: `snake_case`. Gli eventi si riferiscono esclusivamente a interazioni su edunext.eu.

> [!ATTENZIONE] Enhanced Measurement: disattivata, tranne per i click in uscita
> In GA4 resta **disattivata l'Enhanced Measurement** per page changes, scroll, site search, video engagement e file download: questi eventi sono implementati **in modalità custom via GTM** (`dataLayer.push()` + trigger dedicati). Il rilevamento generico dei **click in uscita (Outbound click)** resta **nativo e automatico di GA4** — ma in aggiunta, non in sostituzione, restano attivi anche gli **eventi custom arricchiti** (`course_external_click`, `portal_click`) per catturare parametri come `course_name` e `university` che il rilevamento nativo non fornisce. Anche il **tempo di permanenza in pagina** è custom via GTM, non affidato al tracciamento automatico di GA4.

| Evento | Tipo | Trigger | Parametri principali |
|---|---|---|---|
| `page_view` | Custom (Enhanced Measurement disattivato) | History Change / evento SPA su filtro corsi, gestito via GTM | page_location, page_referrer, page_title |
| `generate_lead` | Custom (conversione) | Submit riuscito form contatto homepage | form_id, form_name, lead_type |
| `form_start` | Custom | Focus primo campo form contatto | form_id |
| `course_catalog_filter` | Custom | Applicazione filtro catalogo | filter_type, filter_value |
| `course_card_click` | Custom | Click su card corso | course_name, course_class, university, scientific_area, region, mode |
| Click in uscita (generico) | GA4 automatico (Outbound click — Enhanced Measurement) | Click su qualsiasi link esterno al dominio edunext.eu | link_url, link_domain, outbound |
| `course_external_click` | Custom, **in aggiunta** al rilevamento nativo | Click "Vai alla pagina del corso" | course_name, university, destination_domain, link_url |
| `portal_click` | Custom, **in aggiunta** al rilevamento nativo | Click verso sottodominio (LEARN/PRO/OPEN/ONAIR/KB/Passport) | portal_name, link_url |
| `time_on_page` | Custom via GTM (non Enhanced Measurement) | Timer JS su soglie di permanenza, gestito via GTM | time_threshold, page_path |
| `phone_click` | Custom | Click numero telefono | phone_number |
| `email_click` | Custom | Click email (se non offuscata) | — |
| `social_click` | Custom | Click icone social | social_network, link_url |
| `news_article_click` | Custom | Click card news | article_title, article_category |
| `video_start` / `video_progress` / `video_complete` | Custom (sostituisce Enhanced Measurement) | Listener custom su player video (YouTube API / HTML5), non Enhanced Measurement | video_title, video_percent |
| `scroll_depth` | Custom (sostituisce Enhanced Measurement) | Scroll listener custom via GTM, soglie configurabili (es. 25/50/75/90%) | scroll_depth_threshold, page_path |
| `file_download` | Custom (sostituisce Enhanced Measurement) | Click listener custom su link file (non Enhanced Measurement) | file_extension, file_name |
| `eday_registration` | Custom (se presente) | Submit iscrizione E-DAY | event_name_eday, event_date |

> [!NOTA] Perché sia il nativo che il custom sui click in uscita
> Il rilevamento nativo GA4 (`outbound click`) garantisce una copertura di base senza configurazione, utile come rete di sicurezza. Gli eventi custom (`course_external_click`, `portal_click`) restano necessari per l'attribuzione per corso/ateneo/portale, che il rilevamento nativo non fornisce. I due meccanismi coesistono: in fase di analisi in GA4 andrà tenuto presente che uno stesso click in uscita può generare sia l'evento nativo sia quello custom.

## 5. Note architetturali e roadmap multi-sito

Il cliente ha confermato che ogni sito della rete (hub + 6 sottodomini) ha un **container GTM dedicato**. Questo primo piano copre solo edunext.eu; i 4 siti in ambito (LEARN, PRO, OPEN, ONAIR) seguiranno uno alla volta — KB e Passport restano fuori ambito di implementazione:

- Non è necessario configurare cross-domain measurement/linker per **questo** piano: tutte le interazioni misurate restano all'interno di `edunext.eu`, un singolo dominio, una singola property GA4 associata a `GTM-PTWQRK9N`.
- **Confermato: verrà attivata anche una property GA4 di tipo Rollup**, che aggrega i dati di tutti i domini della rete (edunext.eu e gli altri, inclusi presumibilmente KB e Passport). La property di edunext.eu confluirà in questa Rollup: nessuna azione aggiuntiva richiesta lato container `GTM-PTWQRK9N`, ma da tenere presente in fase di reporting — la Rollup aggrega metriche a livello di rete, non sostituisce l'eventuale cross-domain linker per l'attribuzione di sessione tra siti.
- Il click in uscita verso un portale o verso il sito di un ateneo è l'**ultimo evento misurabile** in questo documento: cosa succede dopo l'uscita da edunext.eu sarà materia del piano dedicato a quel portale.
- Quando si affronterà il sito successivo in roadmap, si valuterà se serve un cross-domain linker tra i due (o più) siti già coperti, oppure se le property GA4 restano volutamente separate.
- Il naming convention di GTM (§6) e la logica descritta in §4 andranno replicati identici su ogni container, per coerenza tra i siti quando la roadmap procede.

> [!CONSIGLIO] Prossimo sito in roadmap
> Quando si passa al sito successivo (tra LEARN, PRO, OPEN, ONAIR), richiedere al cliente il relativo GTM Container ID e la property/stream GA4 associata prima di iniziare l'audit tecnico di quel sito. KB e Passport non richiedono questo passaggio, essendo fuori ambito.

## 6. Naming convention GTM (proposta) — container edunext.eu

Convenzione applicabile al container `GTM-PTWQRK9N` (hub edunext.eu), da replicare identica sui container dei siti successivi in roadmap:

- **Tag:** `GA4 - Event - {event_name}` (es. `GA4 - Event - course_catalog_filter`)
- **Trigger:** `CE - {event_name}` (Custom Event) / `Click - {descrizione}` / `Form - {descrizione}` / `Scroll - {descrizione}` / `Video - {descrizione}`
- **Variabili dataLayer:** `DLV - {parametro}` (es. `DLV - course_name`, `DLV - university`)
- **Variabili costanti:** `CONST - GA4 Measurement ID`, `CONST - GTM Container ID`

Gli eventi custom passano tramite `dataLayer.push()` esplicito. I click in uscita restano affidati alla rilevazione nativa GA4, senza tag/trigger dedicati.

---

*Documento preliminare basato su analisi statica del sito pubblico edunext.eu (/corsi-di-laurea/). Primo di una serie di piani di misurazione per la rete Edunext, sviluppati un sito alla volta.*
