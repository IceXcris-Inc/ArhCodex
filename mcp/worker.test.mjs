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
const MODERN_VERSION="2026-07-28";
const EVIDENCE_BLOCKED=/(?:neaprob[ăa]?|neaprobata|nu a fost aprobat[ăa]?|nu este aprobat[ăa]?|f[ăa]r[aă] aprobare|pending|în așteptare|in asteptare|aprobare[^.]{0,40}în așteptare|retras|retragere|revoc[ăa]t[ăa]?|anulat[ăa]?|anulare|rescind|distribuirea[^.]{0,160}rămâne supus[ăa] revizuirii și aprobării|aprobare[^.]{0,120}încă necesar[ăa]|pending approval)/i;
const hasApprovedAssetEvidence=e=>{if(typeof e!=="string")return false;if(EVIDENCE_BLOCKED.test(e))return false;return /(?:distribuire|publicare)[\s\S]{0,160}aprobat[ăa] de proprietar/i.test(e);};
const modernMeta=(version=MODERN_VERSION)=>({"io.modelcontextprotocol/protocolVersion":version,"io.modelcontextprotocol/clientCapabilities":{},"io.modelcontextprotocol/clientInfo":{name:"ArhCodex test",version:"1.0.0"}});
const reqModern=(method,params={},headers={})=>{
 const meta=params._meta??modernMeta();
 const h={"Content-Type":"application/json","Accept":"application/json, text/event-stream","MCP-Protocol-Version":meta["io.modelcontextprotocol/protocolVersion"],"Mcp-Method":method};
 if(method==="tools/call")h["Mcp-Name"]=params.name;
 for(const [k,v] of Object.entries(headers)){if(v===null)delete h[k];else h[k]=v;}
 return worker.fetch(new Request("https://example.workers.dev/mcp",{method:"POST",headers:h,body:JSON.stringify({jsonrpc:"2.0",id:1,method,params:{...params,_meta:meta}})}));
};
const call=async(name,args)=>{const r=await (await req("tools/call",{name,arguments:args})).json();assert.ok(!r.error,JSON.stringify(r));assert.ok(!r.result.isError,r.result.content[0].text);return JSON.parse(r.result.content[0].text);};
const rejects=async(name,args)=>{const r=await (await req("tools/call",{name,arguments:args})).json();assert.ok(r.error||r.result.isError,JSON.stringify(r));};
test("modern server/discover advertises protocol versions and capabilities",async()=>{
 const r=await reqModern("server/discover");
 assert.equal(r.status,200);
 const x=(await r.json()).result;
 assert.equal(x.resultType,"complete");
 assert.deepEqual(x.supportedVersions,["2026-07-28","2025-11-25","2025-06-18","2025-03-26"]);
 assert.deepEqual(x.capabilities,{tools:{listChanged:false}});
 assert.equal(x._meta["io.modelcontextprotocol/serverInfo"].name,"arhcodex-mcp");
 assert.equal(x._meta["io.modelcontextprotocol/serverInfo"].version,"0.2.0");
 assert.equal(x.ttlMs,3600000);
 assert.equal(x.cacheScope,"public");
});
test("modern tools/list and tools/call include result metadata",async()=>{
 const list=await (await reqModern("tools/list")).json();
 assert.equal(list.result.resultType,"complete");
 assert.equal(list.result.tools.length,4);
 assert.equal(list.result.ttlMs,3600000);
 assert.equal(list.result.cacheScope,"public");
 assert.equal(list.result._meta["io.modelcontextprotocol/serverInfo"].name,"arhcodex-mcp");
 const call=await (await reqModern("tools/call",{name:"search_documents",arguments:{query:"NP 051 2012"}})).json();
 assert.equal(call.result.resultType,"complete");
 assert.equal(call.result._meta["io.modelcontextprotocol/serverInfo"].version,"0.2.0");
 assert.ok(call.result.content[0].text.includes("NP-051-2012"));
});
test("modern HTTP metadata headers are mandatory and match the request body",async()=>{
 const cases=[
  [await reqModern("tools/list",{},{"Mcp-Method":null}),-32020],
  [await reqModern("tools/list",{},{"Mcp-Method":"tools/call"}),-32020],
  [await reqModern("tools/call",{name:"search_documents",arguments:{}},{"Mcp-Name":null}),-32020],
  [await reqModern("tools/call",{name:"search_documents",arguments:{}},{"Mcp-Name":"read_document"}),-32020],
  [await reqModern("tools/list",{},{"MCP-Protocol-Version":"2025-11-25"}),-32020]
 ];
 for(const [response,code] of cases){assert.equal(response.status,400);assert.equal((await response.json()).error.code,code);}
 const extraName=await reqModern("tools/list",{},{ "Mcp-Name":"unused"});
 assert.equal(extraName.status,200);
 const encoded=await (await reqModern("tools/call",{name:"search_documents",arguments:{}},{"Mcp-Name":"=?base64?c2VhcmNoX2RvY3VtZW50cw==?="})).json();
 assert.ok(encoded.result.content[0].text.includes("catalog_sha256"));
});
test("modern requests reject unsupported versions and missing required metadata",async()=>{
 const meta=modernMeta("2027-01-01");
 const unsupported=await reqModern("server/discover",{_meta:meta});
 assert.equal(unsupported.status,400);
 const u=(await unsupported.json()).error;
 assert.equal(u.code,-32022);
 assert.deepEqual(u.data.supported,["2026-07-28","2025-11-25","2025-06-18","2025-03-26"]);
 const missing=modernMeta();delete missing["io.modelcontextprotocol/clientCapabilities"];
 const invalid=await reqModern("tools/list",{_meta:missing});
 assert.equal(invalid.status,400);
 assert.equal((await invalid.json()).error.code,-32602);
 const noAccept=await reqModern("tools/list",{},{"Accept":null});
 assert.equal(noAccept.status,406);assert.equal(noAccept.headers.get("Access-Control-Allow-Origin"),"*");
});
test("modern protocol does not accept initialize, ping or client notifications",async()=>{
 for(const method of ["initialize","ping"]){const r=await reqModern(method);assert.equal(r.status,404);assert.equal((await r.json()).error.code,-32601);}
 const meta=modernMeta();
 const r=await worker.fetch(new Request("https://example.workers.dev/mcp",{method:"POST",headers:{"Content-Type":"application/json","MCP-Protocol-Version":MODERN_VERSION,"Mcp-Method":"notifications/initialized"},body:JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized",params:{_meta:meta}})}));
 assert.equal(r.status,400);
});
test("legacy MCP protocol headers remain supported",async()=>{for(const version of ["2025-11-25","2025-06-18","2025-03-26"]){const r=await req("tools/list",{},{ "MCP-Protocol-Version":version});assert.equal(r.status,200,version);assert.equal((await r.json()).result.tools.length,4);}});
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
 const source=d.assets.slice(0,5);
 d.assets=[
  {...source[0],rights_evidence:"Publicare aprobată de proprietar la 26.12.2026."},
  {...source[1],rights_evidence:"Distribuirea pachetului exact rămâne supusă revizuirii și aprobării."},
  {...source[2],rights_evidence:undefined},
  {...source[3],rights_evidence:"Aprobare exactă de distribuire încă necesară. Distribuirea exactă aprobată de proprietar la 13.12.2026."},
  {...source[4],rights_evidence:"Distribuire neaprobată de proprietar."}
 ];
 alterCatalog=copy;
 try{
  const r=await call("get_figure",{id:d.id});
  assert.equal(r.total,1);
  assert.equal(r.figures[0].filename,source[0].path.split("/").pop());
  await rejects("get_figure",{id:d.id,filename:source[1].path.split("/").pop()});
  await rejects("get_figure",{id:d.id,filename:source[2].path.split("/").pop()});
  await rejects("get_figure",{id:d.id,filename:source[3].path.split("/").pop()});
  await rejects("get_figure",{id:d.id,filename:source[4].path.split("/").pop()});
 }finally{alterCatalog=null;}
});
test("only non-conflicting owner-approved figures are listed, paginated and linked exactly",async()=>{let n=0;for(const d of catalog.documents){const approved=(d.assets??[]).filter(a=>hasApprovedAssetEvidence(a.rights_evidence));const x=await call("get_figure",{id:d.id});n+=x.total;assert.equal(x.total,approved.length,d.id);if(x.figures.length){const a=x.figures[0];assert.ok(hasApprovedAssetEvidence(approved[0].rights_evidence));const r=await call("get_figure",{id:d.id,filename:a.filename});assert.deepEqual(r.figure,a);assert.equal(createHash("sha256").update(await readFile(new URL(a.url.slice(base.length),root))).digest("hex"),a.sha256);}}assert.equal(n,catalog.documents.reduce((n,d)=>n+(d.assets??[]).filter(a=>hasApprovedAssetEvidence(a.rights_evidence)).length,0));});
test("explicit negation, pending, withdrawal, revocation and cancellation fail closed",async()=>{
 const copy=structuredClone(catalog);
 const d=copy.documents.find(x=>x.id==="NP-051-2012");
 const base=d.assets[0];
 d.assets=[
  {...base,rights_evidence:"Distribuirea nu a fost aprobată de proprietar"},
  {...base,rights_evidence:"Publicarea nu este aprobată de proprietar"},
  {...base,rights_evidence:"Distribuire aprobată de proprietar, dar aprobarea a fost revocată"},
  {...base,rights_evidence:"proprietarul a retras aprobarea"},
  {...base,rights_evidence:"Distribuire aprobată de proprietar, pending approval"},
  {...base,rights_evidence:"Distribuire aprobată de proprietar, aprobare în așteptare"},
  {...base,rights_evidence:"Distribuire aprobată de proprietar, Fara aprobare"},
  {...base,rights_evidence:"Publicare neaprobata de proprietar"},
  {...base,rights_evidence:"Distribuirea nu a fost aprobată, dar aprobată de proprietar"},
 ];
 alterCatalog=copy;
 try{
  const r=await call("get_figure",{id:d.id});
  assert.equal(r.total,0);
  for(const a of d.assets)await rejects("get_figure",{id:d.id,filename:a.path.split("/").pop()});
 }finally{alterCatalog=null;}
});

test("real contradictory catalog record is hidden",async()=>{
 await rejects("get_figure",{id:"LEGE-107-1996",filename:"311793_A99822204.jpg"});
});
test("all four documents with pending figure distribution rights expose no links",async()=>{
 for(const id of ["NP-010-2022","NP-011-2022","NP-051-2012","NP-24-2022"]){
  const r=await call("get_figure",{id});
  assert.equal(r.total,0,id);
 }
});
test("status preserves edition and check date",async()=>{for(const d of catalog.documents){const r=await call("get_document_status",{id:d.id});assert.equal(r.document.legal_status,d.legal_status);assert.equal(r.document.legal_checked_at,d.legal_checked_at);}});
test("reject unknown ids, traversal, extra parameters, invalid numbers and arbitrary URL",async()=>{for(const a of [{id:"../private"},{id:"NP-999-9999"},{id:"NP-051-2012",url:"http://169.254.169.254"},{id:"NP-051-2012",max_chars:999999},{id:"NP-051-2012",offset:-1}])await rejects("read_document",a);await rejects("get_figure",{id:"NP-051-2012",filename:"../secret"});});
test("mismatch fails closed",async()=>{tamper=true;try{await rejects("read_document",{id:"NP-051-2012"});}finally{tamper=false;}});
test("unapproved and malformed entries are excluded",async()=>{const copy=structuredClone(catalog);copy.documents[0].redistribution="pending";copy.documents[1].path="../private.md";alterCatalog=copy;try{const r=await call("search_documents",{});assert.equal(r.total,catalog.documents.length-2);await rejects("read_document",{id:copy.documents[0].id});}finally{alterCatalog=null;}});
test("public MCP endpoint supports browser CORS preflight and cross-origin clients",async()=>{
 const origin="https://external-mcp-client.example";
 const preflight=await worker.fetch(new Request("https://example.workers.dev/mcp",{method:"OPTIONS",headers:{
  Origin:origin,
  "Access-Control-Request-Method":"POST",
  "Access-Control-Request-Headers":"content-type,mcp-protocol-version,mcp-method,mcp-name"
 }}));
 assert.equal(preflight.status,204);
 assert.equal(preflight.headers.get("Access-Control-Allow-Origin"),"*");
 assert.match(preflight.headers.get("Access-Control-Allow-Methods")??"",/POST/);
 for(const name of ["content-type","mcp-protocol-version","mcp-method","mcp-name"])assert.match((preflight.headers.get("Access-Control-Allow-Headers")??"").toLowerCase(),new RegExp(name));
 const response=await req("tools/list",{},{Origin:origin});
 assert.equal(response.status,200);
 assert.equal(response.headers.get("Access-Control-Allow-Origin"),"*");
 const opaque=await req("tools/list",{},{Origin:"null"});
 assert.equal(opaque.status,403);
 const insecure=await req("tools/list",{},{Origin:"http://evil.example"});
 assert.equal(insecure.status,403);
 const deniedHeader=await worker.fetch(new Request("https://example.workers.dev/mcp",{method:"OPTIONS",headers:{
  Origin:origin,
  "Access-Control-Request-Method":"POST",
  "Access-Control-Request-Headers":"authorization"
 }}));
 assert.equal(deniedHeader.status,403);
});
test("CORS accepts any canonical HTTPS origin plus HTTP loopback, without credentials",async()=>{
 for(const origin of ["https://mcp.client.example","https://icexcris-inc.github.io","https://example.workers.dev","http://localhost","http://127.0.0.1","http://[::1]"]){
  const r=await req("tools/list",{},{Origin:origin});
  assert.equal(r.status,200,origin);
  assert.equal(r.headers.get("Access-Control-Allow-Origin"),"*",origin);
  assert.equal(r.headers.get("access-control-allow-credentials"),null,origin);
  assert.ok((r.headers.get("access-control-allow-headers")?? "").toLowerCase().includes("mcp-name"),origin);
 }
});
test("CORS rejects opaque, non-HTTPS and malformed origins",async()=>{
 for(const origin of ["null","http://evil.example","http://localhost/","https://","htts://example.com","https://example.com/","https://example.com?x=1","HTTPS://EXAMPLE.COM","not-a-url"]){
  const r=await req("tools/list",{},{Origin:origin});
  assert.equal(r.status,403,origin);
 }
 const preflight=await worker.fetch(new Request("https://example.workers.dev/mcp",{method:"OPTIONS",headers:{Origin:"https://mcp.client.example","Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"content-type"}}));
 assert.equal(preflight.status,204);
 assert.equal(preflight.headers.get("Access-Control-Allow-Origin"),"*");
 assert.equal(preflight.headers.get("access-control-allow-credentials"),null);
});
test("origin, unsupported version, wrong methods, invalid requests",async()=>{const external=await req("tools/list",{},{"Origin":"https://evil.example"});assert.equal(external.status,200);assert.equal(external.headers.get("Access-Control-Allow-Origin"),"*");assert.equal((await req("tools/list",{},{"MCP-Protocol-Version":"2099-01-01"})).status,400);assert.equal((await worker.fetch(new Request("https://example.workers.dev/mcp"))).status,405);assert.equal((await worker.fetch(new Request("https://example.workers.dev/private"))).status,404);assert.equal((await req("tools/call",{name:"deploy",arguments:{}})).status,200);assert.equal((await worker.fetch(new Request("https://example.workers.dev/mcp",{method:"POST",headers:{"Content-Type":"application/json"},body:"x".repeat(17000)}))).status,400);});
test("notification accepted, ping supported",async()=>{const r=await worker.fetch(new Request("https://example.workers.dev/mcp",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized"})}));assert.equal(r.status,202);assert.equal(r.headers.get("Access-Control-Allow-Origin"),"*");assert.deepEqual((await (await req("ping")).json()).result,{});});
test("live public GitHub Pages catalog and all documents (opt-in)",{skip:process.env.LIVE!=="1"},async()=>{globalThis.fetch=originalFetch;try{const x=await call("search_documents",{});assert.equal(x.total,catalog.documents.length);for(const d of x.documents){const a=await call("read_document",{id:d.id,max_chars:500});assert.equal(a.text.length,500);}const approvedDoc=catalog.documents.find(d=>(d.assets??[]).some(a=>hasApprovedAssetEvidence(a.rights_evidence)));assert.ok(approvedDoc);const f=await call("get_figure",{id:approvedDoc.id,limit:1});assert.equal(f.total,approvedDoc.assets.filter(a=>hasApprovedAssetEvidence(a.rights_evidence)).length);const r=await originalFetch(f.figures[0].url);assert.equal(r.status,200);assert.equal(createHash("sha256").update(Buffer.from(await r.arrayBuffer())).digest("hex"),f.figures[0].sha256);}finally{globalThis.fetch=originalFetch;}});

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

test("Registry metadata is valid and publication is manual OIDC-only",async()=>{
 const server=JSON.parse(await readFile(new URL("../server.json",import.meta.url),"utf8"));
 assert.equal(server.name,"io.github.icexcris-inc/arhcodex-romania");
 assert.equal(server.version,"0.2.0");
 assert.equal(server.$schema,"https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json");
 assert.equal(server.websiteUrl,"https://icexcris-inc.github.io/ArhCodex/");
 assert.ok(server.description.length<=100);
 assert.equal(server.repository.source,"github");
 assert.equal(server.repository.url,"https://github.com/IceXcris-Inc/ArhCodex");
 assert.equal(server.remotes[0].type,"streamable-http");
 assert.equal(server.remotes[0].url,"https://arhcodex-mcp.xcris22.workers.dev/mcp");
 const workflow=await readFile(new URL("../.github/workflows/publish-mcp.yml",import.meta.url),"utf8");
 assert.match(workflow,/workflow_dispatch:/);
 assert.match(workflow,/confirm_publication/);
 assert.match(workflow,/github-oidc/);
 assert.match(workflow,/id-token:\s*write/);
 assert.match(workflow,/mcp-publisher publish/);
 assert.ok(workflow.includes(`      - name: Validate server.json
        run: ./mcp-publisher validate
`));
 assert.match(workflow,/MCP_PUBLISHER_VERSION:\s*v1\.8\.42/);
 assert.match(workflow,/cosign verify-blob/);
 assert.match(workflow,/release\.yml@refs\/tags\/\$\{MCP_PUBLISHER_VERSION\}/);
 assert.ok(workflow.includes("https://arhcodex-mcp.xcris22.workers.dev/health"));
 assert.match(workflow,/PUBLISH_VERSION/);
 assert.doesNotMatch(workflow,/(?:^|\n)\s*(?:push|pull_request):/);
 assert.doesNotMatch(workflow,/MCP_PUBLISHER_TOKEN|REGISTRY_TOKEN/);
});
