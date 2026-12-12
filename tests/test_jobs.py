import os
import unittest
from unittest import mock

import jobs

HERE = os.path.dirname(__file__)


def fixture(name):
    with open(os.path.join(HERE, "fixtures", name), encoding="utf8") as f:
        return f.read()


def job(title, department="", category="", agency="Test"):
    return {"title": title, "department": department, "category": category, "agency": agency}


class FilterTests(unittest.TestCase):
    KEEP = [
        job("Plans Examiner", "Community Development"),
        job("Building Inspector II", "Community Development"),
        job("PROFESSIONAL ENGINEER", "DEPARTMENT OF TRANSPORTATION"),
        job("ENGINEERING TECHNICIAN 4", "DEPARTMENT OF TRANSPORTATION"),
        job("PROJECT MANAGER 2 - MECHANICAL ENGINEER (UNCLASSIFIED)", "ADMIN - STATE PUBLIC WORKS DIVISION"),
        job("Public Works Director", "Public Works"),
        job("GIS Analyst", "Information Technology"),
        # Broader public works roles the chapter asked to include (Dec 2026)
        job("Water Treatment Plant Operator II", "Utilities"),
        job("Wastewater Treatment Operator III", "Public Works"),
        job("Water Plant Operator Apprentice (In-House Apprenticeship)", "Water Operations"),
        job("Utility Maintenance Supervisor", "Public Works"),
        job("Streets Maintenance Superintendent", "Public Works"),
        job("Fleet Manager", "Public Works"),
        job("Facilities Manager", "Community Services Department"),
        job("Solid Waste Program Coordinator", "Public Works"),
        job("Stormwater Program Specialist", "Community Services Department"),
        job("Survey Technician II", "Public Works"),
        job("CAD Technician", "Engineering"),
        # Mining regulation / reclamation (NDEP's BMRR), added Dec 2026
        job("RECLAMATION SPECIALIST", "DCNR - ENVIRONMENTAL PROTECTION", "Environmental"),
        job("MINING REGULATION BRANCH SUPERVISOR", "DCNR - ENVIRONMENTAL PROTECTION", "Environmental"),
        # Right-of-way roles are kept at the chapter's request (Dec 2026)
        job("RIGHT-OF-WAY AGENT 2", "DEPARTMENT OF TRANSPORTATION", "Transportation"),
        job("SENIOR RIGHT-OF-WAY AGENT", "DEPARTMENT OF TRANSPORTATION", "Transportation"),
        job("SUPERVISOR, RIGHT-OF-WAY", "DEPARTMENT OF TRANSPORTATION", "Transportation"),
        job("SUPERVISOR, RIGHT-OF-WAY SURVEY SERVICES", "DEPARTMENT OF TRANSPORTATION", "Transportation"),
        # Deputy / Assistant leadership, planners and GIS were wrongly dropped (review, Dec 2026)
        job("Deputy Public Works Director", "Public Works"),
        job("Deputy City Engineer", "Public Works"),
        job("Assistant Public Works Director", "Public Works"),
        job("Assistant Planner", "Community Development"),
        job("GIS Technician", "Information Technology"),
        job("Drafting Specialist (CAD)", "Information Technology"),
    ]
    DROP = [
        job("Sewer Technician 1", "Public Works"),
        job("Sewer Technician 1, Sewer Technician 2 or Sewer Technician 3", "Public Works"),
        job("Police Officer", "Police"),
        job("Office Clerk", "Public Works"),
        job("Recreation Aide Lead- Sports", "Parks & Recreation"),
        job("Civil Engineer - Las Vegas", "DEPARTMENT OF TRANSPORTATION"),
        job("HIGHWAY CONSTRUCTION AID", "DEPARTMENT OF TRANSPORTATION"),
        job("Logistics Specialist", "Purchasing"),
        # Removed at the chapter's request (Dec 2026), with their real departments/categories
        job("AUTO BODY WORKER - SPARKS", "DEPARTMENT OF TRANSPORTATION", "Transportation / Automotive"),
        job("CHIEF PILOT - UNCLASSIFIED", "DEPARTMENT OF TRANSPORTATION", "Transportation / Airports"),
        job("COMMERCIAL VEHICLE SAFETY INSPECTOR", "DPS - HIGHWAY PATROL", "Code Enforcement / Public Safety / Automotive"),
        job("FACILITY SUPERVISOR 3", "DCNR - PARKS DIVISION", "Facility Management"),
        job("HIGHWAY MAINTENANCE SUPERVISOR 1 ( FERNLEY )", "DEPARTMENT OF TRANSPORTATION", "Construction Maintenance"),
        job("IT MANAGER 3", "DEPARTMENT OF TRANSPORTATION", "IT and Computers / Transportation"),
        job("REGULATORY ECONOMIST - UNCLASSIFIED", "PUBLIC UTILITIES COMMISSION", "Economic Development / Research"),
        job("SAFETY ASSOCIATE, ELEVATOR - UNDERFILL", "B&I - INDUSTRIAL RELATIONS DIVISION",
            "Code Enforcement / Public Safety / Investigative / Safety"),
        job("Water Utility Helper", "Distribution"),
        # Entry-level labor stays off the board
        job("Maintenance Worker II", "Public Works"),
        job("Equipment Operator I", "Public Works"),
        job("Utility Worker", "Public Works"),
        job("Deputy Sheriff", "Sheriff's Office"),
        job("Senior Engineer", "Engineering") | {"closes": "12/01/2020"},   # closing date already passed
    ]

    def test_kept(self):
        for j in self.KEEP:
            with self.subTest(title=j["title"]):
                self.assertTrue(jobs.wanted(j))

    def test_dropped(self):
        for j in self.DROP:
            with self.subTest(title=j["title"]):
                self.assertFalse(jobs.wanted(j))

    def test_far_locations_dropped(self):
        for loc in ["Las Vegas", "Elko", "Ely", "Winnemucca", "Boulder City", "Indian Springs",
                    "Southern Nevada", "Beatty", "Orovada", "Carlin"]:
            with self.subTest(location=loc):
                self.assertFalse(jobs.wanted({**job("PROFESSIONAL ENGINEER", "DEPARTMENT OF TRANSPORTATION"),
                                              "location": loc}))

    def test_near_locations_kept(self):
        for loc in ["Carson City", "Reno", "Sparks", "Reno/Sparks", "Nevada", "Northern Nevada",
                    "Incline Village", "Fernley", "Fallon", ""]:
            with self.subTest(location=loc):
                self.assertTrue(jobs.wanted({**job("PROFESSIONAL ENGINEER", "DEPARTMENT OF TRANSPORTATION"),
                                             "location": loc}))

    def test_manual_always_kept(self):
        self.assertTrue(jobs.wanted({**job("Anything"), "manual": True}))


class ParserTests(unittest.TestCase):
    def test_neogov(self):
        out = jobs.parse(fixture("neogov.html"), "carsoncity", "Carson City")
        self.assertEqual([j["id"] for j in out], ["111", "222"])
        pe = out[0]
        self.assertEqual(pe["title"], "Plans Examiner")
        self.assertEqual(pe["url"], "https://www.governmentjobs.com/careers/carsoncity/jobs/111/plans-examiner")
        self.assertEqual(pe["department"], "Community Development")
        self.assertIn("$33.30", pe["salary"])
        self.assertEqual(pe["closes"], "Open until filled")
        self.assertEqual(pe["posted"], "Posted 3 days ago")
        self.assertEqual(pe["location"], "Carson City, NV")
        self.assertEqual(out[1]["location"], "")
        self.assertEqual(out[1]["title"], "Sewer Technician 1 & 2")

    def test_tmwa(self):
        with mock.patch.object(jobs, "fetch", return_value=fixture("tmwa.html")):
            out = jobs.collect_tmwa()
        self.assertEqual([j["title"] for j in out], ["Water Utility Helper", "Senior Engineer"])
        self.assertEqual(out[1]["url"], "https://jobs.tmwa.com/postings/43")
        self.assertEqual(out[1]["department"], "Engineering")

    def test_fernley_dedupes_and_skips_description_links(self):
        with mock.patch.object(jobs, "fetch", return_value=fixture("fernley.html")):
            out = jobs.collect_fernley()
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["title"], "Associate Planner")
        self.assertTrue(out[0]["url"].startswith("https://www.cityoffernley.org/Jobs.aspx?"))
        self.assertIn("&JobID=", out[0]["url"])

    def test_fetch_failure_returns_empty(self):
        with mock.patch.object(jobs, "fetch", side_effect=OSError("down")), \
             mock.patch("sys.stderr"):
            self.assertEqual(jobs.collect_tmwa(), [])
            self.assertEqual(jobs.collect_fernley(), [])


def neogov_page(*ids):
    return "".join(f'<li class="list-item" data-job-id="{i}"><a href="/careers/x/jobs/{i}/t">Engineer {i}</a>'
                   f'<ul class="list-meta"><li>Department: Public Works</li></ul></li>' for i in ids)


class PaginationTests(unittest.TestCase):
    def collect_with(self, pages, delay=0):
        urls = []

        def fake_fetch(url):
            urls.append(url)
            page = int(url.rsplit("page=", 1)[1].split("&")[0])
            return pages.get(page, "")
        with mock.patch.object(jobs, "AGENCIES", {"x": "X"}), \
             mock.patch.object(jobs, "PAGE_DELAY", delay), \
             mock.patch.object(jobs, "fetch", side_effect=fake_fetch), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]):
            return jobs.collect(), urls

    def test_overlapping_page_does_not_stop_early_and_dedupes(self):
        out, _ = self.collect_with({1: neogov_page(1, 2), 2: neogov_page(2), 3: neogov_page(3)})
        self.assertEqual([j["id"] for j in out], ["1", "2", "3"])

    def test_reads_past_ten_pages(self):
        out, _ = self.collect_with({p: neogov_page(p) for p in range(1, 36)})
        self.assertEqual(len(out), 35)

    def test_pauses_between_pages(self):
        with mock.patch("time.sleep") as sl:
            self.collect_with({1: neogov_page(1), 2: neogov_page(2)}, delay=1.0)
        self.assertGreaterEqual(sl.call_count, 2)
        self.assertTrue(all(c.args[0] >= 1.0 for c in sl.call_args_list))

    def test_requests_stable_sort(self):
        _, urls = self.collect_with({1: neogov_page(1)})
        self.assertIn("sort=PositionTitle", urls[0])


class IncompleteFetchTests(unittest.TestCase):
    def test_failed_page_marks_agency_incomplete(self):
        def fake_fetch(url):
            if "page=1&" in url:
                return neogov_page(1)
            raise OSError("timed out")
        with mock.patch.object(jobs, "AGENCIES", {"nv": "State of Nevada"}), \
             mock.patch.object(jobs, "PAGE_DELAY", 0), \
             mock.patch.object(jobs, "fetch", side_effect=fake_fetch), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]), \
             mock.patch("sys.stderr"):
            jobs.collect()
        self.assertIn("State of Nevada", jobs.INCOMPLETE)

    def test_complete_run_has_no_incomplete(self):
        with mock.patch.object(jobs, "AGENCIES", {"x": "X"}), \
             mock.patch.object(jobs, "PAGE_DELAY", 0), \
             mock.patch.object(jobs, "fetch", side_effect=lambda u: neogov_page(1) if "page=1&" in u else ""), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]):
            jobs.collect()
        self.assertEqual(jobs.INCOMPLETE, [])

    def test_source_failures_are_recorded(self):
        with mock.patch.object(jobs, "fetch", side_effect=OSError("down")), mock.patch("sys.stderr"):
            jobs.INCOMPLETE.clear()
            jobs.collect_tmwa()
            jobs.collect_fernley()
        self.assertEqual(jobs.INCOMPLETE, ["TMWA", "City of Fernley"])


class FetchTests(unittest.TestCase):
    def test_retries_then_succeeds(self):
        resp = mock.MagicMock()
        resp.read.return_value = b"ok"
        with mock.patch("urllib.request.urlopen", side_effect=[OSError("500"), resp]) as op, \
             mock.patch("time.sleep"):
            self.assertEqual(jobs.fetch("https://example.gov"), "ok")
        self.assertEqual(op.call_count, 2)


class SecurityTests(unittest.TestCase):
    def row(self, **kw):
        base = {"id": "1", "agency": "A", "title": "T", "url": "https://example.gov/j",
                "salary": "", "category": "", "department": "", "closes": "", "posted": ""}
        return {**base, **kw}

    def test_only_http_links(self):
        for bad in ["javascript:alert(1)", " JavaScript:alert(1)", "data:text/html,x", "vbscript:x"]:
            with self.subTest(url=bad):
                page = jobs.render([self.row(url=bad)], "now")
                self.assertNotIn(bad.strip().split(":")[0].lower() + ":", page.lower())
        self.assertIn('href="https://example.gov/j"', jobs.render([self.row()], "now"))

    def test_text_is_escaped(self):
        page = jobs.render([self.row(title="<script>x()</script>", department='"><img src=x>',
                                     salary="<b>", closes="<i>", posted="<u>", agency="<a>")], "now")
        # Full payloads: the page's own markup legitimately contains fragments like '"><img class="logo"'.
        for raw in ["<script>x()</script>", '"><img src=x>', "<b>", "<i>", "<u>", "<a>"]:
            self.assertNotIn(raw, page)
        for escaped in ["&lt;script&gt;x()&lt;/script&gt;", "&quot;&gt;&lt;img src=x&gt;", "&lt;b&gt;"]:
            self.assertIn(escaped, page)

    def test_manual_entry_missing_field_is_clear_error(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "manual.json"), "w", encoding="utf8") as f:
                json.dump([{"agency": "RTC Washoe", "title": "Engineer"}], f)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                with self.assertRaises(ValueError) as ctx:
                    jobs.collect_manual()
            finally:
                os.chdir(cwd)
        self.assertIn("url", str(ctx.exception))

    def manual(self, entries):
        import json, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "manual.json"), "w", encoding="utf8") as f:
                json.dump(entries, f)
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                return jobs.collect_manual()
            finally:
                os.chdir(cwd)

    def test_manual_nulls_location_and_expires(self):
        import datetime
        base = {"agency": "RTC Washoe", "title": "Engineer", "url": "https://rtcwashoe.com/j"}
        with mock.patch.object(jobs, "pacific_today", return_value=datetime.date(2026, 12, 9)):
            out = self.manual([{**base, "closes": None, "salary": None, "location": "Reno"},
                               {**base, "url": "https://x.gov/old", "expires": "2026-12-08"},
                               {**base, "url": "https://x.gov/today", "expires": "2026-12-09"}])
            self.assertEqual([j["url"] for j in out], ["https://rtcwashoe.com/j", "https://x.gov/today"])
            self.assertEqual((out[0]["closes"], out[0]["salary"], out[0]["location"]), ("See posting", "", "Reno"))
            self.assertIn("Engineer", jobs.render(out, "now"))
            with self.assertRaises(ValueError) as ctx:
                self.manual([{**base, "expires": "12/31/2026"}])
        self.assertIn("YYYY-MM-DD", str(ctx.exception))


class TimeTests(unittest.TestCase):
    def utc(self, *a):
        import datetime
        return datetime.datetime(*a, tzinfo=datetime.timezone.utc)

    def test_pacific_standard_and_daylight(self):
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 12, 8, 17, 0)), "Dec 08, 2026 09:00 AM PT")
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 7, 6, 17, 0)), "Jul 06, 2026 10:00 AM PT")

    def test_dst_boundaries_2026(self):
        # DST starts Sun Mar 8 2026 at 2am PST (10:00 UTC); ends Sun Nov 1 2026 at 2am PDT (09:00 UTC)
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 3, 8, 9, 59)), "Mar 08, 2026 01:59 AM PT")
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 3, 8, 10, 0)), "Mar 08, 2026 03:00 AM PT")
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 11, 1, 8, 59)), "Nov 01, 2026 01:59 AM PT")
        self.assertEqual(jobs.pacific_stamp(self.utc(2026, 11, 1, 9, 0)), "Nov 01, 2026 01:00 AM PT")

    def test_pacific_today(self):
        import datetime
        # 6pm PST on Dec 8 is already Dec 9 in UTC
        self.assertEqual(jobs.pacific_today(self.utc(2026, 12, 9, 2, 0)), datetime.date(2026, 12, 8))
        self.assertEqual(jobs.pacific_today(self.utc(2026, 12, 9, 17, 0)), datetime.date(2026, 12, 9))


class TidyTests(unittest.TestCase):
    def test_all_caps_become_title_case(self):
        cases = {
            "ENGINEERING TECHNICIAN 4": "Engineering Technician 4",
            "PROJECT MANAGER 2 - MECHANICAL ENGINEER (UNCLASSIFIED)": "Project Manager 2 - Mechanical Engineer (Unclassified)",
            "PROFESSIONAL ENGINEERING SPECIALIST, P.E.": "Professional Engineering Specialist, P.E.",
            "STAFF 2 ASSOCIATE ENGINEER- CARSON CITY": "Staff 2 Associate Engineer- Carson City",
            "DEPARTMENT OF TRANSPORTATION": "Department of Transportation",
            "DCNR - DIVISION OF WATER RESOURCES": "DCNR - Division of Water Resources",
            "ADMIN - STATE PUBLIC WORKS DIVISION": "Admin - State Public Works Division",
            "GIS ANALYST II": "GIS Analyst II",
            "SUPERVISOR, RIGHT-OF-WAY": "Supervisor, Right-of-Way",
        }
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.tidy(raw), want)

    def test_mixed_case_untouched(self):
        for t in ["Plans Examiner", "BUILDING INSPECTOR (Intermittent)", "Sewer Technician 1", ""]:
            self.assertEqual(jobs.tidy(t), t)

    def test_render_uses_tidy(self):
        page = jobs.render([{"id": "1", "agency": "State of Nevada", "title": "PROFESSIONAL ENGINEER",
                             "url": "https://x.gov", "salary": "", "category": "",
                             "department": "DEPARTMENT OF TRANSPORTATION", "closes": "", "posted": ""}], "now")
        self.assertIn("Professional Engineer", page)
        self.assertIn("Department of Transportation", page)


class LogoTests(unittest.TestCase):
    DOCS = os.path.join(os.path.dirname(HERE), "docs")

    def test_logo_files_exist_and_are_small_pngs(self):
        self.assertGreaterEqual(len(jobs.LOGOS), 12)
        for name in list(jobs.AGENCIES.values()) + ["TMWA", "City of Fernley"]:
            self.assertIn(name, jobs.LOGOS)
        for agency, rel in jobs.LOGOS.items():
            with self.subTest(agency=agency):
                path = os.path.join(self.DOCS, rel)
                self.assertTrue(os.path.isfile(path), path)
                with open(path, "rb") as f:
                    self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n")
                self.assertLess(os.path.getsize(path), 40 * 1024)


class AgencyCellTests(unittest.TestCase):
    def page(self, agency):
        return jobs.render([{"id": "1", "agency": agency, "title": "Engineer", "url": "https://x.gov",
                             "salary": "", "category": "", "department": "", "closes": "", "posted": ""}], "now")

    def test_logo_for_known_agency(self):
        self.assertIn('<img class="logo" src="logos/reno.png" alt=""', self.page("City of Reno"))

    def test_initials_badge_otherwise(self):
        for agency, want in {"TMWA": "TMWA", "Carson City": "CC", "City of Fernley": "CF", "RTC Washoe": "RTC"}.items():
            self.assertEqual(jobs.initials(agency), want)
        # Every board agency now has a logo, so check the badge with agencies that don't.
        for agency, want in {"Example Water District": "EWD", "Incline Village GID": "GID"}.items():
            with self.subTest(agency=agency):
                self.assertIn(f'<span class="badge" aria-hidden="true">{want}</span>', self.page(agency))


class DetailFormatTests(unittest.TestCase):
    def test_salary(self):
        cases = {
            "Full-Time – $60,447.60 – $89,324.64 Annually": ("$60,448 – $89,325 / yr", "Full-Time"),
            "FULL-TIME – $33.30 – $46.62 Hourly": ("$33.30 – $46.62 / hr", "Full-Time"),
            "Unclassified Full-Time – $138,385.00 Annually": ("$138,385 / yr", "Unclassified Full-Time"),
            "Intermittent – $39.28 – $51.08 Hourly": ("$39.28 – $51.08 / hr", "Intermittent"),
            "$26.71 Full-Time": ("$26.71", "Full-Time"),
            "": ("", ""),
            "Depends on experience": ("Depends on experience", ""),
            "$110,000 Annual": ("$110,000 / yr", ""),
            "Pay: $, see posting": ("Pay: $, see posting", ""),
        }
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.format_salary(raw), want)

    def test_posted(self):
        cases = {"Posted more than 30 days ago": ("30+ days ago", False), "Posted 5 days ago": ("5 days ago", True),
                 "Posted 1 day ago": ("1 day ago", True), "Posted 1 week ago": ("1 week ago", True),
                 "Posted 2 weeks ago": ("2 weeks ago", False), "Posted today": ("today", True),
                 "Added by APWA": ("Added by APWA", False), "": ("", False)}
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.format_posted(raw), want)

    def test_closing_soon(self):
        import datetime
        today = datetime.date(2026, 12, 9)
        for c in ["Closes in 1 day", "Closes in 2 days", "Closes in 1 week", "Closes today", "12/12/2026", "12/16/2026"]:
            self.assertTrue(jobs.closing_soon(c, today), c)
        for c in ["Closes in 3 weeks", "Continuous", "Open until filled", "01/31/2027", "12/17/2026", ""]:
            self.assertFalse(jobs.closing_soon(c, today), c)

    def test_render_shows_new_and_soon(self):
        page = jobs.render([{"id": "1", "agency": "A", "title": "Engineer", "url": "https://x.gov",
                             "salary": "Full-Time – $60,447.60 – $89,324.64 Annually", "category": "",
                             "department": "", "closes": "Closes in 2 days", "posted": "Posted 3 days ago"}], "now")
        self.assertIn('<span class="new">New</span>', page)
        self.assertIn('class="soon"', page)
        self.assertIn("$60,448 – $89,325 / yr", page)


class HeaderTests(unittest.TestCase):
    def test_hero_and_agency_strip(self):
        page = jobs.render([], "now")
        self.assertIn('<header class="hero">', page)
        strip = page.split('<ul class="from"', 1)[1].split("</ul>", 1)[0]
        for name in jobs.BOARD_AGENCIES:
            self.assertIn(f"<span>{name}</span>", strip)
        for name in ["NDOT", "NDEP", "RTC Washoe", "TRFMA", "TRI-GID", "City of Fallon"]:
            self.assertIn(name, jobs.BOARD_AGENCIES)
            self.assertIn(f"<option>{name}</option>", page)
        self.assertIn('src="logos/nevada.png"', strip)


class DepartmentLogoTests(unittest.TestCase):
    def page(self, department):
        return jobs.render([{"id": "1", "agency": "Carson City", "title": "Engineer", "url": "https://x.gov", "salary": "",
                             "category": "", "department": department, "closes": "", "posted": ""}], "now")

    def test_carson_public_works_gets_its_own_logo(self):
        row = self.page("Public Works").split('<tbody id="t">', 1)[1]
        self.assertIn('src="logos/carson-pw.png"', row)

    def test_other_carson_departments_use_city_seal(self):
        row = self.page("Community Development").split('<tbody id="t">', 1)[1]
        self.assertIn('src="logos/carson.png"', row)
        self.assertNotIn("carson-pw", row)

    def test_department_logo_file_exists(self):
        for rel in jobs.DEPT_LOGOS.values():
            self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(HERE), "docs", rel)))


class DivisionTests(unittest.TestCase):
    def test_state_jobs_labelled_by_division(self):
        cases = {"DEPARTMENT OF TRANSPORTATION": "NDOT", "DCNR - ENVIRONMENTAL PROTECTION": "NDEP",
                 "DCNR - DIVISION OF WATER RESOURCES": "Division of Water Resources",
                 "ADMIN - STATE PUBLIC WORKS DIVISION": "State Public Works Division",
                 "DCNR - PARKS DIVISION": "State of Nevada", "": "State of Nevada"}
        for dept, want in cases.items():
            with self.subTest(dept=dept):
                self.assertEqual(jobs.state_division(dept), want)

    def test_collect_relabels_state_jobs_only(self):
        page = ('<li class="list-item" data-job-id="9"><a href="/careers/nv/jobs/9/x">PROFESSIONAL ENGINEER</a>'
                '<ul class="list-meta"><li>Carson City</li><li>Department: DEPARTMENT OF TRANSPORTATION</li></ul></li>')
        with mock.patch.object(jobs, "AGENCIES", {"nv": "State of Nevada", "carsoncity": "Carson City"}), \
             mock.patch.object(jobs, "PAGE_DELAY", 0), \
             mock.patch.object(jobs, "fetch", side_effect=lambda u: page if "page=1" in u else ""), \
             mock.patch.object(jobs, "collect_tmwa", return_value=[]), \
             mock.patch.object(jobs, "collect_fernley", return_value=[]), \
             mock.patch.object(jobs, "collect_manual", return_value=[]):
            out = jobs.collect()
        self.assertEqual([j["agency"] for j in out], ["NDOT", "Carson City"])

    def test_division_logos(self):
        self.assertEqual(jobs.LOGOS["NDOT"], "logos/ndot.png")
        self.assertEqual(jobs.LOGOS["NDEP"], "logos/ndep.png")
        self.assertEqual(jobs.LOGOS["State Public Works Division"], "logos/nvpw.png")
        self.assertEqual(jobs.LOGOS["Division of Water Resources"], "logos/ndep.png")


class SortTests(unittest.TestCase):
    def test_posted_days(self):
        cases = {"Posted today": 0, "Posted yesterday": 1, "Posted 5 days ago": 5, "Posted 1 week ago": 7,
                 "Posted 3 weeks ago": 21, "Posted more than 30 days ago": 31, "Added by APWA": 0, "": 999}
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.posted_days(raw), want)

    def test_close_days(self):
        import datetime
        today = datetime.date(2026, 12, 9)
        cases = {"Closes today": 0, "Closes tomorrow": 1, "Closes in 2 days": 2, "Closes in 1 week": 7,
                 "Closes in 3 weeks": 21, "01/31/2027": 53, "12/31/26": 22, "12/01/2026": -8, "Continuous": 9999,
                 "Open until filled": 9999, "See posting": 9999, "": 9999}
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(jobs.close_days(raw, today), want)

    def test_render_has_sort_control_and_keys(self):
        page = jobs.render([{"id": "1", "agency": "A", "title": "Engineer", "url": "https://x.gov", "salary": "",
                             "category": "", "department": "", "closes": "Closes in 2 days",
                             "posted": "Posted 5 days ago"}], "now")
        self.assertIn('<select id="s" aria-label="Sort">', page)
        self.assertIn('data-new="5"', page)
        self.assertIn('data-close="2"', page)


class RenderTests(unittest.TestCase):
    def test_renders_rows_and_count(self):
        rows = [{"id": "1", "agency": "Carson City", "title": "Plans Examiner",
                 "url": "https://www.governmentjobs.com/x", "salary": "", "category": "",
                 "department": "", "closes": "", "posted": ""}]
        page = jobs.render(rows, "Dec 08, 2026")
        self.assertIn("Plans Examiner", page)
        self.assertIn("Dec 08, 2026", page)


if __name__ == "__main__":
    unittest.main()
