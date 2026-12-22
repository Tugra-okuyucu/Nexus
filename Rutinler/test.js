const {validate,plan,run}=require("./routines.js");
const assert=require("node:assert/strict");
const fixture={version:1,enabled:false,id:"test",goal:"Örnek",action:"private_summary",recipient:"self",
  days:[1],time:"08:30",timezone:"Europe/Istanbul",sources:["calendar","mail"]};
const date=new Date("2026-01-05T05:30:00Z");
(async()=>{
 const seen=new Set(), sent=[];
 const host={authorize:()=>true, claim:k=>!seen.has(k)&&Boolean(seen.add(k)),
   read:{calendar:()=>[],mail:()=>{throw Error("test")}},
   summarize:({records})=>"Örnek takvim kaydı sayısı "+records.calendar.length,
   deliverToSelf:s=>{sent.push(s);return true}};
 assert.equal((await run(fixture,date)).state,"disabled");
 const r={...fixture,enabled:true};
 assert.throws(()=>validate({...r,action:"send_mail"}));
 assert.throws(()=>validate({...r,recipient:"other"}));
 assert.throws(()=>validate({...r,time:"24:01"}));
 assert.throws(()=>validate({...r,sources:["shell"]}));
 assert.throws(()=>validate({...r,days:[]}));
 assert.equal(plan(r,new Date("2026-01-05T05:31:00Z")).state,"waiting");
 assert.equal(plan(r,new Date("2026-01-06T05:30:00Z")).state,"waiting");
 assert.equal((await run(r,date,{})).state,"blocked");
 assert.equal((await run(r,date,{authorize:()=>true})).state,"unconfigured");
 assert.equal((await run(r,date,host)).state,"partial");
 assert.match(sent[0],/E-posta/);
 assert.equal((await run(r,date,host)).state,"duplicate");
 assert.equal((await run({...r,id:"no-data"},date,{...host,read:{}})).state,"unavailable");
 assert.equal((await run({...r,id:"unclear"},date,{...host,deliverToSelf:()=>null})).state,"unconfirmed");
 assert.equal((await run({...r,id:"ok",sources:["calendar"]},date,host)).state,"delivered");
 assert.equal(sent.length,2);
 console.log("17 kontrol geçti. Harici bağlantı ve gerçek gönderim yok.");
})().catch(e=>{console.error(e);process.exitCode=1});
