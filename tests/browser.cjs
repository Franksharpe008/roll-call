// Use a fresh browser context. Leave all test inputs in memory.
const engine = require("playwright")[process.env.ENGINE || "chromium"];
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const fs = require("node:fs");
const endpoint = process.argv[2] || pathToFileURL(path.resolve("docs/index.html")).href;
(async()=>{
 const browser=await engine.launch({executablePath:process.env.ENGINE==="firefox"?undefined:process.env.CHROME_BIN||undefined,headless:!process.env.HEADED});
 try{
  const page=await browser.newPage({acceptDownloads:true});
  const errors=[], network=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",r=>{if(!r.isNavigationRequest()&&!r.url().startsWith("data:"))network.push(r.url());});
  await page.goto(endpoint,{waitUntil:"load",timeout:30000});
  page.setDefaultTimeout(18000);
  assert.deepEqual(errors,[]);
  const pick=s=>page.locator(s), click=s=>pick(s).click();
  const text=s=>pick(s).textContent();
  const input=(p,v)=>pick("#"+p+" textarea").fill(v);
  async function submit(){await click("#compare");assert.equal(await text("#error"),"");assert(await pick("#report").isVisible());}
  async function output(s){
    const event=page.waitForEvent('download');
    await click(s);
    const file=await event;
    return fs.readFileSync(await file.path(),'utf-8');
  }
  async function checkFit(){assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));}
  async function load(p,name,content){
    await click("#"+p+" [data-mode=file]");
    await pick("#"+p+" input[type=file]").setInputFiles({name,mimeType:"text/plain",buffer:Buffer.from(content)});
    await pick("#"+p+" .filename").filter({hasText:name}).waitFor();
    assert.equal(await text("#"+p+" .filename"),name);
  }
  const ids=Array.from({length:50},(_,i)=>"CASE-"+String(i+1).padStart(3,"0")),bad=ids.slice();bad[16]=ids[31];
  for(const width of [1200,390,320]){
    await page.setViewportSize({width,height:900});
    await page.evaluate(()=>window.scrollTo(0,0));
    await checkFit();
    if(process.env.CAPTURE&&width===1200)await page.screenshot({path:process.env.CAPTURE+'/home.png',fullPage:true});
    await input("expected",ids.join("\n"));await input("actual",bad.join("\n"));
    await submit();await checkFit();
    assert.equal(await text("#headline"),"48 of 50 matched once");
    if(process.env.CAPTURE)await page.screenshot({path:process.env.CAPTURE+'/check-'+width+'.png',fullPage:true});
    const r=JSON.parse(await output("#json"));assert.deepEqual(r.counts,{missing:1,duplicate:1});
    assert.equal(r.remaining[0].id,"CASE-017");
    assert((await output("#csv")).includes("CASE-032"));
    await input("actual",ids.join("\n"));assert(await pick("#report").isHidden());await submit();
    assert.equal(await text("#verdict"),"COVERED");
    await click("#expected .clear");await click("#actual .clear");
    assert(await pick("#report").isHidden());
  }
  await click("#compare");assert((await text("#error")).length>0);
  await input("expected","<b>test</b>\n=calc\nX\nX");await input("actual","=calc\n=calc");
  await submit();assert.equal(await text("#verdict"),"NEEDS REVIEW");
  assert.equal(await pick("#rows b").count(),0);
  assert((await output("#csv")).includes("'=calc"));
  await input("expected","001\nA\nB");await input("actual","1\na\n B");await submit();
  assert.equal(JSON.parse(await output("#json")).counts.unverified_actual,1);
  await load("expected","research.csv",'\ufeffkey,rev,tag\r\n"a,1",2,"hello\nthere"\r\nb,1,c\r\nc,2,d');
  await load("actual","review.tsv","id\tversion\tstate\na,1\t1\tdone\nb\t1\twaiting\nc\t2\tdone");
  await pick("#expected .key").selectOption({label:"key"});
  for(const side of ["expected","actual"]){await click("#"+side+" summary");await pick("#"+side+" .rev").selectOption("1");}
  await pick("#actual .status").selectOption("2");await pick("#actual .done input").fill("done");
  await submit();await checkFit();
  const rr=JSON.parse(await output("#json"));
  assert.deepEqual(rr.counts,{changed:1,unfinished:1});assert.equal(rr.matched,1);
  assert((await text("#rows")).includes("waiting"));
  await pick("#actual .done input").fill("blocked");assert(await pick("#report").isHidden());
  await pick("#expected input[type=file]").setInputFiles({name:"bad.csv",mimeType:"text/csv",buffer:Buffer.from("id,id\na,b")});
  await pick("#expected .issue").filter({hasText:"distinct"}).waitFor();
  await click("#expected [data-mode=folder]");
  // Open the chooser through the same control as a visitor. Require both a
  // root file and a nested file with the same name to be listed distinctly.
  const folder=fs.mkdtempSync(path.join(require("node:os").tmpdir(),"rollcall-batch-"));
  try {
    fs.mkdirSync(path.join(folder,"north"));
    fs.writeFileSync(path.join(folder,"notes.txt"),"A");
    fs.writeFileSync(path.join(folder,"north","notes.txt"),"B");
    const [chooser]=await Promise.all([page.waitForEvent("filechooser"), click("#expected label.picker")]);
    assert(chooser.isMultiple());
    await chooser.setFiles(folder);
    await pick("#expected .count").filter({hasText:"2 items"}).waitFor();
    await load("actual","files.txt","north/notes.txt\nnotes.txt\n");
  } finally {fs.rmSync(folder,{recursive:true,force:true});}
  await submit();assert.equal(await text("#verdict"),"COVERED");
  await click("#expected [data-mode=paste]");await click("#actual [data-mode=paste]");
  await input("expected","new");await input("actual","stale");await submit();
  assert.equal((await text("#verdict")),"GAPS FOUND");
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  console.log("Browser OK. Three widths, equal counts, correction, invalidation, CSV, TSV, folder, TXT, status, revisions, duplicate headers, escaping, both exports. No secondary requests.");
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
