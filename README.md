# Partner Deal Registration Portal

**Problem:** in a partner-led sales motion, two partners (or a partner and a direct rep) chase the same account,
and nobody can see which partner sourced which pipeline.
**Solution:** a self-service portal where partners register deals and get an instant decision:

| Situation | Result |
|---|---|
| New account | **approved**, protected for that partner for 90 days |
| Same partner registers the same account again | **duplicate** |
| Account protected for another partner | **rejected** (shows days left) |
| Account already an open CRM opportunity | **pending**, sent to the partner manager to agree co-sell |

Company names are matched fuzzily ("TruckLine Corp." = "Truckline Corporation") after removing legal suffixes.
The internal view shows partner-sourced pipeline by partner (attribution).

## Run
```bash
pip install streamlit pandas
streamlit run app.py
python -m unittest      # rules tests
```
Storage is SQLite (`data/portal.db`, created and seeded on first run). Demo data is synthetic.
