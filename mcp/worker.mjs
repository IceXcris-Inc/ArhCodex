// ArhCodex public, read-only MCP. No credentials, writes, AI or arbitrary URLs.
const BASE = "https://icexcris-inc.github.io/ArhCodex/library/";
const MODERN_VERSION = "2026-07-28";
const LEGACY_VERSIONS = ["2025-11-25","2025-06-18","2025-03-26"];
const VERSIONS = [MODERN_VERSION,...LEGACY_VERSIONS];
const SERVER_INFO = {name:"arhcodex-mcp",version:"0.2.0"};
const PROTOCOL_META = "io.modelcontextprotocol/protocolVersion";
const CLIENT_CAPABILITIES_META = "io.modelcontextprotocol/clientCapabilities";
const SERVER_INFO_META = "io.modelcontextprotocol/serverInfo";
const ID = /^[A-Z][A-Z0-9-]{1,79}$/;
const SHA = /^[a-f0-9]{64}$/;
const DOCUMENT_MAX_BYTES = 4000000;
const DOCUMENT_MAX_OFFSET = DOCUMENT_MAX_BYTES;
const ANNOTATIONS = {readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:true};
const str = (maxLength,description)=>({type:"string",maxLength,description});
const int = (minimum,maximum,description)=>({type:"integer",minimum,maximum,description});
const tool = (name,title,description,properties,required)=>({name,title,description,inputSchema:{type:"object",properties,required,additionalProperties:false},annotations:{...ANNOTATIONS,title}});
export const TOOLS = [
 tool("search_documents","Caută în catalog","Caută după indicativ, titlu, domeniu și categorie în catalogul public ArhCodex. Nu caută în textul integral. Fără query, listează documentele.",{query:str(200,"Cuvinte sau indicativ; diacritice opționale"),limit:int(1,30,"Număr maxim de rezultate, implicit 20"),offset:int(0,10000,"Offset de paginare, implicit 0")},[]),
 tool("read_document","Consultă textul aprobat","Returnează un fragment exact din documentul public verificat SHA-256, cu sursa și ediția. Opțional caută o expresie exactă fără diferențe de majuscule, pornind de la offset. Offset este index UTF-16 (nu pagină). Continuă folosind next_offset. Nu certifică aplicabilitatea juridică.",{id:str(80,"Indicativul exact din catalog"),query:str(200,"Expresie de căutat, opțională"),offset:int(0,DOCUMENT_MAX_OFFSET,"Poziția de început, implicit 0"),max_chars:int(500,12000,"Dimensiune maximă fragment, implicit 8000")},["id"]),
 tool("get_figure","Consultă planșe","Listează planșele aprobate din catalog pentru un document sau returnează URL-ul public și hashul planșei alese. Nu interpretează cotele și nu livrează octeți de imagine.",{id:str(80,"Indicativul exact"),filename:str(160,"Numele exact al planșei, opțional"),offset:int(0,10000,"Offset de paginare"),limit:int(1,30,"Număr maxim de planșe, implicit 20")},["id"]),
 tool("get_document_status","Verifică ediția și statutul documentat","Returnează ediția, statutul documentat și data verificării din catalog. Nu verifică în timp real legislația și nu garantează aplicabilitatea.",{id:str(80,"Indicativul exact")},["id"])
];
const CORS_HEADERS = {
 "Access-Control-Allow-Origin":"*",
 "Access-Control-Allow-Methods":"POST, OPTIONS",
 "Access-Control-Allow-Headers":"Content-Type, Accept, MCP-Protocol-Version, Mcp-Method, Mcp-Name"
};
const ALLOWED_CORS_HEADERS = new Set(["accept","content-type","mcp-protocol-version","mcp-method","mcp-name"]);
const validOrigin = value => {
 try {
  const u=new URL(value);
  const loopback=u.protocol==="http:"&&u.hostname&&["localhost","127.0.0.1","[::1]"].includes(u.hostname);
  return u.hostname&&u.origin===value&&(u.protocol==="https:"||loopback);
 }catch{return false;}
};
const json=(obj,status=200)=>Response.json(obj,{status,headers:{...CORS_HEADERS,"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
const err=(id,code,message,status=200,data)=>json({jsonrpc:"2.0",id,error:{code,message,...(data===undefined?{}:{data})}},status);
const ok=(id,result)=>json({jsonrpc:"2.0",id,result});
const output=(value)=>({content:[{type:"text",text:JSON.stringify(value)}]});
const problem=(message)=>({content:[{type:"text",text:message}],isError:true});
const modernResult=result=>({...result,resultType:"complete",_meta:{[SERVER_INFO_META]:SERVER_INFO}});
const cacheableResult=result=>({...modernResult(result),ttlMs:3600000,cacheScope:"public"});
const decodeMcpName=value=>{
 if(typeof value!=="string")return null;
 if(!value.startsWith("=?base64?")||!value.endsWith("?="))return value;
 const encoded=value.slice(9,-2);
 if(!encoded||!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(encoded))return null;
 try{return new TextDecoder("utf-8",{fatal:true}).decode(Uint8Array.from(atob(encoded),c=>c.charCodeAt(0)));}catch{return null;}
};
const protocolMode=(request,m,id)=>{
 const header=request.headers.get("MCP-Protocol-Version");
 const body=m.params?._meta?.[PROTOCOL_META];
 if(header&&LEGACY_VERSIONS.includes(header)){
  if(body!==undefined&&body!==header)return {error:err(id,-32020,"Header mismatch: protocol version does not match request metadata",400)};
  return {modern:false};
 }
 if(!header&&!body)return {modern:false};
 if(!header||!body||header!==body)return {error:err(id,-32020,"Header mismatch: MCP-Protocol-Version does not match request metadata",400)};
 if(!VERSIONS.includes(header))return {error:err(id,-32022,"Unsupported protocol version",400,{supported:VERSIONS,requested:header})};
 return {modern:header===MODERN_VERSION};
};
const validateModernRequest=(request,m,id)=>{
 const meta=m.params?._meta;
 const caps=meta?.[CLIENT_CAPABILITIES_META];
 if(!meta||typeof meta!=="object"||Array.isArray(meta)||!caps||typeof caps!=="object"||Array.isArray(caps))return err(id,-32602,"Invalid request metadata: clientCapabilities must be an object",400);
 const accepted=(request.headers.get("Accept")??"").split(",").map(x=>x.split(";")[0].trim().toLowerCase());
 if(!accepted.includes("application/json")||!accepted.includes("text/event-stream"))return new Response("Not Acceptable",{status:406,headers:CORS_HEADERS});
 if(request.headers.get("Mcp-Method")!==m.method)return err(id,-32020,"Header mismatch: Mcp-Method does not match request method",400);
 let source;
 if(m.method==="tools/call"||m.method==="prompts/get")source=m.params?.name;
 else if(m.method==="resources/read")source=m.params?.uri;
 if(["tools/call","prompts/get","resources/read"].includes(m.method)){
  if(typeof source!=="string"||decodeMcpName(request.headers.get("Mcp-Name"))!==source)return err(id,-32020,"Header mismatch: Mcp-Name does not match request name",400);
 }
 if(m.method==="server/discover"&&Object.keys(m.params??{}).some(k=>k!=="_meta"))return err(id,-32602,"Invalid params for server/discover",400);
 return null;
};
const normalize=(s)=>s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/[-/]/g," ").replace(/\s+/g," ").trim();
// Same rules as actQuery in assets/site.js; this module is deployed alone.
const actQuery=(s)=>s.replace(/\blegea?(?: nr\.?)?(?= \d)/g,"lege").replace(/\bhotararea?(?: guvernului)?(?: nr\.?)?(?= \d)/g,"hg").replace(/\b([a-z]{1,3})(?=\d)/g,"$1 ");
function validArgs(schema,a) {
 if(!a || typeof a!=="object" || Array.isArray(a)) return false;
 if(schema.required.some(k=>!Object.hasOwn(a,k))) return false;
 return Object.entries(a).every(([k,v])=>{
  if(!Object.hasOwn(schema.properties,k))return false;
  const p=schema.properties[k];
  return p.type==="string"?typeof v==="string"&&v.length<=p.maxLength:
   Number.isInteger(v)&&v>=p.minimum&&v<=p.maximum;
 });
}
async function bounded(response,max){
 if(!response.body)throw Error("Răspuns fără conținut.");
 const size=Number(response.headers.get("content-length"));
 if(size>max)throw Error("Dimensiune peste limita serviciului.");
 const reader=response.body.getReader(), chunks=[];
 let n=0;
 try{
  while(true){const {done,value}=await reader.read();if(done)break;n+=value.byteLength;
   if(n>max)throw Error("Dimensiune peste limita serviciului.");chunks.push(value);}
 }catch(e){await reader.cancel();throw e;}
 const bytes=new Uint8Array(n);let p=0;for(const c of chunks){bytes.set(c,p);p+=c.length;}
 return bytes;
}
async function publicBytes(path,max){
 // Only internal callers supply paths, checked against catalog or exact catalog filename.
 const url=new URL(path,BASE);
 if(url.origin!==new URL(BASE).origin || !url.href.startsWith(BASE))throw Error("Sursă nepermisă.");
 const r=await fetch(url.href,{redirect:"error",headers:{Accept:"*/*"},signal:AbortSignal.timeout(10000)});
 if(!r.ok)throw Error("Biblioteca publică este indisponibilă.");
 return bounded(r,max);
}
const decode=(b)=>new TextDecoder("utf-8",{fatal:true}).decode(b);
async function digest(b){return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b)),x=>x.toString(16).padStart(2,"0")).join("");}
function accepted(d){
 return d&&typeof d.id==="string"&&ID.test(d.id)&&d.path==="documents/"+d.id+".md"&&SHA.test(d.sha256)&&d.integrity==="complet"&&d.redistribution==="approved"&&["title","domain","category","edition","legal_status","legal_checked_at","source_url"].every(k=>typeof d[k]==="string"&&d[k].length<=5000)&&d.source_url.startsWith("https://");
}
async function catalog(){
 const raw=await publicBytes("catalog.json",2000000);
 const c=JSON.parse(decode(raw));
 if(c.schema_version!==1||!Array.isArray(c.documents)||c.documents.length>10000)throw Error("Catalog incompatibil.");
 const docs=c.documents.filter(accepted);
 if(new Set(docs.map(x=>x.id)).size!==docs.length)throw Error("Catalog ambiguu.");
 return {docs,catalog_sha256:await digest(raw)};
}
const meta=d=>({id:d.id,title:d.title,category:d.category,domain:d.domain,edition:d.edition,legal_status:d.legal_status,legal_checked_at:d.legal_checked_at,source_url:d.source_url,url:BASE+d.path,sha256:d.sha256,integrity:d.integrity});
// Fail-closed rights evidence: explicit negation, pending, withdrawal,
// revocation or cancellation language invalidates the asset for good, even
// when the phrase "aprobată de proprietar" is also present. \b is ASCII-only
// in RegExp, so accented Romanian words are matched with explicit phrases
// instead of word boundaries.
const APPROVAL_OF_OWNER=/(?:distribuire|publicare)[\s\S]{0,160}aprobat[ăa] de proprietar/i;
const EVIDENCE_BLOCKED=/(?:neaprob[ăa]?|neaprobata|nu a fost aprobat[ăa]?|nu este aprobat[ăa]?|f[ăa]r[aă] aprobare|pending|în așteptare|in asteptare|aprobare[^.]{0,40}în așteptare|retras|retragere|revoc[ăa]t[ăa]?|anulat[ăa]?|anulare|rescind|distribuirea[^.]{0,160}rămâne supus[ăa] revizuirii și aprobării|aprobare[^.]{0,120}încă necesar[ăa]|pending approval)/i;
const approvedAssetEvidence=evidence=>{
 if(typeof evidence!=="string")return false;
 if(EVIDENCE_BLOCKED.test(evidence))return false;
 return APPROVAL_OF_OWNER.test(evidence);
};
const assets=d=>(Array.isArray(d.assets)?d.assets:[]).filter(a=>a&&approvedAssetEvidence(a.rights_evidence)&&typeof a.path==="string"&&a.path.startsWith("documents/"+d.id+"/")&&/^[A-Za-z0-9_.-]+\.(png|jpe?g)$/i.test(a.path.split("/").pop())&&a.path.split("/").length===3&&SHA.test(a.sha256)).map(a=>({filename:a.path.split("/").pop(),url:BASE+a.path,sha256:a.sha256}));
function startSafe(t,n){return n>0&&n<t.length&&/[\uDC00-\uDFFF]/.test(t[n])?n-1:n;}
function endSafe(t,n){return n>0&&n<t.length&&/[\uDC00-\uDFFF]/.test(t[n])?n-1:n;}
async function call(name,a){
 const {docs,catalog_sha256}=await catalog();
 if(name==="search_documents"){
  const terms=actQuery(normalize(a.query??"")).split(" ").filter(Boolean);
  const hits=docs.filter(d=>{const s=normalize([d.id,d.title,d.domain,d.category].join(" "));return terms.every(q=>s.includes(q));});
  const offset=a.offset??0,limit=a.limit??20;
  return {catalog_sha256,total:hits.length,next_offset:offset+limit<hits.length?offset+limit:null,documents:hits.slice(offset,offset+limit).map(meta)};
 }
 const d=docs.find(x=>x.id===a.id);
 if(!d)throw Error("Indicativ absent din catalogul public aprobat.");
 if(name==="get_document_status")return {catalog_sha256,document:meta(d),warning:"Statut documentat la data indicată, nu confirmare juridică în timp real."};
 if(name==="get_figure"){
  const all=assets(d),offset=a.offset??0,limit=a.limit??20;
  if(a.filename!==undefined){const f=all.find(x=>x.filename===a.filename);if(!f)throw Error("Planșă absentă din catalog.");return {catalog_sha256,document:meta(d),figure:f};}
  return {catalog_sha256,document:meta(d),total:all.length,next_offset:offset+limit<all.length?offset+limit:null,figures:all.slice(offset,offset+limit)};
 }
 const bytes=await publicBytes(d.path,DOCUMENT_MAX_BYTES);
 if(await digest(bytes)!==d.sha256)throw Error("Hash neconcordant. Reîncearcă după sincronizarea catalogului.");
 const t=decode(bytes);
 let offset=a.offset??0;
 if(offset>t.length)throw Error("Offset în afara documentului.");
 // A literal case-insensitive Unicode regexp preserves original match offsets.
 if(a.query?.length){
  const literal=a.query.replace(/[.*+?^\x24{}()|[\]\\]/g,"\\$&");
  const re=new RegExp(literal,"giu");re.lastIndex=offset;const match=re.exec(t);
  if(!match)return {catalog_sha256,document:meta(d),found:false,next_offset:null};
  offset=Math.max(offset,match.index-Math.min(400,(a.max_chars??8000)-match[0].length));
 }
 offset=startSafe(t,offset);
 const end=endSafe(t,Math.min(t.length,offset+(a.max_chars??8000)));
 return {catalog_sha256,document:meta(d),offset,end_offset:end,next_offset:end<t.length?end:null,text:t.slice(offset,end),warning:"Fragment exact; pentru context consultă continuarea și planșele originale."};
}
export default {async fetch(request,env={}){
 const u=new URL(request.url);
 // The domain verification token is intentionally public. No arbitrary env values are exposed.
 if(u.pathname==="/.well-known/openai-apps-challenge"&&request.method==="GET"){
  const token=env.OPENAI_DOMAIN_CHALLENGE;
  if(typeof token!=="string"||!token.length||token.length>2048||/[\r\n]/.test(token))return new Response("Not found",{status:404});
  return new Response(token,{headers:{"Content-Type":"text/plain; charset=utf-8","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
 }
 if(u.pathname==="/health"&&request.method==="GET")return json({service:"ArhCodex MCP",version:SERVER_INFO.version,mode:"read-only",protocols:VERSIONS});
 if(u.pathname!=="/mcp")return new Response("Not found",{status:404});
 const origin=request.headers.get("origin");
 if(origin&&!validOrigin(origin))return new Response("Forbidden origin",{status:403});
 if(request.method==="OPTIONS"){
  if(!origin||request.headers.get("access-control-request-method")?.toUpperCase()!=="POST")return new Response("Forbidden preflight",{status:403});
  const requested=(request.headers.get("access-control-request-headers")??"").split(",").map(x=>x.trim().toLowerCase()).filter(Boolean);
  if(requested.some(x=>!ALLOWED_CORS_HEADERS.has(x)))return new Response("Forbidden preflight headers",{status:403});
  return new Response(null,{status:204,headers:{...CORS_HEADERS,"Access-Control-Max-Age":"86400",Allow:"POST, OPTIONS"}});
 }
 if(request.method!=="POST")return new Response(null,{status:405,headers:{...CORS_HEADERS,Allow:"POST, OPTIONS"}});
 if(!request.headers.get("content-type")?.toLowerCase().startsWith("application/json"))return new Response("JSON required",{status:415,headers:CORS_HEADERS});
 let m;
 try{m=JSON.parse(decode(await bounded(request,16384)));}catch{return err(null,-32700,"Invalid or oversized JSON",400);}
 if(!m||typeof m!=="object"||Array.isArray(m)||m.jsonrpc!=="2.0"||typeof m.method!=="string")return err(null,-32600,"Invalid request",400);
 const hasId=Object.hasOwn(m,"id"),id=m.id??null;
 if(hasId&&typeof id!=="string"&&typeof id!=="number")return err(null,-32600,"Invalid request id",400);
 const mode=protocolMode(request,m,id);
 if(mode.error)return mode.error;
 const modern=mode.modern;
 if(!hasId){
  if(modern)return err(null,-32600,"Client notifications are not supported over Streamable HTTP",400);
  if(m.method.startsWith("notifications/"))return new Response(null,{status:202,headers:CORS_HEADERS});
  return err(null,-32600,"Request id required",400);
 }
 if(modern){
  const invalid=validateModernRequest(request,m,id);
  if(invalid)return invalid;
  if(m.method==="server/discover")return ok(id,cacheableResult({supportedVersions:VERSIONS,capabilities:{tools:{listChanged:false}},instructions:"Corpus public aprobat. Citează sursa, ediția și data verificării. Nu presupune statut juridic actual. Nu căuta în afara corpusului."}));
  if(m.method==="tools/list")return ok(id,cacheableResult({tools:TOOLS}));
  if(m.method==="tools/call"){
   const t=TOOLS.find(x=>x.name===m.params?.name),a=m.params?.arguments??{};
   if(!t)return err(id,-32602,"Unknown tool");
   if(!validArgs(t.inputSchema,a))return err(id,-32602,"Invalid arguments");
   try{return ok(id,modernResult(output(await call(t.name,a))));}
   catch(e){return ok(id,modernResult(problem(e instanceof Error&&/^(Indicativ|Planșă|Hash|Offset|Catalog|Biblioteca|Dimensiune|Sursă)/.test(e.message)?e.message:"Biblioteca publică este temporar indisponibilă.")));}
  }
  return err(id,-32601,"Method not found",404);
 }
 if(m.method==="initialize"){
  const proposed=m.params?.protocolVersion;
  return ok(id,{protocolVersion:LEGACY_VERSIONS.includes(proposed)?proposed:LEGACY_VERSIONS[0],capabilities:{tools:{listChanged:false}},serverInfo:SERVER_INFO,instructions:"Corpus public aprobat. Citează sursa, ediția și data verificării. Nu presupune statut juridic actual. Nu căuta în afara corpusului."});
 }
 if(m.method==="ping")return ok(id,{});
 if(m.method==="tools/list")return ok(id,{tools:TOOLS});
 if(m.method!=="tools/call")return err(id,-32601,"Method not found");
 const t=TOOLS.find(x=>x.name===m.params?.name),a=m.params?.arguments??{};
 if(!t)return err(id,-32602,"Unknown tool");
 if(!validArgs(t.inputSchema,a))return err(id,-32602,"Invalid arguments");
 try{return ok(id,output(await call(t.name,a)));}
 catch(e){return ok(id,problem(e instanceof Error&&/^(Indicativ|Planșă|Hash|Offset|Catalog|Biblioteca|Dimensiune|Sursă)/.test(e.message)?e.message:"Biblioteca publică este temporar indisponibilă."));}
}};