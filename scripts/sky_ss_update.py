import datetime as dt, json, pathlib, re, urllib.request, urllib.parse, html, os, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
IST=dt.timezone(dt.timedelta(hours=5,minutes=30))
NOW=dt.datetime.now(IST)
OUT=ROOT/"SKY-ss-data.json"
USER_AGENT="SKY-Screensaver/1.2 (https://github.com/subbu0111/sky-screensaver; personal educational display)"
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":USER_AGENT,"Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=20) as r: return json.load(r)
def wiki(params):
    return fetch("https://en.wikipedia.org/w/api.php?"+urllib.parse.urlencode(dict(params,format="json",formatversion=2)))
def clean(s):
    return html.unescape(re.sub(r"<[^>]*>","",s or "")).strip()
def article(topic):
    return "https://en.wikipedia.org/wiki/"+urllib.parse.quote(topic.replace(" ","_"),safe="")
def photo(item):
    p=wiki({"action":"query","prop":"pageimages","piprop":"name","redirects":1,"titles":item["topic"]})["query"]["pages"][0]
    name=p["pageimage"]
    f=wiki({"action":"query","prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1600,"titles":"File:"+name})["query"]["pages"][0]["imageinfo"][0]
    m=f["extmetadata"]; lic=clean(m.get("LicenseShortName",{}).get("value","")); author=clean(m.get("Artist",{}).get("value",""))
    if not ((lic.startswith("CC BY") and "NC" not in lic and "ND" not in lic and author) or lic in ("Public domain","CC0","CC0 1.0")): return False
    url=f.get("thumburl") or f.get("url","")
    if not url.startswith("https://upload.wikimedia.org/"): return False
    item.update(image=url,image_credit=(author+" · "+lic).strip(" ·"),image_source=f["descriptionurl"],image_license_url=clean(m.get("LicenseUrl",{}).get("value","")))
    return True
def summary(topic):
    p=wiki({"action":"query","prop":"extracts","exintro":1,"explaintext":1,"exsentences":2,"redirects":1,"titles":topic})["query"]["pages"][0]
    body=" ".join(p["extract"].split())
    if not 40<=len(body)<=380: raise ValueError("Article summary length")
    return body
def check(label,fn):
    try:
        value=fn()
        report[label]={"status":"PASS","detail":"Live response validated"}
        return value
    except Exception as e:
        report[label]={"status":"FAIL","detail":str(e)[:180]}
        print(label,repr(e))
        return None
def weather():
    d=fetch("https://api.open-meteo.com/v1/forecast?latitude=17.385&longitude=78.4867&current=temperature_2m,apparent_temperature,weather_code&daily=sunrise,sunset&timezone=Asia%2FKolkata&forecast_days=1")
    assert isinstance(d["current"]["temperature_2m"],(float,int))
    assert d["daily"]["sunrise"][0] and d["daily"]["sunset"][0]
    return d
def history():
    d=fetch("https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/"+NOW.strftime("%m/%d"))
    assert isinstance(d["selected"],list) and d["selected"]
    return d["selected"]
def historical_item(events):
    allow=re.compile(r"\b(opened|invented|published|discovered|launched|founded|established|premiered)\b",re.I)
    deny=re.compile(r"\b(war|attack|bomb|kill|death|massacre|crash|disaster|military|assassin|battle|nuclear|riot|suicide|terror|murder|weapon|fire|dead|injured)\b",re.I)
    for e in events or []:
        body=e.get("text",""); pages=e.get("pages",[])
        if 35<=len(body)<=260 and pages and allow.search(body) and not deny.search(body):
            topic=pages[0]["title"]
            return dict(topic=topic,title=str(e["year"])+" · On this day",body=body,source=article(topic))
def item(topic,title,body):
    return dict(topic=topic,title=title,body=body,source=article(topic))
facts=[
("Octopus","Three hearts, one remarkable animal.","Two hearts pump blood to the gills and one pumps blood to the rest of the body."),
("Venus","A rotation longer than a year.","Venus takes longer to rotate once than to complete its orbit of the Sun."),
("Honey bee","A dance with directions.","Honey bees use a waggle dance to communicate the direction and distance of food."),
("Tardigrade","Tiny survivors.","Some tardigrades survive extreme conditions by entering a dormant state."),
("Saturn","A world of ice rings.","Saturn's rings consist mostly of water ice, with smaller amounts of rocky material."),
("Coral reef","Living architecture.","Reef-building corals create skeletons that support rich marine ecosystems."),
("Mantis shrimp","A remarkable eye.","Mantis shrimp have specialized eyes capable of detecting polarized light."),
("Antarctica","A frozen desert.","Antarctica is a desert because it receives very little precipitation."),
("Whale shark","The gentle giant.","The whale shark is the largest living fish and feeds mainly by filtering small organisms."),
("Aurora","Light from the sky.","Auroras occur when charged particles interact with gases in the upper atmosphere."),
("Sequoia sempervirens","Trees that touch the sky.","Coast redwoods are among the tallest living trees."),
("Platypus","An egg-laying mammal.","The platypus belongs to a small group of living mammals that lay eggs."),
("Neutron star","A remarkably dense star.","Neutron stars form from collapsed stellar cores and contain extraordinarily dense matter."),
("Dragonfly","An aerial specialist.","Dragonflies can move their two pairs of wings independently for agile flight."),
("Penguin","Wings made for swimming.","Penguins use their flipper-like wings to propel themselves underwater."),
("Banyan","A tree with many trunks.","A banyan develops aerial roots that can become supporting trunks."),
("Moon","The far side is not always dark.","Both sides of the Moon receive sunlight as it orbits Earth."),
("Elephant","Communication beneath our feet.","Elephants can use low-frequency calls and detect vibrations."),
("Bioluminescence","Life that makes light.","Many organisms produce light through chemical reactions."),
("Snowflake","Six-sided symmetry.","Snow crystals commonly grow with hexagonal symmetry."),
("Archerfish","A fish with aim.","Archerfish can knock insects into water using jets of water."),
("Hummingbird","A bird that flies backward.","Hummingbirds can hover and fly backward using their specialized wing motion."),
("Mercury (planet)","A surprising solar day.","A solar day on Mercury lasts two Mercury years."),
("Sea otter","Tools in the ocean.","Sea otters sometimes use rocks to open hard-shelled prey."),
("Fungus","A world of decomposers.","Many fungi recycle nutrients by breaking down organic material."),
("Gecko","Nature's grip.","Many geckos climb smooth surfaces using microscopic structures on their toes."),
("Ozone layer","An invisible shield.","Stratospheric ozone absorbs much of the Sun's harmful ultraviolet radiation."),
("Drosera","A plant with a trap.","Sundews catch small insects using sticky secretions on their leaves."),
("Great Barrier Reef","A vast living system.","The Great Barrier Reef is an extensive network of reefs off Australia."),
("Jupiter","A giant storm.","Jupiter's Great Red Spot is a long-lived atmospheric storm."),
("Arctic tern","A journey between poles.","Arctic terns undertake extraordinary migrations between northern and southern regions."),
("Mycorrhiza","Partners beneath the soil.","Many plants form associations with fungi that help exchange nutrients.")]
stories=[
("Bluetooth","Why is it called Bluetooth?","The name recalls Harald Bluetooth, a medieval Danish king; the technology was intended to unite devices."),
("0","How did zero become a number?","Indian mathematicians made foundational contributions to zero as a number and its arithmetic."),
("Paper","Where did paper come from?","Early papermaking developed in China, where plant fibers were processed into sheets."),
("Chess","Where did chess begin?","Modern chess is generally traced to early games such as chaturanga in India."),
("Compass","How did we find north?","Magnetic compasses developed from knowledge of lodestone and transformed navigation."),
("Umbrella","Why carry an umbrella?","Sunshades and rain shields have a long history across ancient civilizations."),
("Calendar","Why do we need calendars?","Calendars organize recurring cycles of days, seasons and years."),
("Tea","How did tea travel the world?","Tea drinking developed in Asia and spread through trade, cultivation and migration."),
("Printing press","What changed the printed word?","Movable type developed in East Asia; Gutenberg's European press helped expand mass printing."),
("Bicycle","How did the bicycle evolve?","Early two-wheeled machines were pushed by foot; pedals and chain drives arrived later."),
("Telephone","How did voices travel along wires?","Early telephones converted sound vibrations into electrical signals."),
("Braille","Reading through touch.","Louis Braille developed a raised-dot writing system in the nineteenth century."),
("Microscope","How did the tiny world become visible?","Compound microscopes use multiple lenses to magnify small objects."),
("Telescope","How did we see distant worlds?","Early optical telescopes used lenses to gather and focus light."),
("Paper clip","A little bend of wire.","The familiar paper clip holds sheets together using the springiness of metal."),
("Refrigerator","How do we keep food cool?","Mechanical refrigeration moves heat away from an enclosed space."),
("Fountain pen","Why did ink need a reservoir?","Fountain pens store ink inside the pen and regulate its flow to the nib."),
("Camera obscura","Before the photograph.","A small opening can project an inverted image of the outside world onto a surface."),
("Alphabet","How did writing become simpler?","Alphabetic systems use a small set of symbols to represent speech sounds."),
("Postal service","How did letters travel?","Organized postal systems used relay routes and couriers to carry messages."),
("Barometer","How can air be weighed?","A barometer measures atmospheric pressure, a useful clue to changing weather."),
("Thermometer","How did we measure temperature?","Early thermometers relied on changes in materials as they warmed or cooled."),
("Seismometer","How do we record earthquakes?","Seismometers detect and record ground motion."),
("GPS","How does a phone find its position?","Satellite navigation estimates location using timed signals from multiple satellites."),
("Semaphore","How did messages travel before radio?","Visual signaling systems transmitted messages using flags or moving arms."),
("Sundial","Telling time with shadows.","A sundial uses the Sun's apparent movement to indicate time."),
("Abacus","Calculating before electronics.","An abacus uses movable counters to represent numbers."),
("Jacquard machine","From weaving to computing.","Punched cards controlled complex patterns in Jacquard looms."),
("Morse code","A language of signals.","Morse code represents characters using short and long signals."),
("Kaleidoscope","Why do patterns repeat?","Mirrors produce repeated symmetrical images of objects inside a kaleidoscope."),
("Zipper","How do two rows become one?","A sliding mechanism interlocks or separates two rows of teeth."),
("World Wide Web","How did the web begin?","Tim Berners-Lee proposed the World Wide Web at CERN in 1989.")]
places=[
("Dolomites","Italy","Dramatic limestone peaks and alpine lakes."),
("Cappadocia","Türkiye","Distinctive rock formations and historic cave dwellings."),
("Machu Picchu","Peru","An Inca site high in the Andes."),
("Ha Long Bay","Vietnam","Thousands of limestone islands rise from the bay."),
("Salar de Uyuni","Bolivia","An immense salt flat that can reflect the sky after rain."),
("Banff National Park","Canada","Glacial lakes and the Canadian Rockies."),
("Wadi Rum","Jordan","Sandstone mountains and vast desert landscapes."),
("Milford Sound","New Zealand","A fjord surrounded by steep mountains."),
("Plitvice Lakes National Park","Croatia","Terraced lakes connected by waterfalls."),
("Mount Fuji","Japan","A distinctive volcanic peak."),
("Ladakh","India","High-altitude desert landscapes and Himalayan valleys."),
("Hampi","India","Ruins of the historic Vijayanagara capital."),
("Munnar","India","Tea plantations across rolling hills."),
("Kaziranga National Park","India","Grasslands famous for one-horned rhinoceroses."),
("Dudhsagar Falls","India","A dramatic waterfall in the Western Ghats."),
("Valley of Flowers National Park","India","A Himalayan valley known for seasonal wildflowers."),
("Bryce Canyon National Park","USA","Tall rock spires called hoodoos."),
("Lake Bled","Slovenia","A lake with a small island and mountain views."),
("Pamukkale","Türkiye","White travertine terraces formed by mineral-rich water."),
("Iguazu Falls","Argentina and Brazil","A vast system of waterfalls on the Iguazu River."),
("Serengeti National Park","Tanzania","Grasslands known for large wildlife migrations."),
("Socotra","Yemen","Distinctive plants including dragon blood trees."),
("Lake Baikal","Russia","The world's deepest freshwater lake."),
("Petra","Jordan","Historic buildings carved into sandstone."),
("Angkor Wat","Cambodia","A monumental historic temple complex."),
("Great Ocean Road","Australia","Coastal scenery and limestone sea stacks."),
("Sossusvlei","Namibia","Towering dunes in the Namib Desert."),
("Lofoten","Norway","Jagged mountains above coastal villages."),
("Faroe Islands","North Atlantic","Green cliffs and dramatic ocean scenery."),
("Seychelles","Indian Ocean","Granite islands and tropical beaches."),
("Zhangjiajie National Forest Park","China","Tall sandstone pillars rise above forest."),
("Taj Mahal","India","A marble monument on the banks of the Yamuna.")]
report={}
text=(ROOT/"SKY-ss.html").read_text()
base=json.loads(re.search(r'<script[^>]+id="fallback"[^>]*>(.*?)</script>',text,re.S)[1])
n=(NOW.date()-dt.date(2026,1,1)).days
def rotate(a,count=7): return [a[(n+i)%len(a)] for i in range(min(count,len(a)))]
data=dict(base,date=NOW.date().isoformat(),generated_at=NOW.isoformat(timespec="seconds"),mode="editorial")
data["facts"]=[item(*r) for r in rotate(facts)]
data["stories"]=[item(*r) for r in rotate(stories)]
data["places"]=[item(t,t,c+" — "+b) for t,c,b in rotate(places)]
for k in ("quizzes","words","wellness"): data[k]=rotate(base[k],len(base[k]))
data["events"]=sorted([{"name":name,"date":dt.date(y,m,d).isoformat()} for y in (NOW.year,NOW.year+1) for name,m,d in (("New Year",1,1),("Republic Day",1,26),("Independence Day",8,15),("Gandhi Jayanti",10,2),("Christmas",12,25)) if dt.date(y,m,d)>=NOW.date()],key=lambda x:x["date"])
if "--offline" not in sys.argv:
    w=check("Open-Meteo weather",weather)
    if w: data["weather_checked_at"]=NOW.isoformat()
    check("MediaWiki article summary",lambda:summary("Octopus"))
    def image_check():
        probe=item("Octopus","Octopus","")
        assert photo(probe),"No suitable licensed image returned"
        return probe
    check("Wikimedia licensed image",image_check)
    events=check("Wikimedia historical feed",history)
    historical=historical_item(events)
    if historical: data["on_this_day"]=historical
    for k in ("facts","stories","places"):
        try: photo(data[k][0])
        except Exception as e: print("Image fallback",k,str(e)[:100])
    if historical or any("image" in data[k][0] for k in ("facts","stories","places")): data["mode"]="enriched"
data["api_checks"]=report
for k in ("facts","stories","places","quizzes","words","wellness"): assert data[k],k
for q in data["quizzes"]: assert len(q["options"])==4 and 0<=q["answer"]<4 and q["explanation"]
for k in ("facts","stories","places"): assert len({x["topic"] for x in data[k]})==len(data[k])
tmp=OUT.with_suffix(".tmp");tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n");tmp.replace(OUT)
print(json.dumps(report,indent=2)); print("Validated daily data:",data["date"],data["mode"])
if os.getenv("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
        f.write("## SKY live API checks\n\n"+ "\n".join("- "+k+": **"+v["status"]+"** — "+v["detail"] for k,v in report.items())+"\n")
