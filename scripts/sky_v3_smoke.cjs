const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({args:['--allow-file-access-from-files']});
 try{
 const page=await browser.newPage({viewport:{width:1920,height:1080}});
 const errors=[];
 page.on('pageerror',e=>{console.log(e);errors.push(e.message)});
 page.on('console',msg=>console.log(msg.text()));
 page.on('requestfailed',r=>console.log(r.url(),r.failure()));
 await page.route('http://localhost/**',r=>r.fulfill({path:path.resolve('_sky_site',path.basename(new URL(r.request().url()).pathname))}));
 await page.route('https://**',r=>r.abort());
 const url='http://localhost/SKY-ss-v3.html';
 await page.goto(url);
 await page.waitForTimeout(800);
 console.log(await page.evaluate(()=>[typeof window.Astronomy,document.body.innerText,typeof data,typeof signal]));
 await page.waitForFunction(()=>window.Astronomy&&data.at,null,{timeout:10000});
 const result=await page.evaluate(()=>{
  let t=Date.now(), checks=[];
  function ok(x,label){if(!x)throw Error(label);checks.push(label)}
  ok(sky(t,'Hyderabad').body,'Astronomy loaded');
  const actual=data, oldWx=wx;
  data={at:t,daily:{...actual.daily,date:day(t),history:{india:{title:'Sample',body:'Historic'}}},news:[{at:t,title:'Science',url:'https://science.nasa.gov/'}]};
  ok(card('news',t)&&!card('news',t+4*H),'News expires');
  ok(card('history',t)&&!card('history',t+D),'IST date rollover');
  let q=card('quiz',t);render(q,t);
  ok(card('quiz',t+29*D)?.title!==q.title&&card('quiz',t+30*D)?.title===q.title,'30-day suppression');
  const series=n=>Array(36).fill(n);
  wx={at:t,d:{time:series(0).map((_,i)=>Math.floor(t/H+i)*3600),temperature_2m:series(20),cloud_cover:series(5),precipitation_probability:series(1),relative_humidity_2m:series(40)}};
  ok(forecast(t)&&!forecast(t+3*H),'Weather expiry');
  const candidate=shoot(t);
  console.log(candidate);
  wx.d.cloud_cover=series(90);ok(!shoot(t),'Cloudy Seestar blocked');
  data={};wx=null;photos=[];active=null;
  for(let i=0;i<35;i++){
   advance(t+i*60000);
   if(!document.querySelector('h1').innerText.trim()||/awaiting|undefined|invalid date/i.test(document.body.innerText))throw Error('Offline fallback');
  }
  ok(true,'35 offline transitions');
  data=actual;wx=oldWx;last=t-3600000;active={title:'Expired'};tick();
  ok(active.title!=='Expired','Wake from sleep');
  return checks
 });
 console.log(result);
 await page.goto(url+'?health');
 await page.waitForSelector('#health:visible');
 assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)})
