"""
HZZ (burzarada.hzz.hr) scraper using Playwright.
"""

from dataclasses import dataclass
from urllib.parse import urljoin
from playwright.sync_api import Page, TimeoutError as PWTimeout

URL = "https://burzarada.hzz.hr/Posloprimac_RadnaMjesta.aspx"

ZUPANIJA_VALUE = "15"
SEARCH_TERM = "farmaceutski"


@dataclass
class Job:
    site: str
    job_id: str
    title: str
    location: str = ""
    employer: str = ""
    deadline: str = ""
    url: str = ""
    text: str = ""


def scrape(page: Page) -> list[Job]:

    print("[HZZ] Opening website")

    page.goto(
        URL,
        wait_until="domcontentloaded",
        timeout=300000
    )

    print("[HZZ] Website loaded successfully")

    # Step 1: Open county panel
    print("[HZZ] Opening county panel")

    zup_toggle = page.locator(
        'a[data-action="toggle"][data-side="left"]'
    ).first

    zup_toggle.wait_for(
        state="visible",
        timeout=60000
    )

    zup_toggle.click()

    # Step 2: Select county
    print("[HZZ] Selecting county")

    radio = page.locator(
        f'#ctl00_MainContent_rblZupanija_{ZUPANIJA_VALUE}'
    )

    radio.wait_for(
        state="visible",
        timeout=60000
    )

    if not radio.is_checked():
        with page.expect_event(
            "domcontentloaded",
            timeout=120000
        ):
            radio.check()

    print("[HZZ] County selected successfully")

    # Step 3: Enter search term
    print(f"[HZZ] Entering search term: {SEARCH_TERM}")

    search_box = page.locator('#txtSearch')

    search_box.wait_for(
        state="visible",
        timeout=60000
    )

    search_box.fill(SEARCH_TERM)

    # Step 4: Search
    print("[HZZ] Clicking search")

    search_button = page.locator('#btnSearch')

    search_button.wait_for(
        state="visible",
        timeout=60000
    )

    with page.expect_event(
        "domcontentloaded",
        timeout=120000
    ):
        search_button.click()

    print("[HZZ] Search postback completed")

    # Step 5: Parse results
    jobs = _parse_cards(page)

    print(f"[HZZ] Successfully scraped {len(jobs)} jobs")

    return jobs


def _parse_cards(page: Page) -> list[Job]:

    jobs: list[Job] = []

    titles = page.locator('a.TitleLink')
    count = titles.count()

    print(f"[HZZ] Found {count} result cards")

    for i in range(count):

        a = titles.nth(i)
        href = a.get_attribute("href") or ""

        job_id = ""

        if "WebSifra=" in href:
            job_id = href.split("WebSifra=")[1].split("&")[0]

        title = (a.inner_text() or "").strip()

        card = a.locator(
            'xpath=ancestor::div[contains(@class,"row")][1]'
        )

        try:
            card_text = card.inner_text(timeout=10000)
        except PWTimeout:
            card_text = title

        def span_by_suffix(suffix: str) -> str:

            loc = card.locator(f'span[id$="{suffix}"]')

            try:
                if loc.count():
                    return (loc.first.inner_text() or "").strip()
            except PWTimeout:
                pass

            return ""

        location = span_by_suffix("MjeNazivLabel")
        employer = span_by_suffix("PosNazivLabel")
        deadline = span_by_suffix("RadMjeRokPrijaveLabel")

        full_url = urljoin(URL, href) if href else URL

        jobs.append(Job(
            site="hzz",
            job_id=job_id or full_url,
            title=title,
            location=location,
            employer=employer,
            deadline=deadline,
            url=full_url,
            text=card_text,
        ))

    return jobs
