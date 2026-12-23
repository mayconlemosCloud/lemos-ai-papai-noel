const p=require("child_process").spawn("codex.exe",["app-server"],{windowsHide:true,stdio:["pipe","pipe","ignore"]})
require("readline").createInterface({input:p.stdout}).on("line",l=>{let j=JSON.parse(l);if(j.id===2){console.log(JSON.stringify(j.result?.rateLimits));p.kill()}})
for(let x of [{id:1,method:"initialize",params:{clientInfo:{name:"natal",version:"1"}}},{method:"initialized"},{id:2,method:"account/rateLimits/read",params:{}}])p.stdin.write(JSON.stringify(x)+"\n")
setTimeout(()=>p.kill(),8000).unref()

