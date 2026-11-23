async function load(path){const response=await fetch(path,{cache:"no-store"});if(!response.ok)throw new Error("HTTP "+response.status);return response.json()}
function el(id){return document.getElementById(id)}
function safe(value){return String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function renderRows(target,items,empty,fn){target.innerHTML=items.length?items.map(fn).join(""):empty}
async function refresh(){
 try{
  const [health,agents,missions,events]=await Promise.all([load("/api/health"),load("/api/agents"),load("/api/missions"),load("/api/events")]);
  el("system-state").textContent=health.runtime==="not_started"?"Core ready · Runtime not started":"System state";
  el("system-sub").textContent=health.external_connectors==="disabled"?"Read-only · External connectors disabled":"Connector state unknown";
  el("event-count").textContent=health.event_count;el("agent-count").textContent=agents.length;el("mission-count").textContent=missions.filter(m=>!["COMPLETED","FAILED","CANCELLED"].includes(m.status)).length;
  el("integrity").textContent=health.history_chain_valid?"VALID":"CHECK";
  renderRows(el("mission-list"),missions,"No missions recorded yet.",m=>'<div class="row-item"><div><strong>'+safe(m.title)+'</strong><small>'+safe(m.department)+' · '+safe(m.id)+'</small></div><span class="status">'+safe(m.status)+'</span></div>');
  renderRows(el("agent-list"),agents,"No agent profiles registered yet.",a=>'<div class="row-item"><div><strong>'+safe(a.name)+'</strong><small>'+safe(a.department)+' · '+safe(a.role)+' · '+safe(a.runtime)+'</small></div><span class="status">v'+safe(a.profile_version)+'</span></div>');
  renderRows(el("event-list"),events,"No events recorded yet.",e=>'<div class="event"><time>'+safe(e.time)+'</time><span class="actor">'+safe(e.actor)+' · '+safe(e.domain)+'</span><code>'+safe(e.type)+' · '+safe(e.aggregate)+'</code></div>');
 }catch(error){el("system-state").textContent="Local API unavailable";el("system-sub").textContent=error.message}
}
refresh();setInterval(refresh,5000);
