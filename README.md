# SA Tender Finder (MCP server)

An MCP server that lets Claude find open South African government tenders for a small business.

You ask Claude something like *"find security tenders in the Western Cape"*, and it calls my `find_tenders` tool, which searches National Treasury's eTenders data and sends back the matches.

## Why I built it

Small contractors miss tenders because the eTenders portal is hard to search. I wanted a tool where you describe what your business does in normal words and get back tenders that are still open, in your province.

## How it works

```
eTenders API ──(down?)──→ July bulk file
        │                      │
        └──────→ flatten() ←───┘
                    │
              tenders.db (SQLite)
                    │
   search_tenders(): SQL filters + embedding ranking
                    │
          server.py (MCP) → Claude
```

1. **Get the data.** `collector.py` calls the eTenders OCDS API. If it fails, `load_file.py` falls back to the downloaded monthly JSON file.
2. **Flatten it.** Each tender release is deeply nested JSON. `flatten()` pulls out the 8 fields I need.
3. **Work out the province.** The data has no province field, so `get_province()` checks the buyer name for a province, then a list of about 75 municipalities. If the buyer is a national body, it checks the description too (so "SANRAL KwaZulu-Natal office" lands in KZN, not National).
4. **Store it.** Releases are saved in SQLite. One tender can have several updates (same `ocid`, different dates), so I sort by date and use `INSERT OR REPLACE` to keep only the latest one.
5. **Search it.** See below.
6. **Serve it.** `server.py` uses the MCP Python SDK. Results come back as labelled dicts so Claude never has to guess which value is the closing date.

## The search: hybrid, not just keywords

My first version used SQL `LIKE '%keyword%'`. It matched letters, not meaning:

- "security" matched a **combat uniform** order (because the buyer was a "Safety and Security Directorate")
- "fixing water pipes" matched **nothing**

Now it works in two stages:

- **SQL does the hard rules:** still open, status active, in your province or national. These are yes/no rules, so they shouldn't be fuzzy.
- **Embeddings rank by meaning:** `all-MiniLM-L6-v2` turns your search and each tender description into vectors, and cosine similarity scores how close they are. Anything under 0.3 is dropped.

Searching **"fixing water pipes"** in the Western Cape now returns:

| Score | Tender |
|---|---|
| 0.43 | Pipe replacement, Stellenbosch Municipality |
| 0.36 | Plumbing and drainage maintenance, PRASA |
| 0.30 | Bulk sewer and water services, Theewaterskloof |

None of those contain the words "fixing water pipes".

## Run it

```
python -m venv .venv
.venv\Scripts\activate
pip install requests mcp sentence-transformers
python db.py
python load_file.py
```

Then add the server to Claude Code with a `.mcp.json` in the project folder:

```json
{
  "mcpServers": {
    "sa-tenders": {
      "command": "C:\\path\\to\\tender-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\tender-mcp\\server.py"]
    }
  }
}
```

Start `claude` in that folder and ask it to find tenders.

## Known limits (being honest)

- **The data stops in July 2026.** The eTenders API has been returning error 500 since at least mid-December, and Treasury hasn't published a bulk file after July. So for testing I pass a fake "today" of `2026-07-31`. The fallback means the code will pick up live data once the API is back.
- **Status is from the export date**, not the "today" you pass in, so a tender marked active might have been awarded since.
- **Metros are thin.** Gauteng and North West have few tenders, probably because big metros publish on their own portals.
- **Embeddings rank, they don't invent.** If there's no real guarding tender, the closest match (the uniforms one) still shows up, just with a lower score.
- **The 0.3 cut-off was picked by testing a few searches**, not tuned on a proper test set.

## What I'd do next

- Run the collector daily once the API is back
- Store embeddings once instead of working them out on every search
- Let a business save a profile (province, what they do) so it gets alerts
