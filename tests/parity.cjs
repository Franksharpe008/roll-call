// Use the shipped UI and CLI for every pair. Only synthetic data enters the browser.
const engine = require("playwright")[process.env.ENGINE || "chromium"];
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const path=require("node:path"),fs=require("node:fs"),os=require("node:os");
const {pathToFileURL}=require("node:url");
const root=fs.mkdtempSync(path.join(os.tmpdir(),"roll-call-"));
const ids=["007","café","東京","plan v2.pdf","nested/a.doc","=FORMULA","8","@team","A","a","__proto__","constructor"];
const fixed=[
 [ids,ids.slice().reverse()],
 [ids,ids.slice(1).concat(ids.at(-1))],
 [ids.concat("007"),ids],
 [ids,ids.concat("other","other")],
 [ids,["007","bad\tid"," 8"]],
 [ids,["a","A","8","東京","007"]],
 [ids,["007","cafe\u0301","café","8","a"]],
 [ids.slice(0,1),["7"]],
 [ids,ids.map(x=>x.toLowerCase())],
 [ids,["bad\u202dname","8"]],
 [ids,["trailing ","__proto__","constructor"]],
 [ids,["x".repeat(1025)]]
];
for(let i=0;i<12;i++){
 const base=Array.from({length:100+i},(_,j)=>"T-"+j),result=base.slice();
 result.splice(i*2,1);result.push(base[49+i],"X"+i);if(i%2===0)base.push(base[0]);
 fixed.push([base,result]);
}
function fingerprint(r){
 return {verdict:r.verdict,exit:r.exit_code,total:r.expected,actual:r.actual,matched:r.matched,counts:r.counts,
    issues:r.issues.map(i=>[i.kind,i.id,i.expected,i.actual]).sort(),remaining:r.remaining.map(i=>[i.id,i.reason,i.revision]).sort()};
}
(async()=>{
const browser=await engine.launch({executablePath:process.env.ENGINE==="firefox"?undefined:process.env.CHROME_BIN||undefined,headless:!process.env.HEADED});
try{
 const page=await browser.newPage();
 await page.goto(process.argv[2]||pathToFileURL(path.resolve("docs/index.html")).href);
 for(const [a,b] of fixed){
  const left=a.join("\n"),right=b.join("\n");
  const x=path.join(root,"a.txt"),y=path.join(root,"b.txt");
  fs.writeFileSync(x,left);fs.writeFileSync(y,right);
  const p=spawnSync(process.env.PYTHON||"python3",["skills/roll-call/scripts/roll_call.py","check",x,y,"--json"]);
  const python=JSON.parse(p.stdout.toString());
  assert.equal(p.status,python.exit_code);
  await page.fill("#expected textarea",left);await page.fill("#actual textarea",right);await page.click("#compare");
  const dl=page.waitForEvent('download',{timeout:4000});await page.click("#json");
  const js=JSON.parse(fs.readFileSync(await (await dl).path(),"utf8"));
  assert.deepEqual(fingerprint(js),fingerprint(python));
 }
 console.log(fixed.length,"paired batches matched across browser downloads and Python JSON");
}finally{await browser.close();fs.rmSync(root,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exitCode=1;});
