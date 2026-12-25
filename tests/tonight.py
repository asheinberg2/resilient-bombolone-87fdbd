"""Run locally with python3 tests/tonight.py using Playwright and Chromium."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

page_path = Path(__file__).resolve().parents[1] / 'index.html'
url = 'http://localhost/'


def check(browser, width):
    page = browser.new_page(viewport={'width': width, 'height': 800})
    page.set_default_timeout(20000)
    errors = []
    calls = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda req: calls.append(req.url) if '/.netlify/functions/' in req.url else None)
    page.route('**/*', lambda r: r.fulfill(path=page_path, content_type='text/html')
               if r.request.url == url else r.abort())
    page.clock.set_fixed_time("2026-06-01T20:00:00")
    page.goto(url)
    cards = page.locator('.night-card')
    hearts = cards.locator('[data-interest]')

    def picks():
        ids = cards.evaluate_all('els => els.map(el => el.dataset.movie)')
        assert len(set(ids)) == len(ids) == 5
        return ids

    first = picks()
    genres = cards.locator('.movie-meta').evaluate_all('els => els.map(el => el.firstChild.textContent)')
    assert len(set(genres)) >= 2, genres
    assert page.evaluate('document.body.scrollWidth') == width
    assert cards.locator('a.trailer[href*="youtube.com/results"]').count() == 5
    state = page.evaluate('FamilyFilmClub.getState()')
    page.click('#nextFive')
    second = picks()
    assert set(first).isdisjoint(second)
    page.click('#previousFive')
    assert picks() == first
    seen = set(first + second)
    for count in [1, 2, 4]:
        before = picks()
        for i in range(count):
            if hearts.nth(i).get_attribute('aria-pressed') == 'false':
                hearts.nth(i).click()
        page.click('#nextFive')
        new = picks()
        assert new[:count] == before[:count]
        assert seen.isdisjoint(new[count:])
        seen.update(new)
        page.reload()
        assert picks() == new
        assert cards.locator('[aria-pressed=true]').count() == count
        page.click('#decide')
        assert page.get_attribute('#pickResult', 'data-movie') in new[:count]
        page.keyboard.press('Escape')
    hearts.last.click()
    page.click('#nextFive')
    assert page.is_visible('#pickDialog')
    page.keyboard.press('Escape')
    page.click('#restartFive')
    assert picks() == first
    assert page.evaluate('FamilyFilmClub.getState()') == state
    hearts.first.click()
    page.clock.set_fixed_time("2026-06-02T03:59:00")
    page.reload()
    assert picks() == first and page.locator('.kept').count() == 1
    page.clock.set_fixed_time("2026-06-02T04:00:00")
    page.reload()
    assert page.locator('.kept').count() == 0
    current = picks()
    watched = cards.first.locator('[data-open-rate]')
    watched.click()
    page.click('#closeRatingBtn')
    assert picks() == current
    watched.click()
    page.click('[data-set-group="5"]')
    page.click('#doneRatingBtn')
    assert current[0] not in picks()
    page.click('#ratedBtn')
    assert page.inner_text('#ratedCount') == '96'
    assert page.locator('#ratedList [data-open-rate="'+current[0]+'"]').count() == 1
    assert not errors and not calls, (errors, calls)
    print(width, 'passed', first)
    page.close()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=which('chromium'))
    for width in [320, 1280]:
        check(browser, width)
    browser.close()
