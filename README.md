# World Conflict Map

The map is served at `http://luke-mac-mini.local/defence-atlas/conflict/`. Find it in Defence Atlas or under **Evidence and evaluation** in the Defence Economics Observatory. The browser loads only the local static assets.

## Preview and test

Run `python3 -m http.server 8080 --directory site` and open `http://localhost:8080/`. Run `node --test tests/*.test.mjs` for the data checks. Use the Mac Mini portal to verify the same-origin Observatory links.

## Refresh the annual release

Download the finalized Country-Year CSV ZIP and corresponding codebook from the [UCDP Dataset Download Center](https://ucdp.uu.se/downloads/#orgviocy). The basemap uses [Natural Earth 1:50m Admin 0 countries](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_admin_0_countries.geojson). Keep the Natural Earth release pinned unless its features or country codes need to change.

Run the following with local input paths and the new release identifiers.

```sh
python3 scripts/build-data.py /path/to/ucdp.zip /path/to/ne_50m_admin_0_countries.geojson \
  --version 26.1 \
  --codebook https://ucdp.uu.se/downloads/organizedviolencecy/UCDP_OrganizedViolenceCY_Codebook_261.pdf
```

The importer checks the release identity, source estimates, crosswalk, and uniqueness, then refreshes the JSON in `site/data/`. Review `scripts/country-crosswalk.csv` if a source country code or label changes. An empty map code indicates no comparable geometry. A start year limits use of a present-day shape for a historical series. Preserve the original country labels and estimates. The published high estimate is lower than the best estimate in several v26.1 records. The app displays and marks the original values.

Update the citation in `site/index.html` and the release assertions in `tests/model.test.mjs`. Reconcile the latest totals directly against the release CSV and verify the year selector and changed geography before replacing the served snapshot.

## Portal

The Observatory copies this module’s `site/` to `/atlas/conflict/`. For the local Atlas preview, run `docker compose up -d --build --wait hub` from the local Defence Atlas project after refreshing the map. The portal redirects the old `/conflict-map/` address to this module.

Leaflet 1.9.4 is bundled with its license in `site/assets/`.
