"""Build only the V3 Pages assets. Each remote source can fail independently."""
import concurrent.futures as cf
import datetime as dt
import email.utils, html, io, json, os, re, time, urllib.request
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image

out = Path('_sky_site')
out.mkdir(exist_ok=True)
now = int(time.time()*1000)
checks = {}
def get(url, limit=3000000):
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={'User-Agent':'SKYFamilyWall/3 (github.com/subbu0111/sky-screensaver)'})
            with urllib.request.urlopen(req,timeout=8) as f:
                data=f.read(limit+1)
                if len(data)<=limit:
                    return data
        except Exception:
            time.sleep(1)
    raise ValueError('unavailable')

photos = [
 ('2205','Cosmic Cliffs','Radiation from young stars is carving a coastline into this cloud of gas and dust.'),
 ('2208','Stephan’s Quintet','Four of these galaxies are close neighbours. The fifth sits much closer to Earth.'),
 ('2209','Webb’s First Deep Field','The arcs are distant galaxies. Gravity bends their light as it passes a massive cluster.'),
 ('2207','Southern Ring Nebula','Two infrared views reveal layers of gas shed by a dying star.'),
 ('2216','Pillars of Creation','Look for red points along the edges of the columns. These are young stars forming in the dust.')]
def photo(row):
    code,title,body=row
    name='weic'+code+'a'
    for size in ('large','publicationjpg','screen'):
        try:
            im=Image.open(io.BytesIO(get(f'https://cdn.esawebb.org/archives/images/{size}/{name}.jpg',42000000)))
            if im.width<1280 or im.height<720 or im.width*im.height>80000000:
                continue
            im.thumbnail((3000,3000))
            im.convert('RGB').save(out/(name+'.jpg'),quality=91)
            checks[title]=f'{im.width} × {im.height}'
            return dict(title=title,body=body,image=name+'.jpg',url='https://esawebb.org/images/'+name+'/')
        except Exception:
            continue
    checks[title]='Unavailable'

def news():
    for url in ['https://science.nasa.gov/feed/','https://www.nasa.gov/feed/','https://www.esa.int/rssfeed/Our_Activities/Space_Science']:
        try:
            items=[]
            for x in ET.fromstring(get(url)).findall('.//item'):
                try:
                    stamp=int(email.utils.parsedate_to_datetime(x.findtext('pubDate')).timestamp()*1000)
                    link=x.findtext('link')
                    title=html.unescape(x.findtext('title')).strip()
                    if (0<=now-stamp<7*86400000 and re.match(r'https://([\w-]+\.)*(nasa\.gov|esa\.int)/',link)
                        and re.search('discover|finds?|reveals?|detec|research|galax|exoplanet|webb|hubble|nebula|asteroid|observations?|scientists',title,re.I)):
                        items.append(dict(title=title,url=link,at=stamp))
                except Exception:
                    continue
            if items:
                checks[url]='OK'
                return sorted(items,key=lambda x:-x['at'])[:8]
            checks[url]='No recent matches'
        except Exception:
            checks[url]='Unavailable'
    return []

def weather():
    for model in ['', '&models=ecmwf_ifs025']:
        try:
            d=json.loads(get('https://api.open-meteo.com/v1/forecast?latitude=17.51&longitude=78.31&hourly=temperature_2m,cloud_cover,precipitation_probability,relative_humidity_2m&timeformat=unixtime&forecast_days=2'+model))['hourly']
            assert len(d['time'])>=24
            checks['Open-Meteo'+model]='OK'
            return d
        except Exception:
            checks['Open-Meteo'+model]='Unavailable'

with cf.ThreadPoolExecutor(4) as pool:
    feed=pool.submit(news)
    forecast=pool.submit(weather)
    images=list(filter(None,pool.map(photo,photos)))
data=json.loads(Path('SKY-ss-v2-data.json').read_text())
payload=dict(at=now,run=os.environ['GITHUB_RUN_ID'],version=os.environ['GITHUB_SHA'],checks=checks,
             photos=images,news=feed.result(),weather=forecast.result(),
             daily={k:data[k] for k in ['date','history','quizzes','places','scales','words']})
(out/'sky3.json').write_text(json.dumps(payload,ensure_ascii=False))
page=Path('SKY-ss-v3.html').read_text().replace('__BUILD__',payload['version'])
(out/'SKY-ss-v3.html').write_text(page)
print(checks)
