"""Run locally with python3 tests/quick.py using Playwright and Chromium."""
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
    page.goto(url)
    page.click('#ratedBtn')
    assert page.inner_text('#ratedStatus') == '95 rated · 0 watched without a score'
    titles = page.locator('#ratedList strong').all_text_contents()
    for title in ['The Internship (2013)', 'The Intern (2015)', 'Four Christmases (2008)',
                  'Fast Times at Ridgemont High (1982)', 'Official Secrets (2019)',
                  'Office Christmas Party (2016)', "Don't Look Up (2021)"]:
        assert titles.count(title) == 1
    assert page.locator('#ratedList .small-chip').count() == 95
    assert page.locator('#ratedList .small-chip', has_text='Aidan').count() == 95
    for title, score in [('The Intern',2), ('The Internship',3), ('Four Christmases',4),
                         ('Fast Times at Ridgemont High',2), ('Official Secrets',2),
                         ('Office Christmas Party',3), ("Don't Look Up",2)]:
        row = page.locator('#ratedList li').filter(has_text=title+' (')
        assert row.locator('.small-chip').inner_text() == f'Aidan · {score}/5'
    page.select_option('#quickPerson', '0')
    assert '95 of 95' in page.inner_text('#ratedStatus')
    page.check('#pendingOnly')
    assert page.locator('.quick-row').count() == 0
    page.select_option('#quickPerson', '2')
    assert page.locator('.quick-row').count() == 95
    page.fill('#ratedSearch', 'The Intern')
    assert page.evaluate('document.body.scrollWidth') == width
    assert page.locator('.quick-row').count() == 2
    page.click('.quick-row [data-quick="4"]')
    assert page.locator('.quick-row').count() == 1
    page.click('.quick-row [data-quick="5"]')
    assert '2 of 95' in page.inner_text('#ratedStatus')
    page.select_option('#quickPerson', '1')
    assert page.locator('.quick-row').count() == 2
    page.click('.quick-row [data-quick="1"]')
    page.reload()
    page.click('#ratedBtn')
    page.fill('#ratedSearch', 'The Intern 2015')
    scores = page.inner_text('#ratedList')
    for score in ['Aidan · 2/5', 'Matt · 4/5', 'Owen · 1/5']:
        assert score in scores, scores
    assert not errors and not calls, (errors, calls)
    page.wait_for_load_state('networkidle')
    page.close()
    print(width, 'Quick Rate passed')


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=which('chromium'))
    for width in [320, 1280]:
        check(browser, width)
    browser.close()
