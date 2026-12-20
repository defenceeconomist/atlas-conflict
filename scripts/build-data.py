"""Build the published UCDP snapshot and the Natural Earth basemap from local downloads."""

import argparse
import csv
import io
import json
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
METRICS = (
    "cumulative_total_deaths_in_orgvio_best",
    "cumulative_total_deaths_in_orgvio_low",
    "cumulative_total_deaths_in_orgvio_high",
    "cumulative_total_deaths_civilians_in_orgvio",
)


def read_geometry(path):
    source = json.loads(path.read_text(encoding="utf-8"))

    def round_coordinates(values):
        return [round(value, 4) if isinstance(value, (int, float)) else round_coordinates(value)
                for value in values]

    features = []
    for feature in source["features"]:
        properties = feature["properties"]
        if properties["ADM0_A3"] == "ATA":
            continue
        geometry = feature["geometry"]
        features.append({
            "type": "Feature",
            "properties": {"id": properties["ADM0_A3"], "name": properties["ADMIN"]},
            "geometry": {"type": geometry["type"], "coordinates": round_coordinates(geometry["coordinates"])},
        })
    return {"type": "FeatureCollection", "features": features}


def read_snapshot(path, version, codebook, geography_ids):
    with (ROOT / "scripts/country-crosswalk.csv").open(encoding="utf-8", newline="") as file:
        crosswalk = {row["ucdp_id"]: row for row in csv.DictReader(file)}

    countries = {}
    years = set()
    placements = set()
    with zipfile.ZipFile(path) as archive:
        filename, = (name for name in archive.namelist() if name.lower().endswith(".csv"))
        expected_suffix = f'{version.replace(".", "_")}.csv'
        if not filename.endswith(expected_suffix):
            raise ValueError(f"The source CSV does not match version {version}: {filename}")
        with archive.open(filename) as file:
            for row in csv.DictReader(io.TextIOWrapper(file, encoding="utf-8-sig", newline="")):
                country_id = row["country_id"]
                match = crosswalk.get(country_id)
                if match is None or match["ucdp_name"] != row["country"]:
                    raise ValueError(f"Review crosswalk for UCDP {country_id}: {row['country']}")
                map_id = match["natural_earth_id"] or None
                if map_id and map_id not in geography_ids:
                    raise ValueError(f"Unknown Natural Earth geography: {map_id}")
                map_from = int(match["map_from_year"]) if match["map_from_year"] else None
                country = countries.setdefault(country_id, {
                    "id": country_id, "name": row["country"], "mapId": map_id,
                    "mapFrom": map_from, "annual": [],
                })
                year = int(row["year"])
                values = [int(row[field]) for field in METRICS]
                for estimate, field in enumerate(("best", "low", "high")):
                    category_sum = sum(int(row[f"{category}_total_deaths_{field}"])
                                       for category in ("sb", "ns", "os"))
                    if values[estimate] != category_sum:
                        raise ValueError(f"Category totals disagree for {country_id}, {year}, {field}")
                best, low, high, civilians = values
                if min(low, best, high, civilians) < 0 or civilians > best:
                    raise ValueError(f"Invalid death estimates for {country_id}, {year}")
                years.add(year)
                country["annual"].append([year, *values])
                if map_id and (map_from is None or year >= map_from):
                    placement = (map_id, year)
                    if placement in placements:
                        raise ValueError(f"Duplicate map placement: {placement}")
                    placements.add(placement)

    if not countries or sorted(years) != list(range(min(years), max(years) + 1)):
        raise ValueError("Missing years in source data")
    for country in countries.values():
        country["annual"].sort()
        if len({row[0] for row in country["annual"]}) != len(country["annual"]):
            raise ValueError(f"Duplicate country-year for {country['id']}")
    return {
        "version": version,
        "codebook": codebook,
        "years": sorted(years),
        "countries": sorted(countries.values(), key=lambda row: row["name"]),
    }


def write_json(name, data):
    target = ROOT / "site/data" / name
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as file:
        json.dump(data, file, ensure_ascii=False, separators=(",", ":"))
        file.write("\n")
    path = Path(file.name)
    path.chmod(0o644)
    path.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ucdp_zip", type=Path)
    parser.add_argument("natural_earth_geojson", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--codebook", required=True)
    args = parser.parse_args()
    world = read_geometry(args.natural_earth_geojson)
    ids = {feature["properties"]["id"] for feature in world["features"]}
    if len(ids) != len(world["features"]):
        raise ValueError("Duplicate Natural Earth geography")
    snapshot = read_snapshot(args.ucdp_zip, args.version, args.codebook, ids)
    write_json("world.json", world)
    write_json("fatalities.json", snapshot)


if __name__ == "__main__":
    main()
