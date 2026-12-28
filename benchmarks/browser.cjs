// Time the real click handler on prepared lists. No server, disk, typing, paint or download time included.
const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const path=require("node:path");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||undefined});
 try{
  const page=await browser.newPage();
  await page.goto(pathToFileURL(path.resolve("docs/index.html")).href);
  for(const size of [50,10000,100000]){
   const times=await page.evaluate(n=>{
    const values=Array.from({length:n},(_,i)=>"CASE-"+String(i).padStart(8,"0"));
    document.querySelector("#expected textarea").value=values.join("\n");
    values[16]=values[31];
    document.querySelector("#actual textarea").value=values.join("\n");
    const times=[];
    for(let j=0;j<16;j++){
      const t=performance.now();
      document.querySelector("#compare").click();
      const elapsed=performance.now()-t;
      const result=document.querySelector("#rows").innerText;
      if(!result.includes("CASE-00000016")||!result.includes("CASE-00000031")||!result.includes("Duplicate")||!result.includes("Missing"))throw Error("Unexpected report");
      if(j!==0)times.push(+elapsed.toFixed(3));
    }
    return times;
   },size);
   const sorted=times.slice().sort((a,b)=>a-b);
   console.log(JSON.stringify({items:size,runs:times.length,median_ms:sorted[7],p95_ms:sorted[14],times_ms:times,browser:browser.version()}));
  }
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
