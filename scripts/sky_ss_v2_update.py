"""Generate V2 content independently of the television and ChatGPT."""
import datetime as dt
import html, json, math, os, pathlib, re, time, urllib.parse, urllib.request
import astronomy as a
ROOT=pathlib.Path(__file__).resolve().parents[1]
IST=dt.timezone(dt.timedelta(hours=5,minutes=30))
NOW=dt.datetime.now(IST)
DAY=NOW.date().isoformat()
OUT=ROOT/"SKY-ss-v2-data.json"
HEALTH=ROOT/"SKY-health.json"
UA="SKY/2.0 (https://github.com/subbu0111/sky-screensaver; educational screensaver)"
report={}
def read(p,default):
    try:return json.loads(p.read_text())
    except (OSError,ValueError):return default
old=read(OUT,{})
base=read(ROOT/"SKY-ss-data.json",{})
template=json.loads(re.search(r'<script[^>]+id="fallback"[^>]*>(.*?)</script>',(ROOT/"SKY-ss-v2.html").read_text(),re.S)[1])
def fetch(url):
    for i in range(2):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/json"})
            with urllib.request.urlopen(req,timeout=12) as r:return json.load(r)
        except Exception:
            if i:raise
            time.sleep(1)
def wiki(params,host="en.wikipedia.org"):
    return fetch("https://"+host+"/w/api.php?"+urllib.parse.urlencode(dict(params,format="json",formatversion=2)))
def check(name,func):
    try:
        v=func()
        if not v:raise ValueError("No eligible data returned")
        report[name]={"status":"PASS","detail":"Validated response"}
        return v
    except Exception as e:
        report[name]={"status":"FAIL","detail":str(e)[:150]}
        print(name,repr(e))
        return None
def source(topic):
    return "https://en.wikipedia.org/wiki/"+urllib.parse.quote(topic.replace(" ","_"),safe="")
def clean(s):
    return " ".join(html.unescape(re.sub(r"<[^>]*>","",s or "")).split())
def stamp(t):
    if t is None:return "not within search window"
    u=t.Utc()
    if u.tzinfo is None:u=u.replace(tzinfo=dt.timezone.utc)
    return u.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")
def utc(t):
    u=t.Utc()
    if u.tzinfo is None:u=u.replace(tzinfo=dt.timezone.utc)
    return u.astimezone(dt.timezone.utc).strftime("%d %b %Y, %H:%M UTC")
def make(t):
    return a.Time.Parse(t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
def sky():
    start=make(NOW.replace(hour=0,minute=0,second=0,microsecond=0))
    evening=make(NOW.replace(hour=20,minute=0,second=0,microsecond=0))
    q=a.SearchMoonQuarter(start)
    phase=["New Moon","First quarter Moon","Full Moon","Last quarter Moon"][q.quarter]
    hy=a.Observer(17.385,78.4867,0)
    def rises(obs):
        return a.SearchRiseSet(a.Body.Moon,obs,a.Direction.Rise,start,2)
    def moonset(obs):
        return a.SearchRiseSet(a.Body.Moon,obs,a.Direction.Set,start,2)
    def visible(obs):
        found=[]
        for name in ("Venus","Mars","Jupiter","Saturn"):
            pos=a.Equator(getattr(a.Body,name),evening,obs,True,True)
            hor=a.Horizon(evening,obs,pos.ra,pos.dec,a.Refraction.Normal)
            if hor.altitude>=15:found.append((name,round(hor.altitude),round(hor.azimuth)))
        return sorted(found,key=lambda x:-x[1])
    def direction(az):return ["N","NE","E","SE","S","SW","W","NW"][round(az/45)%8]
    def timing(t):
        return stamp(t).split(", ")[-1] if t else "not found"
    def city_note(name,lat,lon):
        obs=a.Observer(lat,lon,0)
        v=visible(obs)
        return name+": "+(", ".join(x[0]+" "+direction(x[2]) for x in v[:2]) if v else "no bright planet above 15°")
    v=visible(hy)
    local=(", ".join(x[0]+" "+str(x[1])+"° high, "+direction(x[2]) for x in v[:3]) if v else "No listed bright planet above 15° at 8 PM.")
    h= {"title":"Hyderabad tonight","body":"8 PM IST: "+local+". Moonrise "+stamp(rises(hy))+"; moonset "+stamp(moonset(hy))+". Clear skies required.","when":"Next lunar phase · "+phase+" · "+stamp(q.time),"source":"https://github.com/cosinekitty/astronomy","source_label":"Astronomy Engine · computed horizon positions"}
    india={"title":"India's night sky","body":"8 PM IST • "+ " • ".join(city_note(*z) for z in [("Delhi",28.61,77.21),("Mumbai",19.08,72.88),("Chennai",13.08,80.27),("Kolkata",22.57,88.36)])+". Conditions vary by location.","when":phase+" · "+stamp(q.time),"source":h["source"],"source_label":"Calculated for representative Indian cities"}
    solar=a.SearchGlobalSolarEclipse(start)
    lunar=a.SearchLunarEclipse(start)
    event=min([(q.time,phase),(solar.peak,"Solar eclipse ("+solar.kind.name.lower()+")"),(lunar.peak,"Lunar eclipse ("+lunar.kind.name.lower()+")")],key=lambda x:x[0].ut)
    world={"title":event[1],"body":"Next global event among lunar phases and eclipses. Upcoming solar eclipse: "+utc(solar.peak)+". Upcoming lunar eclipse: "+utc(lunar.peak)+". Eclipse visibility varies by location.","when":utc(event[0])+" · "+stamp(event[0]),"source":h["source"],"source_label":"Astronomy Engine · global events"}
    return {"hyderabad":h,"india":india,"world":world}
def licensed(info):
    m=info.get("extmetadata",{})
    lic=clean(m.get("LicenseShortName",{}).get("value",""))
    author=clean(m.get("Artist",{}).get("value",""))
    url=info.get("thumburl") or info.get("url","")
    licurl=clean(m.get("LicenseUrl",{}).get("value",""))
    if not url.startswith("https://upload.wikimedia.org/"):return None
    if not (lic in ("Public domain","CC0","CC0 1.0") or (lic.startswith("CC BY") and "NC" not in lic and "ND" not in lic and author and licurl)):return None
    if not info.get("mime","image/jpeg") in ("image/jpeg","image/png","image/webp"):return None
    return dict(image=url,image_credit=(author+" · "+lic).strip(" ·")[:200],image_source=info["descriptionurl"],image_license_url=licurl)
def image(x):
    if x.get("image") and x.get("image_credit"):return True
    topic=x.get("topic")
    if not topic:return False
    for k in ("facts","stories","places","space"):
        for p in old.get(k,[]):
            if p.get("topic")==topic and p.get("image") and p.get("image_credit"):
                x.update({key:p[key] for key in ("image","image_credit","image_source","image_license_url") if key in p})
                return True
    try:
        p=wiki({"action":"query","prop":"pageimages","piprop":"name","pilicense":"free","redirects":1,"titles":topic})["query"]["pages"][0]
        if p.get("pageimage"):
            f=wiki({"action":"query","prop":"imageinfo","iiprop":"url|mime|extmetadata","iiurlwidth":1280,"titles":"File:"+p["pageimage"]})["query"]["pages"][0]
            result=licensed(f["imageinfo"][0])
            if result:x.update(result);return True
    except Exception as e:print("Primary image fallback",topic,str(e)[:80])
    # Search within the article's own image list rather than arbitrary unrelated images.
    try:
        p=wiki({"action":"query","prop":"images","imlimit":20,"redirects":1,"titles":topic})["query"]["pages"][0]
        titles=[i["title"] for i in p.get("images",[]) if re.search(r"\.(jpg|jpeg|png|webp)$",i["title"],re.I) and not re.search(r"logo|icon|flag|map|symbol|coat of arms",i["title"],re.I)][:6]
        if not titles:return False
        pages=wiki({"action":"query","prop":"imageinfo","iiprop":"url|mime|extmetadata","iiurlwidth":1280,"titles":"|".join(titles)})["query"]["pages"]
        for p in pages:
            if not p.get("imageinfo"):continue
            result=licensed(p["imageinfo"][0])
            if result:x.update(result);return True
    except Exception as e:print("Secondary image fallback",topic,str(e)[:80])
    return False
def usable_image(url):
    if not isinstance(url,str) or not url.startswith("https://"):return False
    try:
        req=urllib.request.Request(url,headers={"User-Agent":UA,"Range":"bytes=0-1023","Accept":"image/*"})
        with urllib.request.urlopen(req,timeout=12) as r:
            if not r.headers.get_content_type().startswith("image/"):return False
            chunk=r.read(1024)
            return bool(chunk)
    except Exception:return False
def apod():
    key=os.getenv("NASA_API_KEY") or "DEMO_KEY"
    try:
        p=fetch("https://api.nasa.gov/planetary/apod?"+urllib.parse.urlencode({"api_key":key}))
    except Exception:
        raise RuntimeError("NASA APOD request failed")
    if p.get("media_type")!="image" or p.get("copyright") or not p.get("title"):raise ValueError("APOD not a confirmed reusable still image")
    normal=p.get("url","")
    hd=p.get("hdurl","")
    hd_ok=usable_image(hd)
    normal_ok=usable_image(normal) if normal!=hd else hd_ok
    if not (hd_ok or normal_ok):raise ValueError("APOD image URLs unavailable")
    date=p.get("date","")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",date):raise ValueError("APOD date missing")
    link="https://apod.nasa.gov/apod/ap"+date[2:].replace("-","")+".html"
    # First short complete sentence where possible, not an invented explanation.
    explanation=" ".join(p.get("explanation","").split())
    first=re.split(r"(?<=[.!?])\s+",explanation,maxsplit=1)[0]
    body=first if 15<=len(first)<=180 else "Explore this astronomical image and its scientific explanation at NASA APOD."
    return dict(title=p["title"][:100],body=body,image=normal if normal_ok else hd,image_hd=hd if hd_ok else "",image_credit="NASA APOD · original credit on source",image_source=link,source=link,source_label="NASA Astronomy Picture of the Day",image_date=date,nasa_feature=True)
def history():
    p=fetch("https://en.wikipedia.org/api/rest_v1/feed/onthisday/events/"+NOW.strftime("%m/%d"))
    events=p["events"]
    deny=re.compile(r"\b(war|attack|bomb|kill|death|massacre|crash|disaster|military|assassin|battle|nuclear|riot|suicide|terror|murder|weapon|fire|dead|injured|execution|slavery|rape|violence|shooting)\b",re.I)
    allow=re.compile(r"\b(opened|invented|published|discovered|launched|founded|established|premiered|completed|inaugurated|introduced|first|adopted|released|began|announced|declared|proclaimed|signed|recognized|recognised|won|elected)\b",re.I)
    indian=re.compile(r"\b(India|Indian|ISRO|Delhi|Mumbai|Bombay|Calcutta|Kolkata|Chennai|Madras|Hyderabad|Bangalore|Bengaluru|Tamil Nadu|Telangana|Kerala|Punjab|Maharashtra|Bengal)\b",re.I)
    out={}
    for e in events:
        body=e.get("text","")
        pages=e.get("pages",[])
        if not (30<=len(body)<=240 and pages and allow.search(body) and not deny.search(body)):continue
        k="india" if indian.search(body) else "world"
        if k in out:continue
        topic=pages[0]["title"]
        out[k]=dict(title=str(e["year"])+" · "+NOW.strftime("%d %B"),body=body,topic=topic,source=source(topic),source_label="Wikipedia · On this day · CC BY-SA")
    return out
def daily_quizzes():
    # Stable across retries on the same IST date; fresh mathematical values daily.
    import random
    rng=random.Random(NOW.date().toordinal())
    curated=list(template["quizzes"])
    generated=[]
    def add(question,answer,distractors,explanation):
        opts=[str(answer)]+[str(v) for v in distractors]
        if len(set(opts))!=4:return
        rng.shuffle(opts)
        generated.append(dict(question=question,options=opts,answer=opts.index(str(answer)),explanation=explanation,category="math"))
    for i in range(12):
        price=20*rng.randint(20,125); pct=rng.choice([5,10,15,20,25,30])
        ans=price*(100-pct)//100
        add(f"A ₹{price} item is {pct}% off. What is the sale price?",f"₹{ans}",[f"₹{ans+20}",f"₹{ans-20}",f"₹{price}"],f"Multiply ₹{price} by {100-pct}/100 to get ₹{ans}.")
        n=rng.randint(5,35); b=rng.randint(2,9); c=rng.randint(2,19)
        add(f"Solve {b}x + {c} = {b*n+c}. What is x?",n,[n-2,n+1,n+3],f"Subtract {c}, then divide by {b} to get {n}.")
        w=rng.randint(4,18); l=rng.randint(20,45)
        add(f"A rectangle is {w} cm wide and {l} cm long. What is its area in cm²?",w*l,[w*l+4,w*l-w,w*l+l],f"Area = {w} × {l} = {w*l} cm².")
        start=rng.randint(3,90); step=rng.randint(2,12)
        seq=[start+j*step+j*(j-1) for j in range(5)]
        add("What comes next? "+", ".join(map(str,seq[:4]))+", …",seq[4],[seq[4]-2,seq[4]+2,seq[4]+4],f"The gaps grow by 2 each time; the next gap is {seq[4]-seq[3]}.")
        speed=rng.randint(25,95); t=rng.randint(2,6)
        add(f"A vehicle travels {speed*t} km in {t} hours. Average speed in km/h?",speed,[speed-5,speed+5,speed+10],f"Distance ÷ time = {speed*t} ÷ {t} = {speed} km/h.")
    unique={q["question"]:q for q in curated+generated}
    return list(unique.values())
def validate(d):
    assert d["date"]==DAY and all(d[k] for k in ("facts","stories","places","quizzes","words","wellness","space","scales"))
    assert len(d["scales"])>=5
    assert len(d["quizzes"])>=90 and len({q["question"] for q in d["quizzes"]})==len(d["quizzes"])
    for q in d["quizzes"]:
        assert 0<=q["answer"]<4 and len(q["options"])==4 and len(set(q["options"]))==4 and q["explanation"]
    for k in ("hyderabad","india","world"):assert all(d["astronomy"][k].get(n) for n in ("title","body","when","source"))
    for x in d["history"].values():assert x.get("source") and x.get("body")
    for k in ("facts","stories","places","space"):
        for x in d[k]:
            if x.get("image"):assert x.get("image_credit") and x["image"].startswith("https://")
def atomic(p,d):
    t=p.with_suffix(".tmp");t.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n");t.replace(p)
data={**template,**base,"date":DAY,"generated_at":NOW.isoformat(timespec="seconds"),"scales":template["scales"],"quizzes":daily_quizzes(),"quiz_date":DAY}
data["space"]=list(template["space"])
# Astronomy calculations are mandatory: preserve the previous publication if they fail.
data["astronomy"]=check("Astronomy Engine (Hyderabad, India, world)",sky)
hist=check("Historical events feed",history)
data["history"]=hist or (old.get("history",{}) if old.get("date")==DAY else {})
if "india" not in data["history"] and NOW.strftime("%m-%d")=="12-12":
    data["history"]["india"]={"title":"1911 · 12 December","body":"At the Delhi Durbar, the decision to move the capital of British India from Calcutta to Delhi was announced.","topic":"Delhi Durbar","source":"https://delhiarchives.delhi.gov.in/archives/history","source_label":"Delhi Archives · verified historical record"}
for k in ("india","world"):
    report["History "+k]={"status":"PASS" if k in data["history"] else "UNAVAILABLE","detail":"Eligible same-date item only"}
pic=check("NASA APOD (reusable still image)",apod)
archive={"title":"Cosmic Cliffs","body":"Webb's infrared vision reveals newborn stars behind the dust of the Carina Nebula, about 7,600 light-years away.","image":"https://cdn.esawebb.org/archives/images/screen/weic2205a.jpg","image_hd":"https://cdn.esawebb.org/archives/images/publicationjpg/weic2205a.jpg","image_credit":"NASA, ESA, CSA, STScI","image_source":"https://esawebb.org/images/weic2205a/","source":"https://science.nasa.gov/asset/webb/cosmic-cliffs-in-the-carina-nebula-nircam-image/","source_label":"NASA Webb archive","image_date":"2022-07-12","nasa_feature":True}
if pic:
    data["space"].insert(0,pic)
else:
    prior=next((p for p in old.get("space",[]) if p.get("source_label")=="NASA Astronomy Picture of the Day" and p.get("nasa_feature") and p.get("image")),None)
    if prior and (usable_image(prior.get("image_hd")) or usable_image(prior.get("image"))):
        data["space"].insert(0,prior)
        report["NASA image fallback"]={"status":"PASS","detail":"Reused last accessible APOD; original date retained"}
    else:
        check("NASA Webb archive image",lambda:usable_image(archive["image_hd"]) or usable_image(archive["image"]))
        data["space"].insert(0,archive)
# Keep a matching archive image available even if APOD fails on the TV.
if data["space"][0].get("source_label")!="NASA Webb archive":data["space"].append(archive)
# Limit requests: enrich today's lead entries; others retain editorial text.
for k in ("facts","stories","places","space"):
    if data[k][0].get("topic"):
        ok=check("Licensed image "+k,lambda k=k:image(data[k][0]))
for x in data["history"].values():
    try:image(x)
    except Exception:pass
validate(data)
data["api_checks"]=report
atomic(OUT,data)
atomic(HEALTH,{"date":DAY,"generated_at":data["generated_at"],"run_id":os.getenv("GITHUB_RUN_ID","local"),"api_checks":report,"base_api_checks":base.get("api_checks",{}),"quiz_curated":len(template["quizzes"]),"quiz_total":len(data["quizzes"]),"quiz_date":DAY,"schedule_ist":["06:00","07:00","08:00"],"quality_gate":"PASS","note":"Generation status; public deployment is verified separately in Actions."})
print(json.dumps(report,indent=2))
if os.getenv("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
        f.write("\n## SKY V2 checks\n"+ "\n".join("- "+k+": **"+v["status"]+"** — "+v["detail"] for k,v in report.items())+"\n")
