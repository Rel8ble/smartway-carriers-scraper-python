# EPA SmartWay carriers & shippers in Python: trucking company list with DOT, MC and SCAC

Get the US EPA SmartWay partner list as JSON or CSV from Python or Node: **truck carriers, 3PL / logistics companies and shippers** in the US and Canada, with city, state, **US DOT number, MC number, SCAC code** and each fleet's **CO2 emission rank**. Useful for freight sales lead lists, carrier vetting, shipper prospecting and Scope 3 reporting.

> I built this actor; it's a paid tool on Apify ([EPA SmartWay Carriers & Shippers Scraper](https://apify.com/rel8ble/smartway-partners-scraper)), $1 per 1,000 rows, no start fee. This repo is a free example of calling it.

## What the data is

SmartWay is an EPA programme for freight companies that track and report their fleet emissions. EPA publishes two public files: the partner list and the carrier performance file. The actor downloads both over plain HTTP (no browser, no login), joins fleets to companies by name, and returns one clean row per company (or per fleet).

Size on 8 November 2026: 4,554 partners (3,290 truck carriers, 961 logistics companies, 275 shippers, 24 rail, 3 barge, 1 air; 3,994 in the US, 560 in Canada), 4,339 carrier fleets, data year 2025.

No e-mails, phone numbers, street addresses or rates. It is a registry, not a load board.

## Python

```bash
pip install -r requirements.txt
python example.py --token <YOUR_APIFY_TOKEN> --states Texas Oklahoma --categories Refrigerated
python example.py --from-json sample.json        # offline, on the bundled real sample
```

Minimal call:

```python
from apify_client import ApifyClient

client = ApifyClient("<YOUR_APIFY_TOKEN>")
run = client.actor("rel8ble/smartway-partners-scraper").call(run_input={
    "mode": "partners",
    "partnerTypes": ["Truck Carrier"],
    "states": ["Texas"],
    "rankingCategories": ["Refrigerated", "Flatbed"],
    "requireDotNumber": True,
    "maxResults": 200,
})
for r in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(r["name"], r["city"], r["usDotNumbers"], r["bestCo2GramsPerMileRank"])
```

`example.py` writes `smartway_partners.csv` and prints counts by partner type, country and fleet category, the CO2 rank spread, a shortlist of carriers with a DOT number and a good CO2 rank, and the shippers in the result.

## Node

```js
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: '<YOUR_APIFY_TOKEN>' });
const run = await client.actor('rel8ble/smartway-partners-scraper').call({
    mode: 'partners',
    rankingCategories: ['Dray'],
    maxCo2Rank: 2,
    requireDotNumber: true,
    maxResults: 100,
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.table(items.map((r) => ({ name: r.name, dot: r.usDotNumbers?.[0], rank: r.bestCo2GramsPerMileRank })));
```

## Input

| Field | What it does |
|---|---|
| `mode` | `partners` (one row per company) or `fleets` (one row per fleet with all six emission metrics). |
| `partnerTypes` | Truck Carrier, Logistics/Multimodal, Shipper, Rail Carrier, Barge Carrier, Air Carrier. |
| `countries` | United States and / or Canada. |
| `states` | Full state or province names, e.g. `Texas`, `Ontario`. |
| `nameContains` | Words in the company name, case-insensitive. |
| `rankingCategories` | e.g. `TL/Dry Van`, `Refrigerated`, `Flatbed`, `Dray`, `Tanker`, `Heavy/Bulk`, `Expedited`. |
| `fleetTypes` | `For-Hire` or `Private`. |
| `maxCo2Rank` | Keep fleets ranked this good or better (1 = best); 0 = off. |
| `requireDotNumber` | Drop rows with no US DOT number. |
| `maxResults` | Rows to save; 0 = all (about 4,500 partners). |

## Real output

One row from a run on 8 November 2026, trimmed:

```json
{
  "recordType": "partner",
  "name": "1-Bridge Logistics Corp",
  "partnerType": "Logistics/Multimodal",
  "country": "United States",
  "stateProvince": "Washington",
  "city": "Blaine",
  "epaRegion": "10",
  "scacCodes": ["OBBL"],
  "mcNumbers": ["890026"],
  "usDotNumbers": ["2557559"],
  "bestCo2GramsPerMileRank": 2,
  "fleets": [{ "fleetName": "1-Bridge Logistics Corp", "mode": "Logistics", "rankingCategory": "Truck",
               "fleetType": "For-Hire", "scac": "OBBL", "co2GramsPerMileRank": 2 }],
  "dataYear": 2025
}
```

`python example.py --from-json sample.json` on the 20 real rows in `sample.json` (the first 20 partners alphabetically, all companies):

```
20 partners -> smartway_partners.csv

By partner type: {'Logistics/Multimodal': 2, 'Truck Carrier': 17, 'Shipper': 1}
By country:      {'United States': 2, 'Canada': 18}
With a US DOT number: 12 of 20 (look these up in FMCSA)
Fleet categories: {'TL/Dry Van': 7, 'Mixed': 3, 'Truck': 1, 'Refrigerated': 1}
Best CO2 rank (1 = cleanest): {1: 1, 2: 3, 3: 1, 4: 5, 5: 2}

Shortlist: carriers with a DOT number and CO2 rank <= 2
  rank 1  152207 Canada Inc. dba TTR Transport/TSN Express   Oshawa, Ontario      DOT 364579   SCAC TTRH  TL/Dry Van
  rank 2  1-Bridge Logistics Corp                            Blaine, Washington   DOT 2557559  SCAC OBBL  Truck
  rank 2  1455492 Ontario Inc. dba RS Carrier                Brampton, Ontario    DOT 1137120  SCAC OFFR  Refrigerated
  rank 2  1628939 Ontario Ltd. O/A P&D Freightlines          Mississauga, Ontario DOT 1360591  SCAC PDGH  Mixed

Shippers (companies that buy freight): 1
  1Finity Americas, Inc.  Dallas, Texas
```

Eight of the 20 have no DOT number: Canadian carriers that file NSC numbers, the shipper, and partners whose fleets are filed under a different name.

## Ideas

- Freight sales: every reefer or flatbed carrier in your states, then enrich the DOT numbers from FMCSA.
- Carrier sourcing: dray or tanker fleets with CO2 rank 1-2.
- Shipper prospecting: the 275 shippers are companies that buy freight transport.
- Scope 3: look up the SmartWay rank of carriers you already use by SCAC or DOT.

## Limits

- Companies and fleets are joined by name (legal forms and punctuation ignored), not by an official ID.
- Ranks: 1-5 for truck carriers, 1-10 for logistics companies; 1 is best.
- Only current partners, no history. EPA updates the performance file about twice a year.
- Not affiliated with or endorsed by EPA.

## Price

$1 per 1,000 rows (pay per result), no start fee, platform usage included. The full partner list is about $4.50. Runs where nothing matches are not charged.

Store page: https://apify.com/rel8ble/smartway-partners-scraper

Related: [asc-seafood-farms-scraper-python](https://github.com/Rel8ble/asc-seafood-farms-scraper-python), [importyeti-scraper-python](https://github.com/Rel8ble/importyeti-scraper-python)

Need a custom scraper or a ready dataset? Hire me on Fiverr: https://www.fiverr.com/rel8ble
