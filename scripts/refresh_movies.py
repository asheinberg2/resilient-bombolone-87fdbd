"""Refresh only factual metadata by stable IMDb ID. Review the diff before deploying."""
import csv
import json
import io
import sys
import urllib.request
from pathlib import Path

source = 'https://api.github.com/repos/TiagoAdriaNunes/imdb_top_5000/contents/app/data/results_with_crew.csv'
if len(sys.argv)>1:
    raw = Path(sys.argv[1]).read_bytes()
else:
    request = urllib.request.Request(source, headers={'Accept':'application/vnd.github.raw+json'})
    with urllib.request.urlopen(request, timeout=45) as response:
        raw = response.read()
records = {r['tconst']: r for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))}
page = Path(__file__).resolve().parents[1] / 'index.html'
before, rest = page.read_text().split('const MORE_MOVIES = [\n')
block, after = rest.split('\n];',1)
output = []
updated = matched = 0
for line in block.splitlines():
    movie = json.loads(line.strip().removesuffix(','))
    title, year, _, _, _, minutes, imdb_id, score, director = movie
    record = records.get(imdb_id)
    if record and record['startYear']==str(year) and record['runtimeMinutes'].isdigit():
        matched += 1
        runtime = int(record['runtimeMinutes'])
        rating = float(record['averageRating'])
        name = record['directors'].strip()
        if 1 <= rating <= 10 and 30 <= runtime <= 360 and name and len(name)<200:
            movie[5:] = [runtime, imdb_id, rating, name]
            updated += (minutes,score,director)!=(runtime,rating,name)
    output.append(' '+json.dumps(movie,ensure_ascii=False).replace('<','\\u003c')+',')
if not matched:
    raise SystemExit('No matching movies. Check the input CSV.')
if updated:
    page.write_text(before+'const MORE_MOVIES = [\n'+'\n'.join(output)+'\n];'+after)
print(f'{matched} matched by IMDb ID and year, {updated} updated.')
