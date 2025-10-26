# Cache/TTL Registry (MVP)

- Key format: `source:ticker:datatype:asof[:granularity]`

## Keys & TTLs

- `macro:snapshot:{YYYY-MM-DD}`
  - TTL: 24h
  - Invalidation: next day rollover; manual when underlying macro backfill occurs

- `snapshot:{TICKER}:{AS_OF}`
  - TTL: 5m (300s)
  - Invalidation: when new price/financials ingested; when timeline event arrives for ticker

- `peers:{TICKER}:{AS_OF}`
  - TTL: 30d
  - Invalidation: market cap drift > ±30% or monthly refresh

- `prices:{TICKER}:{AS_OF}`
  - TTL: 24h
  - Invalidation: next market day EOD refresh

- `financials:{TICKER}:{PERIOD}`
  - TTL: 7–30d (quarterly cadence)
  - Invalidation: filing updates (10-Q/10-K) or corrections

## Retry/Backoff (standard)

- Exponential backoff with jitter
  - Base: 0.5s, Factor: 2, Cap: 60s, Max attempts: 5

## Notes

- All cache entries should be JSON-serializable payloads.
- Record `schema_version` in payloads to guard against incompatible reads.
- Attach minimal provenance in payloads (`source`, `as_of`).


