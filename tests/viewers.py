"""Run locally with python3 tests/viewers.py using Playwright and Chromium."""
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
    assert page.title() == "Family Movie Night"
    assert "Family Movie Night" in page.inner_text(".logo")
    assert page.inner_text("#syncStatus") == ""
    page.click('#recommendationsBtn')
    assert page.inner_text('#ratedCount') == '95'
    assert page.inner_text('#resultsCount') == '405 movies'
    assert page.locator('.movie-row .prediction').count() == 15
    assert 'imported ratings' in page.locator('#movieGrid .prediction').first.text_content()
    page.evaluate("""() => {
        const state = FamilyFilmClub.getState();
        state.ratings['moneyball-2011'] = {0: 5, 1: 1};
        localStorage.setItem('family_film_club_prototype_v1',JSON.stringify(state));
    }""")
    page.reload()
    page.click('#viewerSettings summary')
    # Visit every nonempty subset with one toggle per step after the first.
    groups = page.evaluate("""() => {
        const buttons = [...document.querySelectorAll('#viewers button')];
        const isOn = b => b.getAttribute('aria-pressed') === 'true';
        const groups = {};
        for(let i=1; i<32; i++){
            const mask = i ^ (i >> 1);
            buttons.forEach((b,j) => {
                if(isOn(b) !== Boolean(mask & (1<<j))) b.click();
            });
            const names = buttons.filter(isOn).map(b=>b.textContent);
            const viewers = FamilyFilmClub.score('The Fighter').individual.map(p=>p.i);
            groups[mask] = {names, viewers, picks:[...document.querySelectorAll('.night-card')].map(c=>c.dataset.movie)};
        }
        return groups;
    }""")
    names = ['Aidan', 'Owen', 'Matt', 'Evan', 'Abby']
    for mask in range(1, 32):
        group = groups[str(mask)]
        indices = [i for i in range(5) if mask & (1 << i)]
        assert group['names'] == [names[i] for i in indices]
        assert group['viewers'] == indices
        assert len(set(group['picks'])) == 5
    # An empty profile cannot give the same imported ratings extra votes.
    fit = page.evaluate("""() => {
        document.querySelector('#everyone').click();
        const all = FamilyFilmClub.score('The Fighter');
        const [aidan, owen] = all.individual;
        return {all:all.avg, pair:(aidan.value+owen.value)/2,
                baseline:aidan.near.filter(o=>o.movie.title==='Moneyball').map(o=>o.rating),
                additional:aidan.matches.map(o=>o.movie.title),
                owenFallback:owen.near.map(o=>o.movie.title),
                owenPersonal:owen.matches.map(o=>o.rating)};
    }""")
    assert fit['all'] == fit['pair'], fit
    assert fit['baseline'] == [5] and 'Moneyball' not in fit['additional']
    assert 'Moneyball' not in fit['owenFallback'] and fit['owenPersonal'] == [1]
    assert groups['1']['picks'] != groups['2']['picks']
    page.click('#everyone')
    page.click('#recommendationsBtn')
    page.fill('#discoverSearch', 'The Fighter')
    row = page.locator('#movieGrid [data-movie="the-fighter-2010"]')
    buttons = page.locator('#viewers button')

    def score():
        return float(row.locator('summary b').text_content().split()[1].split('/')[0])

    for i in [4, 3, 2]:
        buttons.nth(i).click()
    both = score()
    buttons.nth(1).click()
    aidan = score()
    assert 'Aidan rated Moneyball 5/5' in row.text_content()
    buttons.nth(1).click()
    buttons.nth(0).click()
    owen = score()
    assert 'Owen rated Moneyball 1/5' in row.text_content()
    assert row.text_content().count('Moneyball') == 1
    assert 1 <= owen < both < aidan <= 5, (owen, both, aidan)
    row.locator('summary').click()
    assert page.evaluate('document.body.scrollWidth') == width
    page.click('#pickTonight')
    assert 'Owen rated' in page.text_content('#pickResult')
    page.keyboard.press('Escape')
    page.click('#everyone')
    assert page.locator('#viewers [aria-pressed=true]').count() == 5
    page.click('#ratedBtn')
    page.fill('#ratedSearch', 'Air 2023')
    assert '4/5' in page.inner_text('#ratedList')
    assert not errors and not calls, (errors, calls)
    print(width, 'passed. Simulated scores:', aidan, both, owen)
    page.close()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=which('chromium'))
    for width in [320, 1280]:
        check(browser, width)
    browser.close()
