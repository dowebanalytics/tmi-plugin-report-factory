---
type: Measurement Plan
title: Measurement Plan — Edunext (Ecosistema)
subtitle: Piano di misurazione GA4 / GTM — Hub + 6 sottodomini, 7 container separati
client: Edunext
eyebrow: Measurement Plan · Ecosistema completo
target_url: https://edunext.eu/
period: Agosto 2026
version: "1.1"
date: "5 agosto 2026"
cover: full
profile: tecnico
---

## 1. Contesto e obiettivi di business

Edunext è un Digital Education Hub: la rete aggrega **35 atenei italiani** (+ 5 AFAM) e **45 corsi di laurea/master** in modalità blended/telematica (modello ECOBI/BIP), distribuiti su un ecosistema di **6 sottodomini funzionali**:

| Portale | URL | Ambito progetto |
|---|---|---|
| Hub istituzionale | edunext.eu | **In ambito** — sito principale |
| LEARN | learn.edunext.eu | **In ambito** — implementazione tracking prevista |
| PRO | pro.edunext.eu | **In ambito** — implementazione tracking prevista |
| OPEN | open.edunext.eu | **In ambito** — implementazione tracking prevista |
| ONAIR | onair.edunext.eu | **In ambito** — implementazione tracking prevista |
| KB | kb.edunext.eu | Fuori ambito — solo destinazione di click, nessuna implementazione |
| Passport | passport.edunext.eu | Fuori ambito — solo destinazione di click, nessuna implementazione |

> [!NOTA] Perimetro di implementazione del progetto
> Il progetto copre l'implementazione del tracking su **5 siti**: edunext.eu (principale) + LEARN, PRO, OPEN, ONAIR. **KB e Passport sono esclusi dall'implementazione** — compaiono nel piano solo come destinazioni dell'evento `portal_click` quando un utente clicca verso di loro da uno degli altri siti, ma non riceveranno container GTM configurati né misurazione dedicata in questo progetto.

> [!ATTENZIONE] Confermato dal cliente: 7 container GTM separati
> GTM container rilevato in homepage: `GTM-PTWQRK9N`, specifico dell'hub edunext.eu. Ogni sito/sottodominio ha un **container GTM dedicato** (non un container unico condiviso) — quindi presumibilmente anche stream/proprietà GA4 distinte per portale. Punto architetturale che ridefinisce l'intero §5 (cross-domain) e la struttura di governance dei container in §7.

### Obiettivi di business (ipotesi da validare con il cliente)

1. **Lead generation** — raccogliere contatti qualificati (studenti prospect, aziende/enti partner) tramite il form "Ulteriori informazioni" in home e pagine corso.
2. **Discovery-to-application funnel** — portare l'utente dal catalogo corsi (filtro per tipologia/università/area/regione) alla pagina del singolo ateneo per l'immatricolazione (evento di **uscita verso dominio esterno**, non tracciabile oltre l'handoff).
3. **Cross-portal engagement** — instradare il traffico dall'hub verso i portali applicativi (LEARN per iscritti, PRO/OPEN per formazione aperta, ONAIR per contenuti editoriali).
4. **Brand awareness / content engagement** — news, E-DAYS, podcast ONAIR.
5. **Partnership/istituzionale** — sezione partner (55 partner istituzionali, 6 regioni, CNR, INDIRE).

> Da validare in kickoff: quali di questi obiettivi hanno una KPI economica diretta (es. costo per iscrizione influenzata) e quali sono puramente di awareness/istituzionali.

---

## 2. KPI primari e secondari

| Livello | KPI | Fonte |
|---|---|---|
| North Star (proxy) | Click su "Vai alla pagina del corso" (uscita verso sito ateneo) per corso/università/area | GA4 evento custom |
| Primario | Invii form contatto (lead) | GA4 conversione |
| Primario | Click verso portali in ambito (LEARN/PRO/OPEN/ONAIR) da hub | GA4 evento custom |
| Secondario | Utilizzo filtri catalogo corsi (engagement funnel) | GA4 evento custom |
| Secondario | Iscrizioni/interazioni E-DAYS | GA4 evento custom + eventuale form dedicato |
| Secondario | Engagement contenuti News/Podcast | GA4 evento standard (scroll, video) |
| Diagnostico | Bounce/engagement rate su landing da paid (se attive campagne Google/Meta Ads) | GA4 |

---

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
- CTA "Vai alla pagina del corso" → **link esterno al sito dell'ateneo** (uscita di dominio, evento chiave per attribuzione valore)

### 3.3 Portali esterni (sottodomini)
- Click-through da hub verso i 6 sottodomini
- Su ciascun sottodominio, misurazione demandata al proprio setup (LMS/piattaforma) — verificare se già esiste GA4 property dedicata o condivisa

### 3.4 News/Eventi/E-DAYS
- Lista articoli, categorie (Eventi, Formazione, Multimedia)
- Pagina E-DAYS con presumibile iscrizione evento

### 3.5 Footer/Social
- Link social (Facebook, Instagram, YouTube, LinkedIn, Telegram, WhatsApp Channel)
- Link telefono (click-to-call)
- Email (offuscata via Cloudflare email-protection — verificare tracciamento click)

---

## 4. Piano eventi GA4 (dettaglio)

Convenzione naming: `snake_case`. Tutti gli eventi sono custom, prefissati per dominio funzionale.

> [!ATTENZIONE] Nessun evento standard/Enhanced Measurement
> In GA4 sarà **disattivata l'Enhanced Measurement** (page changes, scroll, outbound click, site search, video engagement, file download) su ciascuno dei 7 container. **Tutti** gli eventi sono implementati **esclusivamente in modalità custom via GTM** (`dataLayer.push()` + trigger dedicati), per pieno controllo su naming, parametri, soglie e deduplicazione, replicato identico su ogni sito della rete.

| Evento | Tipo | Trigger | Parametri principali |
|---|---|---|---|
| `page_view` | Custom (Enhanced Measurement disattivato) | History Change / evento SPA su filtro corsi, gestito via GTM | page_location, page_referrer, page_title |
| `generate_lead` | Custom (conversione) | Submit riuscito form contatto homepage | form_id, form_name, lead_type |
| `form_start` | Custom | Focus primo campo form contatto | form_id |
| `course_catalog_filter` | Custom | Applicazione filtro catalogo | filter_type, filter_value |
| `course_card_click` | Custom | Click su card corso | course_name, course_class, university, scientific_area, region, mode |
| `course_external_click` (evento chiave) | Custom | Click "Vai alla pagina del corso" | course_name, university, destination_domain, link_url |
| `portal_click` | Custom | Click verso sottodominio | portal_name, link_url |
| `phone_click` | Custom | Click numero telefono | phone_number |
| `email_click` | Custom | Click email (se non offuscata) | — |
| `social_click` | Custom | Click icone social | social_network, link_url |
| `news_article_click` | Custom | Click card news | article_title, article_category |
| `video_start` / `video_progress` / `video_complete` | Custom (sostituisce Enhanced Measurement) | Listener custom su player video (YouTube API / HTML5) | video_title, video_percent |
| `scroll_depth` | Custom (sostituisce Enhanced Measurement) | Scroll listener custom via GTM, soglie configurabili (es. 25/50/75/90%) | scroll_depth_threshold, page_path |
| `file_download` | Custom (sostituisce Enhanced Measurement) | Click listener custom su link file | file_extension, file_name |
| `eday_registration` | Custom (se presente) | Submit iscrizione E-DAY | event_name_eday, event_date |

---

## 5. Cross-domain measurement e property Rollup — 5 container GTM in ambito, 7 siti totali

**Confermato: ogni sito della rete (i 7 domini) ha un container GTM dedicato.** Di questi, **solo 5 rientrano nel perimetro di implementazione del progetto** (edunext.eu, LEARN, PRO, OPEN, ONAIR); KB e Passport restano con i loro container esistenti ma non vengono toccati da questo lavoro. Questo cambia l'approccio rispetto a un container unico condiviso:

1. **Non è un problema di sottodomini "stesso sito"** — con container separati, con ogni probabilità anche gli **stream/proprietà GA4 sono distinti per portale** (ipotesi da confermare in audit: potrebbero comunque confluire nella stessa property GA4 con stream multipli, oppure essere property GA4 completamente separate). Questo va verificato per ciascuno dei 5 siti in ambito prima di disegnare la logica di attribuzione.
2. **Confermato: verrà attivata anche una property GA4 di tipo Rollup, che aggrega i dati di tutti i domini della rete** (presumibilmente inclusi KB e Passport, non solo i 5 in ambito di implementazione). Questo risolve la questione del funnel end-to-end senza richiedere consolidamento delle property individuali o cross-domain linker: ogni sito mantiene la propria property GA4 indipendente, e la Rollup fornisce una vista aggregata cross-dominio per reportistica e confronti a livello di rete. La Rollup **non sostituisce** il cross-domain linker per l'attribuzione di sessione: aggrega metriche ed eventi a livello di reporting, ma non unifica `client_id`/sessioni tra domini — se in futuro serve ricostruire il **percorso individuale** di un utente tra hub e portale (funnel di sessione, non solo metriche aggregate), resta comunque necessario valutare cross-domain measurement + linker come descritto sopra. Da verificare in audit: quali property GA4 dei 5 siti in ambito (e opzionalmente KB/Passport) sono già collegate alla Rollup, e se la configurazione è coerente con le dimensioni/metriche custom definite in questo piano (es. `university`, `course_mode`).
3. **Governance dei 5 container in ambito**: con container indipendenti, il rischio concreto è la **deriva di naming convention** tra i team/portali (§7 va applicato in modo identico su tutti e 5, non solo sull'hub). Da verificare in audit chi ha accesso/gestisce ciascun container (stesso team DO/TMI o fornitori diversi per portale). I container di KB e Passport restano fuori da questa governance, essendo fuori ambito.
4. Se `passport.edunext.eu` è un sistema di **SSO/identity**, valutare se generare un `user_id` condiviso da propagare sui container dei 5 siti in ambito per unire le sessioni pre/post login (User-ID feature GA4) — indipendente dalla Rollup, che resta un livello di reporting aggregato. L'eventuale integrazione tecnica con Passport stesso resta comunque fuori ambito di implementazione.
5. Documentare in Notion/Obsidian (`tracking-unleashed`) l'architettura reale (elenco dei container ID dei 5 siti in ambito, property GA4 associate, configurazione della property Rollup, owner) una volta confermata via ispezione tecnica (richiede audit — vedi §8).

> [!CONSIGLIO] Azione consigliata
> Richiedere al cliente l'elenco dei 5 GTM Container ID in ambito (edunext.eu, LEARN, PRO, OPEN, ONAIR), delle relative property/stream GA4, e i dettagli della property Rollup (quali source property sono collegate) prima dell'audit tecnico, per non dover ispezionare ciascun sito "alla cieca". Non è necessario richiedere gli stessi dettagli per KB e Passport, essendo fuori ambito di implementazione (anche se potrebbero comunque confluire nella Rollup).

---

## 6. Consent Mode v2 / GDPR

Il sito espone un banner cookie con categorie **Funzionale / Preferenze / Statistiche / Marketing** — pattern compatibile con CMP basata su TCF (compare menzione "{vendor_count} fornitori" e link a cookiedatabase.org/tcf, tipico di Cookiebot o Complianz, **non Iubenda** come da standard TMI: da verificare in fase tecnica, potrebbe essere necessario proporre migrazione a Iubenda per allineamento a knowledge base).

Requisiti da verificare in audit (secondo framework standard):
- Default consent **denied** per `ad_storage`, `analytics_storage`, `ad_user_data`, `ad_personalization` prima dell'interazione con il banner;
- Nessun tag GA4/Ads/Meta firing pre-consenso (event snooping);
- Comportamento del filtro corsi (che genera eventi ad ogni interazione) rispetto al consenso — se `analytics_storage` è negato, gli eventi vanno comunque in modalità cookieless (Consent Mode v2 già gestisce ping modellati, ma va confermato il deploy corretto);
- Il **form contatto** raccoglie PII (nome, email, ente): il campo `email` **non deve mai** finire in `page_location`, custom dimension o parametro evento — solo `generate_lead` senza PII nei parametri.

> [!NOTA] Verifica richiede audit runtime
> Questo punto (identificazione CMP reale + verifica consensi) richiede un audit runtime, non è deducibile dal solo HTML statico. Consiglio: eseguire subito dopo la validazione di questo piano con `gtm-quick-checkup` o `ga4-runtime-tracking-infrastructure-auditor`.

---

## 7. Naming convention GTM (proposta) — valida per i 5 container in ambito

Con **5 container GTM in ambito di implementazione** (edunext.eu, LEARN, PRO, OPEN, ONAIR — KB e Passport esclusi), la convenzione di naming deve essere identica su ciascuno per garantire coerenza in fase di audit/manutenzione, aggiungendo un riferimento al sito nel nome del **workspace/container** (non nell'ID, che resta assegnato da Google):

- **Nome container (interno/documentale):** `EDUNEXT - {SITO}` (es. `EDUNEXT - HUB`, `EDUNEXT - LEARN`, `EDUNEXT - PRO`, `EDUNEXT - OPEN`, `EDUNEXT - ONAIR`) — nessuna convenzione da definire per KB/Passport, fuori ambito
- **Tag:** `GA4 - Event - {event_name}` (es. `GA4 - Event - course_external_click`)
- **Trigger:** `CE - {event_name}` (Custom Event) / `Click - {descrizione}` / `Form - {descrizione}`
- **Variabili dataLayer:** `DLV - {parametro}` (es. `DLV - course_name`, `DLV - university`)
- **Variabili costanti:** `CONST - GA4 Measurement ID`, `CONST - GTM Container ID` — valorizzate per sito, stesso nome variabile su tutti e 5 i container per facilitare export/import di configurazioni comuni (es. blocco Consent Mode replicato identico ovunque)

Tutti gli eventi custom devono passare tramite `dataLayer.push()` esplicito (non regex/auto-event su selettori CSS fragili), data la natura probabilmente SPA-like del catalogo corsi (filtri client-side). Elementi comuni ai 5 container in ambito (Consent Mode v2, base GA4 config tag) vanno mantenuti identici per evitare comportamenti inconsistenti tra portali — valutare un template di container di riferimento da cui derivare i 4 satellite (LEARN, PRO, OPEN, ONAIR).

---

## 8. Prossimi passi

1. **Kickoff con Edunext**: validare obiettivi di business (§1) e priorità KPI (§2) — in particolare capire se esiste già un accordo di attribuzione/revenue-share con gli atenei che renda `course_external_click` un evento economicamente rilevante.
2. **Audit tecnico runtime dei 5 siti in ambito** (edunext.eu, LEARN, PRO, OPEN, ONAIR — container GTM effettivo, CMP reale, consent mode per ciascuno) — propongo di eseguirlo con la skill `gtm-quick-checkup` non appena confermato l'incarico. KB e Passport non richiedono audit essendo fuori ambito.
3. **Definizione formale del data layer** (schema JSON per ogni evento in tabella §4) da condividere con lo sviluppatore, replicata sui 5 siti in ambito.
4. **Setup GA4**: conversioni (`generate_lead`, `course_external_click`), custom dimensions (`university`, `scientific_area`, `course_mode`, `region`), eventuale collegamento Google Ads se attive campagne — sui 5 siti in ambito.
5. **Test end-to-end** su ambiente di staging prima del deploy in produzione, con verifica DebugView per ogni evento della tabella §4, per ciascuno dei 5 siti.

---

*Documento preliminare basato su analisi statica del sito pubblico (edunext.eu, /corsi-di-laurea/). Perimetro di implementazione: edunext.eu, LEARN, PRO, OPEN, ONAIR (5 siti). KB e Passport sono fuori ambito — solo destinazioni di click. Non sostituisce un audit tecnico runtime: struttura dataLayer, CMP reale e architettura cross-domain vanno confermate on-site.*
