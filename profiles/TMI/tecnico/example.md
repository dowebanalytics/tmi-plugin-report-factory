---
type: Working Note
title: Audit tracking GA4 — Sito e-commerce
subtitle: Verifica implementazione consent mode e data layer
client: Cliente Esempio S.p.A.
eyebrow: Audit tecnico
target_url: https://cliente-esempio.it
period: Giugno 2026
version: "1.0"
cover: full
profile: tecnico
---

## Executive summary

L'audit ha rilevato **3 criticità** sul tracciamento GA4, tutte legate al timing di attivazione dei tag rispetto al consenso utente.

> [!ATTENZIONE] Tag Meta prima del consenso
> Il tag `Meta Pixel — PageView` risulta attivo anche in assenza di consenso `ad_storage`. Questo comporta una perdita di attribuzione stimabile nel 15-20% delle sessioni da campagna a pagamento.

## Metodologia

Verifica condotta tramite:

- Ispezione `dataLayer` in DevTools su Chrome, con throttling di rete a "Fast 3G"
- Analisi container GTM (versione pubblicata + versione di debug)
- Query `INFORMATION_SCHEMA` su BigQuery per confrontare il volume di eventi client-side vs server-side

```js
window.dataLayer.push({
  event: "purchase",
  ecommerce: {
    transaction_id: "T_12345",
    value: 129.90,
    currency: "EUR",
  },
});
```

## Risultati per area

| Area | Stato | Note |
| --- | --- | --- |
| Consent Mode v2 | 🔴 Bloccato | `ad_storage` non propagato al tag Meta |
| GA4 Enhanced Measurement | 🟢 OK | Scroll/click/file download attivi correttamente |
| Server-side GTM | 🟡 In corso | Endpoint Stape configurato, manca test end-to-end |

> [!NOTA] Ambiente di test
> Tutte le verifiche sono state condotte in ambiente di staging (`staging.cliente-esempio.it`), non in produzione.

## Raccomandazioni

1. Spostare il tag Meta Pixel su un trigger che attende il consenso `ad_storage granted`
2. Validare il flusso server-side con un evento di test end-to-end tracciato in BigQuery
3. Ripetere l'audit dopo il deploy delle correzioni

> [!CONSIGLIO] Priorità
> Il punto 1 è bloccante per la conformità GDPR/DMA: va risolto entro la prossima release.
