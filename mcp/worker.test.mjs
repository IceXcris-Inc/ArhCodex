import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import worker,{TOOLS} from "./worker.mjs";
const base="https://icexcris-inc.github.io/ArhCodex/library/";
const root=new URL("../library/",import.meta.url);
const originalFetch=globalThis.fetch;
const catalog=JSON.parse(await readFile(new URL("catalog.json",root),"utf8"));
let calls=[],tamper=false,alterCatalog=null;
globalThis.fetch=async (url,options)=>{
 calls.push(url);
 assert.equal(options.redirect,"error");
 assert.ok(url.startsWith(base));
 const path=url.slice(base.length);
 if(path==="catalog.json"&&alterCatalog)return Response.json(alterCatalog);
 if(tamper&&path.endsWith(".md"))return new Response("wrong bytes");
 try{return new Response(await readFile(new URL(path,root)));}catch{return new Response("not found",{status:404});}
};
const req=async(method,params={},headers={})=>worker.fetch(new Request("https://example.workers.dev/mcp",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json, text/event-stream",...headers},body:JSON.stringify({jsonrpc:"2.0",id:1,method,params})}));
const call=async(name,args)=>{const r=await (await req("tools/call",{name,arguments:args})).json();assert.ok(!r.error,JSON.stringify(r));assert.ok(!r.result.isError,r.result.content[0].text);return JSON.parse(r.result.content[0].text);};
const rejects=async(name,args)=>{const r=await (await req("tools/call",{name,arguments:args})).json();assert.ok(r.error||r.result.isError,JSON.stringify(r));};
test("MCP initialize negotiates version",async()=>{const r=await (await req("initialize",{protocolVersion:"2025-11-25"})).json();assert.equal(r.result.protocolVersion,"2025-11-25");assert.deepEqual(r.result.capabilities,{tools:{listChanged:false}});});
test("MCP lists only four read-only tools without origin fetch",async()=>{calls=[];const r=await (await req("tools/list")).json();assert.equal(r.result.tools.length,4);for(const t of r.result.tools){assert.equal(t.annotations.readOnlyHint,true);assert.equal(t.annotations.destructiveHint,false);assert.equal(t.inputSchema.additionalProperties,false);}assert.equal(calls.length,0);});
test("catalog contains every approved document, with pagination",async()=>{const r=await call("search_documents",{});assert.equal(r.total,catalog.documents.length);const p=await call("search_documents",{limit:2});assert.equal(p.next_offset,2);assert.equal(p.documents.length,2);assert.equal(r.catalog_sha256,createHash("sha256").update(await readFile(new URL("catalog.json",root))).digest("hex"));});
test("Romanian search and normalized indicative",async()=>{assert.equal((await call("search_documents",{query:"NP 051 2012"})).documents[0].id,"NP-051-2012");assert.ok((await call("search_documents",{query:"scoli"})).total>=1);});
test("search accepts the way people write acts",async()=>{for(const [query,id] of [["Legea 50/1991","LEGE-50-1991"],["Legea nr. 50/1991","LEGE-50-1991"],["Hotărârea Guvernului nr. 907/2016","HG-907-2016"],["P118/3-2015","P-118-3-2015"]]){const r=await call("search_documents",{query});assert.ok(r.documents.some(d=>d.id===id),query);}assert.equal((await call("search_documents",{query:"Legea 9999/1991"})).total,0);});
test("all approved texts returned exactly, with correct hashes",async()=>{for(const d of catalog.documents){const raw=await readFile(new URL(d.path,root));const x=await call("read_document",{id:d.id,max_chars:500});assert.equal(x.text,raw.toString("utf8").slice(0,500));assert.equal(x.document.sha256,createHash("sha256").update(raw).digest("hex"));assert.equal(x.next_offset,500);}});
test("literal search and continuation",async()=>{const id="NP-051-2012";const a=await call("read_document",{id,query:"normativ",max_chars:500});assert.ok(a.text.toLowerCase().includes("normativ"));const b=await call("read_document",{id,offset:a.next_offset,max_chars:500});assert.equal(a.end_offset,b.offset);assert.equal((await call("read_document",{id,query:"[NOT A REAL PATTERN***"})).found,false);});
test("figure links require explicit owner approval per asset",async()=>{
 const copy=structuredClone(catalog);
 const d=copy.documents.find(x=>x.id==="NP-051-2012");
 const source=d.assets.slice(0,3);
 d.assets=[
  {...source[0],rights_evidence:"Publicare aprobată de proprietar la 26.12.2026."},
  {...source[1],rights_evidence:"Distribuirea pachetului exact rămâne supusă revizuirii și aprobării."},
  {...source[2],rights_evidence:undefined}
 ];
 alterCatalog=copy;
 try{
  const r=await call("get_figure",{id:d.id});
  assert.equal(r.total,1);
  assert.equal(r.figures[0].filename,source[0].path.split("/").pop());
  const pending=await call("get_figure",{id:d.id,filename:source[1].path.split("/").pop()});
  assert.equal(pending.found,false);
  const missing=await call("get_figure",{id:d.id,filename:source[2].path.split("/").pop()});
  assert.equal(missing.found,false);
 }finally{alterCatalog=null;}
});
test("only owner-approved figures are listed, paginated and linked exactly",async()=>{let n=0;for(const d of catalog.documents){const approved=(d.assets??[]).filter(a=>typeof a.rights_evidence==="string"&&/aprobat[ăa] de proprietar/i.test(a.rights_evidence));const x=await call("get_figure",{id:d.id});n+=x.total;assert.equal(x.total,approved.length,d.id);if(x.figures.length){const a=x.figures[0];assert.ok(/aprobat[ăa] de proprietar/i.test(approved[0].rights_evidence));const r=await call("get_figure",{id:d.id,filename:a.filename});assert.deepEqual(r.figure,a);assert.equal(createHash("sha256").update(await readFile(new URL(a.url.slice(base.length),root))).digest("hex"),a.sha256);}}assert.equal(n,catalog.documents.reduce((n,d)=>n+(d.assets??[]).filter(a=>typeof a.rights_evidence==="string"&&/aprobat[ăa] de proprietar/i.test(a.rights_evidence)).length,0));});
test("status preserves edition and check date",async()=>{for(const d of catalog.documents){const r=await call("get_document_status",{id:d.id});assert.equal(r.document.legal_status,d.legal_status);assert.equal(r.document.legal_checked_at,d.legal_checked_at);}});
test("reject unknown ids, traversal, extra parameters, invalid numbers and arbitrary URL",async()=>{for(const a of [{id:"../private"},{id:"NP-999-9999"},{id:"NP-051-2012",url:"http://169.254.169.254"},{id:"NP-051-2012",max_chars:999999},{id:"NP-051-2012",offset:-1}])await rejects("read_document",a);await rejects("get_figure",{id:"NP-051-2012",filename:"../secret"});});
test("mismatch fails closed",async()=>{tamper=true;try{await rejects("read_document",{id:"NP-051-2012"});}finally{tamper=false;}});
test("unapproved and malformed entries are excluded",async()=>{const copy=structuredClone(catalog);copy.documents[0].redistribution="pending";copy.documents[1].path="../private.md";alterCatalog=copy;try{const r=await call("search_documents",{});assert.equal(r.total,catalog.documents.length-2);await rejects("read_document",{id:copy.documents[0].id});}finally{alterCatalog=null;}});
test("origin, unsupported version, wrong methods, invalid requests",async()=>{assert.equal((await req("tools/list",{},{"Origin":"https://evil.example"})).status,403);assert.equal((await req("tools/list",{},{"MCP-Protocol-Version":"2099-01-01"})).status,400);assert.equal((await worker.fetch(new Request("https://example.workers.dev/mcp"))).status,405);assert.equal((await worker.fetch(new Request("https://example.workers.dev/private"))).status,404);assert.equal((await req("tools/call",{name:"deploy",arguments:{}})).status,200);assert.equal((await worker.fetch(new Request("https://example.workers.dev/mcp",{method:"POST",headers:{"Content-Type":"application/json"},body:"x".repeat(17000)}))).status,400);});
test("notification accepted, ping supported",async()=>{const r=await worker.fetch(new Request("https://example.workers.dev/mcp",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized"})}));assert.equal(r.status,202);assert.deepEqual((await (await req("ping")).json()).result,{});});
test("live public GitHub Pages catalog and all documents (opt-in)",{skip:process.env.LIVE!=="1"},async()=>{globalThis.fetch=originalFetch;try{const x=await call("search_documents",{});assert.equal(x.total,catalog.documents.length);for(const d of x.documents){const a=await call("read_document",{id:d.id,max_chars:500});assert.equal(a.text.length,500);}const approvedDoc=catalog.documents.find(d=>(d.assets??[]).some(a=>typeof a.rights_evidence==="string"&&/aprobat[ăa] de proprietar/i.test(a.rights_evidence)));assert.ok(approvedDoc);const f=await call("get_figure",{id:approvedDoc.id,limit:1});assert.equal(f.total,approvedDoc.assets.filter(a=>/aprobat[ăa] de proprietar/i.test(a.rights_evidence??"")).length);const r=await originalFetch(f.figures[0].url);assert.equal(r.status,200);assert.equal(createHash("sha256").update(Buffer.from(await r.arrayBuffer())).digest("hex"),f.figures[0].sha256);}finally{globalThis.fetch=originalFetch;}});

test("domain challenge returns exact configured value only",async()=>{const r=new Request("https://example.workers.dev/.well-known/openai-apps-challenge");assert.equal((await worker.fetch(r)).status,404);const value="fixture-verification-only";const res=await worker.fetch(r,{OPENAI_DOMAIN_CHALLENGE:value});assert.equal(await res.text(),value);assert.equal((await worker.fetch(r,{OPENAI_DOMAIN_CHALLENGE:"a\nb"})).status,404);});

test("large synthetic document: exact hash and pagination beyond the former offset cap",async()=>{
 const id="TEST-LARGE-2026",path="documents/"+id+".md";
 // Synthetic data only. No private candidate is included in this repository.
 const text="x".repeat(2000100)+"ă😀"+"y".repeat(717000);
 const bytes=Buffer.from(text,"utf8");
 const d={...catalog.documents[0],id,path,sha256:createHash("sha256").update(bytes).digest("hex")};
 const saved=globalThis.fetch;
 globalThis.fetch=async (url,options)=>{
  if(url===base+"catalog.json")return Response.json({schema_version:1,documents:[d]});
  if(url===base+path)return new Response(bytes);
  throw Error("Unexpected fetch");
 };
 try{
  assert.ok(bytes.length>2000000 && bytes.length<4000000);
  const a=await call("read_document",{id,max_chars:500});
  assert.equal(a.text,text.slice(0,500));
  assert.equal(a.document.sha256,d.sha256);
  const b=await call("read_document",{id,offset:2000102,max_chars:500});
  assert.equal(b.offset,2000101);
  assert.equal(b.text,text.slice(2000101,2000601));
  const tail=await call("read_document",{id,offset:text.length-500,max_chars:500});
  assert.equal(tail.text,text.slice(-500));
  assert.equal(tail.next_offset,null);
  await rejects("read_document",{id,offset:4000001});
 }finally{globalThis.fetch=saved;}
});

test("large document byte ceiling is enforced for declared and streamed sizes",async()=>{
 const id="TEST-OVERSIZE-2026",path="documents/"+id+".md";
 const d={...catalog.documents[0],id,path};
 const saved=globalThis.fetch;
 const bytes=new Uint8Array(4000001);
 for(const declared of [true,false]){
  globalThis.fetch=async (url,options)=>{
   if(url===base+"catalog.json")return Response.json({schema_version:1,documents:[d]});
   if(url===base+path)return new Response(bytes,declared?{headers:{"content-length":String(bytes.length)}}:{});
   throw Error("Unexpected fetch");
  };
  try{
   const r=await (await req("tools/call",{name:"read_document",arguments:{id}})).json();
   assert.equal(r.result.isError,true);
   assert.match(r.result.content[0].text,/Dimensiune peste limita serviciului/);
  }finally{globalThis.fetch=saved;}
 }
});
