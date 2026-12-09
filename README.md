# APWA Northern Nevada jobs board

Collects public works / engineering / project management / inspection job postings
from Northern Nevada agencies and builds one searchable page (`docs/index.html`)
to embed in the APWA Square Online site.

- **Automated:** City of Reno, City of Sparks, Washoe County, Storey County, Carson City
  (NEOGOV), State of Nevada incl. NDOT / State Public Works / NDEP (NEOGOV), TMWA, City of Fernley.
- **Manual (`manual.json`):** RTC Washoe, TRFMA, TRI-GID, City of Fallon. Add an entry with
  agency, title, url, optional closes and expires (YYYY-MM-DD).
- **Run:** `python jobs.py` (Python 3.9+, standard library only). The GitHub Action runs it Mondays at 9am Pacific and
  publishes however many postings match; it only keeps the old page if nothing at all could be fetched.
- **Tuning:** the keyword filters (INCLUDE / EXCLUDE / TRADE / LEAD / DOMAIN) are at the top of `jobs.py`;
  FAR lists towns outside Northern Nevada (checked against the title and the posting's location).
- **Tests:** `python -m unittest discover -s tests -v` (offline, standard library). The Action runs them first and
  stops without publishing if any fail. When you change a filter, add the job title to the keep/drop lists in
  `tests/test_jobs.py`.
- **Preview the design offline:** `python -c "import json,jobs;open('sample.html','w',encoding='utf8').write(jobs.render(json.load(open('tests/fixtures/jobs.json',encoding='utf8')),'preview'))"`
  then open `sample.html`.
- Listings link back to each agency's official posting; applications happen there.
