// Node.js backend-for-frontend. Explicit API allowlist and bounded proxy.
export const runtime="nodejs";
export const dynamic="force-dynamic";
const routes={
 GET:/^(health|benchmark(?:\/advanced)?|knowledge|samples\/(?:invoice|prescription)|dossiers(?:\/sample|\/[a-f0-9]{32})?)$/,
 POST:/^(demo|batch|pdf|ocr|rag|benchmark\/generation|dossiers\/analyze|dossiers\/[a-f0-9]{32}\/(?:confirm|review))$/
};
async function gateway(req,context){
 const {path}=await context.params;
 const key=path.join("/");
 if(!routes[req.method]?.test(key))return Response.json({detail:"Route métier inconnue"},{status:404});
 const base=(process.env.MEDIFLOW_API_URL||"http://127.0.0.1:8000").replace(/\/$/,"");
 const headers=new Headers();
 const ct=req.headers.get("content-type");if(ct)headers.set("content-type",ct);
 try{
   let body;
   if(req.method==="POST"){
     if(Number(req.headers.get("content-length")||0)>22_000_000)return Response.json({detail:"Dossier trop volumineux"},{status:413});
     body=await req.arrayBuffer();
     if(body.byteLength>22_000_000)return Response.json({detail:"Dossier trop volumineux"},{status:413});
   }
   const upstream=await fetch(base+"/"+key+new URL(req.url).search,{method:req.method,headers,body,cache:"no-store",signal:AbortSignal.timeout(240000)});
   const h=new Headers({"cache-control":"no-store","x-mediflow-gateway":"nodejs"});
   for(const name of ["content-type","content-disposition"]){const v=upstream.headers.get(name);if(v)h.set(name,v);}
   return new Response(upstream.body,{status:upstream.status,headers:h});
 }catch{return Response.json({detail:"Moteur IA local inaccessible ou délai dépassé. Vérifier le superviseur."},{status:503});}
}
export const GET=gateway;
export const POST=gateway;
