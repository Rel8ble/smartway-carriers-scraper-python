"""EPA SmartWay carriers and shippers -> CSV + carrier shortlist.

Live run (needs an Apify token, costs $1 per 1,000 rows):
    python example.py --token <YOUR_APIFY_TOKEN> --states Texas Oklahoma --categories Refrigerated
Offline on the bundled sample (no token, no cost):
    python example.py --from-json sample.json
"""
import argparse
import csv
import json
from collections import Counter

ACTOR = "rel8ble/smartway-partners-scraper"


def fetch(token, states, categories, partner_types, max_results):
    from apify_client import ApifyClient

    client = ApifyClient(token)
    run_input = {
        "mode": "partners",
        "partnerTypes": partner_types,
        "states": states,
        "rankingCategories": categories,
        "maxResults": max_results,
    }
    run = client.actor(ACTOR).call(run_input={k: v for k, v in run_input.items() if v})
    return client.dataset(run["defaultDatasetId"]).list_items().items


def write_csv(rows, path):
    cols = ["name", "partnerType", "city", "stateProvince", "country", "usDotNumbers",
            "mcNumbers", "scacCodes", "bestCo2GramsPerMileRank", "categories", "fleetTypes"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            fleets = r.get("fleets") or []
            w.writerow([
                r.get("name"), r.get("partnerType"), r.get("city"), r.get("stateProvince"), r.get("country"),
                " ".join(r.get("usDotNumbers") or []), " ".join(r.get("mcNumbers") or []),
                " ".join(r.get("scacCodes") or []), r.get("bestCo2GramsPerMileRank"),
                " ".join(sorted({x.get("rankingCategory") or "" for x in fleets})),
                " ".join(sorted({(x.get("fleetType") or "").title() for x in fleets})),
            ])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--token")
    p.add_argument("--from-json")
    p.add_argument("--states", nargs="*", default=["Texas"])
    p.add_argument("--categories", nargs="*", default=[])
    p.add_argument("--partner-types", nargs="*", default=["Truck Carrier", "Logistics/Multimodal"])
    p.add_argument("--max-results", type=int, default=200)
    p.add_argument("--best-rank", type=int, default=2, help="shortlist fleets ranked this good or better (1 = best)")
    a = p.parse_args()

    if a.from_json:
        with open(a.from_json, encoding="utf-8") as f:
            rows = json.load(f)
    elif a.token:
        rows = fetch(a.token, a.states, a.categories, a.partner_types, a.max_results)
    else:
        p.error("give --token or --from-json")

    write_csv(rows, "smartway_partners.csv")
    print(f"{len(rows)} partners -> smartway_partners.csv\n")

    print("By partner type:", dict(Counter(r.get("partnerType") for r in rows)))
    print("By country:     ", dict(Counter(r.get("country") for r in rows)))
    with_dot = [r for r in rows if r.get("usDotNumbers")]
    print(f"With a US DOT number: {len(with_dot)} of {len(rows)} (look these up in FMCSA)")

    cats = Counter(x.get("rankingCategory") for r in rows for x in (r.get("fleets") or []))
    print("Fleet categories:", dict(cats.most_common()))

    ranks = Counter(r.get("bestCo2GramsPerMileRank") for r in rows if r.get("bestCo2GramsPerMileRank"))
    print("Best CO2 rank (1 = cleanest):", dict(sorted(ranks.items())))

    short = sorted(
        [r for r in with_dot if (r.get("bestCo2GramsPerMileRank") or 99) <= a.best_rank],
        key=lambda r: (r["bestCo2GramsPerMileRank"], r["name"]),
    )
    print(f"\nShortlist: carriers with a DOT number and CO2 rank <= {a.best_rank}")
    for r in short:
        cat = ", ".join(sorted({x.get("rankingCategory") or "" for x in r.get("fleets") or []}))
        print(f'  rank {r["bestCo2GramsPerMileRank"]}  {r["name"][:55]:55}  {r.get("city")}, {r.get("stateProvince")}'
              f'  DOT {r["usDotNumbers"][0]}  SCAC {(r.get("scacCodes") or ["-"])[0]}  {cat}')

    shippers = [r for r in rows if r.get("partnerType") == "Shipper"]
    if shippers:
        print(f"\nShippers (companies that buy freight): {len(shippers)}")
        for r in shippers[:10]:
            print(f'  {r["name"]}  {r.get("city")}, {r.get("stateProvince")}')


if __name__ == "__main__":
    main()
