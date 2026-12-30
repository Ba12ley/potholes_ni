# Potholes NI

Map and API of open potholes in Northern Ireland, from the
[DfI surface defects open data](https://www.opendatani.gov.uk/dataset/surface-defects).

## Running

Create a `.env` with `MONGO_ROOT_USERNAME`, `MONGO_ROOT_PASSWORD`, `DATA_URL` and
`MONGODB_URL` (use host `mongo` inside compose, e.g. `mongodb://user:pass@mongo/`), then:

```sh
docker compose up -d --build
```

This starts three containers:

- `mongo`: MongoDB 8.0, reachable only from the host on `127.0.0.1:2000`
- `api`: FastAPI on port 8000 (map at `/`, docs at `/docs`)
- `updater`: loads the data on first start, then clears and reloads it at 03:00 UTC
  on the 1st of each month

## Data refresh

The updater downloads the current-year XML feed, keeps potholes (`ASPHALT POTHOLE (CAPH)` and
`BITMAC POTHOLE (CBPH)`) that aren't `Completed` or `Archive`, and swaps them in atomically, so the API never serves an
empty collection. Each pothole's DfI work order (`INSTRUCTION_REFERENCE`) is its `_id`.
Rows without a work order yet (`?` in the feed) are skipped.

To force a reload now:

```sh
docker compose run --rm updater python init_data.py
```

Logs: `docker compose logs -f updater`

## Tests

```sh
uv run pytest
```

Database tests are skipped unless `MONGODB_TEST_URL` points at a Mongo instance
(they use and then drop a `ni_potholes_test` database), e.g.
`MONGODB_TEST_URL=mongodb://127.0.0.1:27017 uv run pytest`.
