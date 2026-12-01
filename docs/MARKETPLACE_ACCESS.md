# Marketplace API access matrix

Research date: 2026-12-01. This document distinguishes implemented read-only API calls from access-gated providers and transaction APIs.

## GoDaddy Auctions
- Official endpoint: `POST /v1/customers/{customerId}/aftermarket/listings/available?includes=listing`.
- Requires a Classic Developer Key using `Authorization: sso-key ...`; Auctions does not accept a standard PAT.
- Request accepts 1–50 FQDNs. Listing price fields use currency micro-units (divide by 1,000,000).
- Implemented: availability check only, with server-side credentials and evidence persistence.
- Not implemented: bids, instant purchases, payment profiles or any transaction action.
- References: https://developer.godaddy.com/en/docs/api-users/auctions and https://developer.godaddy.com/en/docs/references/rest/auctions/check-listing-availability

## Afternic
- Official portfolio API base: `https://api.afternic.com`; GET domains endpoint: `/v3/aftermarket/customers/my/domains`.
- Uses `Authorization: sso-key API_KEY:API_SECRET` and a descriptive `User-Agent` header.
- Portfolio API documentation states a 150 requests/minute rate limit. Prices such as `buynowPrice` are represented in micro-units.
- Implemented: one-page read-only portfolio retrieval (maximum 50 per request) and evidence persistence.
- Not implemented: create, update, delete, bulk upsert, listing changes or sales workflow mutations.
- References: https://api.afternic.com/docs/portfolio-api/ and https://api.afternic.com/docs/portfolio-api/api/domains/getDomains/

## Sedo
- Official Basic API uses SOAP/WSDL; the DomainSearch function also supports XML over GET/POST.
- DomainSearch requires a partner ID and sign key, returns domain, price, currency, rank and Sedo detail URL.
- Access depends on the API relationship granted to the Sedo account. No credentials or entitlement are assumed.
- Implemented: read-only keyword search via the documented XML endpoint; original EUR/USD/GBP currency is retained and never silently converted.
- Not implemented: domain insertion, listing edits/deletes, portfolio mutation or parking settings.
- References: https://api.sedo.com/apidocs/v1/ and https://api.sedo.com/apidocs/v1/Basic/functions/sedoapi_DomainSearch.html

## Atom
- Seller API documentation lists domain search, sales data, listing and analytics endpoints. Seller API tokens are provisioned through Atom.
- Atom's seller API access article describes a limited beta requiring approval and says sellers generally need at least 500 domain listings to be considered.
- Atom also documents a read-only MCP assistant endpoint using OAuth and `domains:read`; a user-authorized OAuth connection is a separate integration path.
- Status: access eligibility must be confirmed. No API token or OAuth consent is assumed, and no listing mutation is implemented.
- References: https://www.atom.com/api-docs, https://www.atom.com/help/article/atom-seller-api-access and https://www.atom.com/atom-mcp-server/docs

## Credential handling
- Secrets belong only in the API server's environment or an approved secret manager.
- Never put marketplace API credentials in HTML, JavaScript, mobile app packages, Git commits or browser storage.
- A missing credential produces a disabled/not-configured state; no scraping fallback or authentication bypass is allowed.
- Read-only connector routes never call bid, buy, transfer, create-listing, update-price or delete-listing endpoints.

## Current implementation boundary
GoDaddy Auctions and Afternic read-only connectors are implemented but require user-provisioned server-side credentials before any live API request can occur. Sedo and Atom remain gated by account access and are not represented as connected.