/* WI Headquarters UI.
 * This module is a projection of persisted WI records, never an agent runtime.
 * Keep rendering deterministic and escape all API-derived strings before HTML/SVG insertion.
 */
let ownerToken = "";
let ownerThreadId = "";
let jarvisMissionPlan = null;
const state={floor:"whetzy",agents:[],missions:[],tasks:[],events:[],health:null,knowledge:null,knowledgeSources:[],knowledgeDocuments:[],knowledgeClaims:[],whetzySummary:null,whetzyProposals:[],runtimeStatus:null,runtimeRuns:[],selected:null,zoom:1,perspective:false,viewMode:"3d",cameraYaw:0,lastSync:null,layout:null,presence:{},previousPresence:{},connectionStale:false};
let floors={
 whetzy:{title:"WHETZY HEADQUARTERS",subtitle:"PRODUCT · ENGINEERING · LEARNING · GROWTH",caption:"FLOOR 02 · WHETZY DIVISION",departments:["whetzy","product","engineering","learning-science","creative-media","growth","enterprise-operations","core"]},
 financial:{title:"FINANCIAL HEADQUARTERS",subtitle:"MARKET INTELLIGENCE · QUANT · STRATEGY · RISK",caption:"FLOOR 03 · FINANCIAL DIVISION",departments:["financial","market-intelligence","quant","risk","trading","portfolio"]},
 core:{title:"WI CORE · EXECUTIVE CAMPUS",subtitle:"GLOBAL DIRECTION · GOVERNANCE · MEMORY · OPERATIONS",caption:"FLOOR 01 · WI CORE",departments:["global","core","security","audit","research-ventures","enterprise-operations"]}
};
let roomDefs={
 whetzy:[
  {id:"executive",name:"Executive suite",sub:"STRATEGY & PRODUCT",x:34,y:36,w:286,h:146,dept:["whetzy","product"],kind:"executive"},
  {id:"engineering",name:"Engineering studio",sub:"SOFTWARE & SYSTEMS",x:342,y:36,w:300,h:146,dept:["engineering","core"],kind:"lab"},
  {id:"learning",name:"Learning science",sub:"CURRICULUM & ASSESSMENT",x:664,y:36,w:300,h:146,dept:["learning-science"],kind:"lab"},
  {id:"creative",name:"Creative studio",sub:"CONTENT & PRODUCTION",x:34,y:214,w:286,h:146,dept:["creative-media"],kind:"studio"},
  {id:"growth",name:"Growth & distribution",sub:"MARKETING & CHANNELS",x:342,y:214,w:300,h:146,dept:["growth"],kind:"studio"},
  {id:"quality",name:"Quality & security",sub:"QA · REVIEW · RELIABILITY",x:664,y:214,w:300,h:146,dept:["security","audit"],kind:"lab"},
  {id:"collaboration",name:"Collaboration lounge",sub:"MEETINGS & CROSS-FUNCTIONAL WORK",x:34,y:392,w:420,h:150,dept:["enterprise-operations"],kind:"meeting"},
  {id:"library",name:"Knowledge library",sub:"RESEARCH & DOCUMENTATION",x:476,y:392,w:488,h:150,dept:["research-ventures"],kind:"library"}
 ],
 financial:[
  {id:"markets",name:"Market intelligence",sub:"MACRO · CRYPTO · FX · EQUITIES",x:34,y:36,w:286,h:146,dept:["financial","market-intelligence"],kind:"executive"},
  {id:"quant",name:"Quant research lab",sub:"MODELS · DATA · BACKTESTING",x:342,y:36,w:300,h:146,dept:["quant"],kind:"lab"},
  {id:"strategy",name:"Strategy & portfolio",sub:"SCENARIOS · ALLOCATION",x:664,y:36,w:300,h:146,dept:["portfolio"],kind:"executive"},
  {id:"risk",name:"Independent risk office",sub:"LIMITS · CHALLENGE · AUDIT",x:34,y:214,w:286,h:146,dept:["risk","audit"],kind:"lab"},
  {id:"trading",name:"Trading operations",sub:"PAPER TRADING ONLY",x:342,y:214,w:300,h:146,dept:["trading"],kind:"operations"},
  {id:"warroom",name:"Research war room",sub:"REVIEWED EXPERIMENTS",x:664,y:214,w:300,h:146,dept:["financial","quant"],kind:"meeting"},
  {id:"library",name:"Financial archive",sub:"SOURCES · DATASETS · DECISIONS",x:34,y:392,w:420,h:150,dept:["financial"],kind:"library"},
  {id:"lounge",name:"Strategy lounge",sub:"SCENARIO CHALLENGES & LEARNING",x:476,y:392,w:488,h:150,dept:["financial"],kind:"meeting"}
 ],
 core:[
  {id:"owner",name:"Owner's executive office",sub:"OWNER AUTHORITY",x:34,y:36,w:286,h:146,dept:["global"],kind:"executive"},
  {id:"director",name:"WI Director suite",sub:"GLOBAL ORCHESTRATION",x:342,y:36,w:300,h:146,dept:["global","core"],kind:"executive"},
  {id:"council",name:"Global council chamber",sub:"STRATEGY & DECISIONS",x:664,y:36,w:300,h:146,dept:["global"],kind:"meeting"},
  {id:"audit",name:"Independent audit",sub:"EVIDENCE & ASSURANCE",x:34,y:214,w:286,h:146,dept:["audit","security"],kind:"lab"},
  {id:"security",name:"Security operations",sub:"POLICY · INCIDENT RESPONSE",x:342,y:214,w:300,h:146,dept:["security","core"],kind:"operations"},
  {id:"treasury",name:"Treasury & resources",sub:"READ-ONLY · ZERO-BUDGET",x:664,y:214,w:300,h:146,dept:["enterprise-operations"],kind:"executive"},
  {id:"library",name:"Institutional library",sub:"MEMORY · KNOWLEDGE GRAPH",x:34,y:392,w:420,h:150,dept:["core","research-ventures"],kind:"library"},
  {id:"opportunity",name:"Opportunity & venture lab",sub:"DISCOVERY · PROTOTYPES",x:476,y:392,w:488,h:150,dept:["research-ventures"],kind:"studio"}
 ]};
function $(id){return document.getElementById(id)}
function esc(value){return String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
async function get(path){const headers=ownerToken?{Authorization:"Bearer "+ownerToken}:{};const r=await fetch(path,{cache:"no-store",headers});if(!r.ok)throw new Error(path+" · HTTP "+r.status);return r.json()}
function shortId(s){return String(s||"").split(/[-_]/).filter(Boolean).slice(0,2).map(x=>x[0]).join("").toUpperCase().slice(0,2)||"WI"}
function agentRoom(agent,rooms){
 const presence=state.presence[agent.id];
 if(presence&&presence.floor_id===state.floor){const live=rooms.find(r=>r.id===presence.location_id);if(live)return live}
 const assigned=agent.metadata?.office_room||agent.office_room;
 if(assigned){const office=rooms.find(r=>r.id===assigned);if(office)return office}
 const dep=String(agent.department||"").toLowerCase();
 return rooms.find(r=>r.dept.includes(dep))||rooms[0]
}
function presenceFresh(presence){const stamp=Date.parse(presence?.time||"");const ttl=state.layout?.presence_stale_after_seconds||90;return !state.connectionStale&&Number.isFinite(stamp)&&(Date.now()-stamp)<=ttl*1000;}
function statusFor(agent){
 const presence=state.presence[agent.id];
 if(presence&&presenceFresh(presence))return {label:"LIVE PRESENCE · "+String(presence.status||"PRESENT").toUpperCase(),className:"status-assigned"};
 if(presence)return {label:"LAST CONFIRMED · STALE PRESENCE",className:"status-idle"};
 const runtime=String(agent.runtime||"").toLowerCase();
 if(runtime&&runtime!=="unassigned"&&runtime!=="none")return {label:"RUNTIME VERSION ASSIGNED · NO PRESENCE EVENT",className:"status-idle"};
 return {label:"PROFILE REGISTERED · NOT RUNNING",className:"status-idle"};
}
function roomSvg(room,agents){
 const compact=room.h<100;
 const columns=Math.max(1,Math.floor((room.w-(compact?24:32))/(compact?82:102)));
 const rows=compact?1:Math.max(1,Math.floor((room.h-62)/35));
 const cellW=(room.w-(compact?24:32))/columns;
 const capacity=columns*rows;
 const visible=agents.slice(0,capacity);
 const desks=visible.map((a,i)=>{
  const col=i%columns,row=Math.floor(i/columns);
  const x=room.x+(compact?12:16)+col*cellW;
  const y=room.y+(compact?57:58)+row*(compact?0:35);
  const prior=state.previousPresence[a.id],current=state.presence[a.id];
  const arrived=Boolean(prior&&current&&prior.event_id!==current.event_id&&
    (prior.floor_id!==current.floor_id||prior.location_id!==current.location_id));
  if(compact){
   const w=cellW-4;
   return '<g class="desk-object compact-desk" data-kind="desk" data-id="'+esc(a.id)+'" tabindex="0" role="button" aria-label="Inspect workstation for '+esc(a.name)+'"><rect x="'+x+'" y="'+y+'" width="'+w+'" height="13" rx="4" class="desk-surface"/><g class="agent-token" data-live="'+(presenceFresh(state.presence[a.id])?"true":"false")+'" data-arrival="'+(arrived?"true":"false")+'" data-kind="agent" data-id="'+esc(a.id)+'" tabindex="0" role="button" aria-label="Inspect agent '+esc(a.name)+'"><circle cx="'+(x+8)+'" cy="'+(y+6.5)+'" r="5.5" class="avatar-token"/><text x="'+(x+8)+'" y="'+(y+8.5)+'" text-anchor="middle" class="avatar-initials">'+esc(shortId(a.name))+'</text><circle cx="'+(x+13)+'" cy="'+(y+11)+'" r="2" class="avatar-state"/></g><text x="'+(x+19)+'" y="'+(y+9)+'" class="compact-agent-name">'+esc(a.name.slice(0,12))+'</text></g>';
  }
  const w=cellW-8;
  return '<g class="desk-object" data-kind="desk" data-id="'+esc(a.id)+'" tabindex="0" role="button" aria-label="Inspect workstation for '+esc(a.name)+'"><rect x="'+x+'" y="'+y+'" width="'+w+'" height="25" rx="5" class="desk-surface"/><rect x="'+(x+w/2-12)+'" y="'+(y+3)+'" width="24" height="12" rx="2" class="monitor"/><circle cx="'+(x+w/2)+'" cy="'+(y+9)+'" r="1.7" class="monitor-led"/><rect x="'+(x+w/2-7)+'" y="'+(y+25)+'" width="14" height="4" rx="2" class="chair"/><text x="'+(x+w/2)+'" y="'+(y+22)+'" text-anchor="middle" class="desk-label">'+esc(a.name.slice(0,13))+'</text><g class="agent-token" data-live="'+(presenceFresh(state.presence[a.id])?"true":"false")+'" data-arrival="'+(arrived?"true":"false")+'" data-kind="agent" data-id="'+esc(a.id)+'" tabindex="0" role="button" aria-label="Inspect agent '+esc(a.name)+'"><circle cx="'+(x+9)+'" cy="'+(y+12)+'" r="8" class="avatar-token"/><text x="'+(x+9)+'" y="'+(y+14.5)+'" text-anchor="middle" class="avatar-initials">'+esc(shortId(a.name))+'</text><circle cx="'+(x+15)+'" cy="'+(y+19)+'" r="2.5" class="avatar-state"/></g></g>';
 }).join("");
 const extra=agents.length>capacity?'<text x="'+(room.x+room.w-15)+'" y="'+(room.y+room.h-10)+'" text-anchor="end" class="room-more">+'+(agents.length-capacity)+' more profiles</text>':"";
 const windowStrip='<rect x="'+(room.x+room.w-54)+'" y="'+(room.y+9)+'" width="38" height="5" rx="2.5" class="room-window"/>';
 const furniture=room.kind==="meeting"
  ?'<rect x="'+(room.x+room.w-48)+'" y="'+(room.y+room.h-23)+'" width="30" height="9" rx="4" class="meeting-table"/>'
  :room.kind==="library"
  ?'<g class="library-shelves"><rect x="'+(room.x+room.w-37)+'" y="'+(room.y+room.h-28)+'" width="22" height="8" rx="2"/><path d="M '+(room.x+room.w-30)+' '+(room.y+room.h-28)+' v8 M '+(room.x+room.w-22)+' '+(room.y+room.h-28)+' v8"/></g>'
  :'<circle cx="'+(room.x+room.w-24)+'" cy="'+(room.y+room.h-20)+'" r="7" class="office-plant"/>';
 return '<g class="room-object" data-kind="room" data-id="'+esc(room.id)+'" tabindex="0" role="button" aria-label="Inspect '+esc(room.name)+'"><rect class="room-shell" x="'+room.x+'" y="'+room.y+'" width="'+room.w+'" height="'+room.h+'" rx="12"/><rect class="room-accent" x="'+room.x+'" y="'+room.y+'" width="4" height="'+room.h+'" rx="2"/>'+windowStrip+'<text x="'+(room.x+18)+'" y="'+(room.y+25)+'" class="room-title">'+esc(room.name)+'</text><text x="'+(room.x+18)+'" y="'+(room.y+42)+'" class="room-sub">'+esc(room.sub)+'</text><path d="M '+(room.x+16)+' '+(room.y+51)+' H '+(room.x+room.w-16)+'" class="room-divider"/>'+furniture+desks+extra+'</g>';
}
function applyMapTransform(){
 $("office-map").style.transform=state.viewMode==="3d"
  ?"scale("+state.zoom+")"
  :state.perspective?"perspective(1500px) rotateX(7deg) scale("+state.zoom+")":"scale("+state.zoom+")";
 $("office-canvas").dataset.view=state.viewMode;
 if($("view-mode-button"))$("view-mode-button").querySelector("span").textContent=state.viewMode==="3d"?"Isometric 3D":"2D floor plan";
 if($("perspective-button"))$("perspective-button").disabled=state.viewMode==="3d";
}
function renderMap(){
 const rooms=roomDefs[state.floor],agents=state.agents.filter(a=>{const p=state.presence[a.id];if(p)return p.floor_id===state.floor&&rooms.some(r=>r.id===p.location_id);return floors[state.floor].departments.includes(String(a.department||"").toLowerCase())});
 const grouped=new Map(rooms.map(r=>[r.id,[]]));
 agents.forEach(a=>{const r=agentRoom(a,rooms);grouped.get(r.id).push(a)});
 const roomMarkup=rooms.map(r=>roomSvg(r,grouped.get(r.id)||[])).join("");
 const travelMarkup=agents.map(a=>{
  const prior=state.previousPresence[a.id],current=state.presence[a.id];
  if(!prior||!current||prior.event_id===current.event_id||prior.floor_id!==state.floor||current.floor_id!==state.floor||prior.location_id===current.location_id)return "";
  const from=rooms.find(r=>r.id===prior.location_id),to=rooms.find(r=>r.id===current.location_id);
  if(!from||!to)return "";
  const x1=from.x+from.w/2,y1=from.y+from.h/2,x2=to.x+to.w/2,y2=to.y+to.h/2;
  return '<g class="travel-marker"><circle r="7" class="travel-avatar"><animateMotion dur=".85s" begin="0s" fill="freeze" path="M '+x1+' '+y1+' L '+x2+' '+y2+'"/></circle><circle r="2" class="travel-core"><animateMotion dur=".85s" begin="0s" fill="freeze" path="M '+x1+' '+y1+' L '+x2+' '+y2+'"/></circle></g>';
 }).join("");
 const svg=state.viewMode==="3d"&&window.WIOffice3D ? window.WIOffice3D.render({rooms,grouped,state,esc,shortId}) : '<defs><pattern id="floorDots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#30415b" opacity=".55"/></pattern><linearGradient id="floorGlow" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#142944"/><stop offset="1" stop-color="#0c1727"/></linearGradient></defs><rect x="0" y="0" width="1000" height="610" rx="16" fill="url(#floorGlow)"/><rect x="0" y="0" width="1000" height="610" rx="16" fill="url(#floorDots)"/><path d="M 18 190 H 982 M 18 374 H 982" stroke="#263b57" stroke-width="8" opacity=".45"/>'+roomMarkup+travelMarkup+'<g class="hallway-label"><text x="500" y="194" text-anchor="middle">CENTRAL CORRIDOR</text><text x="500" y="378" text-anchor="middle">CAMPUS WALKWAY</text></g>';
 $("office-map").innerHTML=svg;
 applyMapTransform();
 $("floor-title").textContent=floors[state.floor].title;$("floor-subtitle").textContent=floors[state.floor].subtitle;$("floor-caption").textContent=floors[state.floor].caption;
 $("breadcrumb-floor").textContent=state.floor==="whetzy"?"Whetzy Division":state.floor==="financial"?"Financial Division":"WI Core";
 document.querySelectorAll("[data-floor]").forEach(b=>{b.classList.toggle("active",b.dataset.floor===state.floor);b.classList.toggle("selected",b.classList.contains("division-link")&&b.dataset.floor===state.floor)});
 $("office-map").querySelectorAll("[data-kind]").forEach(node=>{
  const activate=()=>inspect(node.dataset.kind,node.dataset.id);
  node.addEventListener("click",e=>{if(node.dataset.kind!=="room")e.stopPropagation();activate()});
  node.addEventListener("keydown",e=>{if(node.dataset.kind!=="room")e.stopPropagation();if(e.key==="Enter"||e.key===" "){e.preventDefault();activate()}});
 });
}
function inspect(kind,id){
 state.selected={kind,id};
 const agent=state.agents.find(a=>a.id===id);
 if(kind==="desk"&&agent){renderAgentInspector(agent,true);return}
 if(kind==="agent"&&agent){renderAgentInspector(agent,false);return}
 const room=(roomDefs[state.floor]||[]).find(r=>r.id===id);
 if(room)renderRoomInspector(room);
}
function renderAgentInspector(a,isDesk){
 const related=state.events.filter(e=>e.actor===a.id||e.aggregate===a.id).slice(0,8);
 const assignedTasks=state.tasks.filter(t=>t.assigned_agent_id===a.id).slice(0,6);
 const status=statusFor(a);
 const presence=state.presence[a.id];
 const liveRoom=presence?(roomDefs[presence.floor_id]||[]).find(r=>r.id===presence.location_id):null;
 const meta=a.metadata||{},career=meta.career_seed||{},clearance=meta.clearance||{},mentor=meta.mentorship||{},interests=meta.interests||{},learning=meta.learning_plan||{},profile=meta.profile||{},avatar=meta.avatar||{};
 const metadataHtml='<div class="inspector-block"><small>INSTITUTIONAL MANDATE</small><p>'+esc(profile.mandate||a.role)+'</p></div><div class="inspector-block"><small>CAREER & EVIDENCE</small><strong>'+esc(career.state||"NOT SEEDED")+' · '+esc(career.proficiency||"UNASSESSED")+'</strong><p>'+esc(career.rank||"UNRANKED")+'</p></div><div class="inspector-block"><small>CLEARANCE LABEL · NOT A PERMISSION</small><strong>'+esc(clearance.level||"UNCLASSIFIED")+'</strong><p>'+esc((clearance.compartments||[]).join(" · "))+'</p></div><div class="inspector-block"><small>MENTORSHIP</small><strong>'+esc(mentor.role_mentor||"Not assigned")+'</strong><p>'+esc(mentor.status||"Not configured")+'</p></div><div class="inspector-block"><small>DECLARED INTERESTS</small><p>'+esc((interests.declared||[]).join(" · ")||"Not declared")+'</p></div><div class="inspector-block"><small>LEARNING PLAN</small><p>'+esc((learning.initial_goals||[]).join(" · ")||profile.specialties||"Not configured")+'</p></div><div class="inspector-block"><small>AVATAR ASSET</small><strong>'+esc(avatar.asset_id||"Not assigned")+'</strong><p>'+esc(avatar.asset_status||"Brief only · not rendered")+'</p></div>';
 $("inspector-kind").textContent=isDesk?"WORKSTATION":"AGENT PROFILE";
 $("inspector-title").textContent=isDesk?"Assigned workstation":a.name;
 $("inspector-content").innerHTML='<div class="agent-card"><div class="agent-avatar">'+esc(shortId(a.name))+'</div><div><h4>'+esc(a.name)+'</h4><p>'+esc(a.role)+' · '+esc(a.department)+'</p><span class="agent-status '+status.className+'">'+esc(status.label)+'</span></div></div><div class="inspector-block"><small>REGISTERED IDENTITY</small><strong>'+esc(a.id)+'</strong></div><div class="inspector-block"><small>RUNTIME VERSION</small><strong>'+esc(a.runtime||"Unassigned")+'</strong></div><div class="inspector-block"><small>PROFILE VERSION</small><strong>'+esc(a.profile_version??"—")+'</strong></div>'+metadataHtml+'<div class="inspector-block"><small>CURRENT LOCATION</small><strong>'+esc(presence?(liveRoom?liveRoom.name:presence.location_id):"Assigned department workstation")+'</strong></div>'+(presence?'<div class="inspector-block"><small>CURRENT MISSION</small><strong>'+esc(presence.mission_id||"Not attached")+'</strong></div><div class="inspector-block"><small>LAST PRESENCE EVENT</small><strong>'+esc(presence.time)+'</strong></div>':'')+'<div class="inspector-block"><small>ASSIGNED TASKS</small><strong>'+assignedTasks.length+' persisted tasks</strong></div>'+(assignedTasks.length?'<div class="mini-events">'+assignedTasks.map(t=>'<div><strong>'+esc(t.title)+'</strong><small>'+esc(t.status)+' · '+esc(t.id)+'</small></div>').join("")+'</div>':'')+'<div class="inspector-block"><small>RECORDED ACTIVITY</small><strong>'+related.length+' matching recent events</strong></div><div class="inspector-subhead">Recent evidence</div><div class="mini-events">'+(related.length?related.map(e=>'<div><time>'+esc(e.time)+'</time><strong>'+esc(e.type)+'</strong><small>'+esc(e.domain)+' · '+esc(e.aggregate)+'</small></div>').join(""):'<p class="muted-copy">No matching events in the recent event window. This is not evidence of activity outside the ledger.</p>')+'</div><div class="inspector-note"><span>i</span><p>Profile registration does not mean this agent is running. This development projection is not an authentication boundary. Production movement requires authenticated runtime identity and verified, fresh presence events.</p></div><button class="outline-action" id="open-agent-history">Open full agent history ↗</button>';
 $("open-agent-history")?.addEventListener("click",()=>openModal(a));
 const talkButton=document.createElement("button");talkButton.className="outline-action";talkButton.textContent="Open direct conversation ↗";talkButton.addEventListener("click",()=>{$("owner-agent-select").value=a.id;$("owner-thread-state").textContent="Selected "+a.name+" · ready for your message";$("owner-thread").textContent="Start a new conversation with "+a.name+".";document.getElementById("owner-agent-console").scrollIntoView({behavior:"smooth",block:"start"});});$("inspector-content").appendChild(talkButton);
}
function renderRoomInspector(room){
 const people=state.agents.filter(a=>{
  const assigned=a.metadata?.office_room||a.office_room;
  return assigned?assigned===room.id:room.dept.includes(String(a.department||"").toLowerCase());
 });
 const personIds=new Set(people.map(a=>a.id));
 const roomPresence=Object.values(state.presence).filter(p=>
  p.floor_id===state.floor&&p.location_id===room.id&&personIds.has(p.agent_id)
 );
 const livePresence=roomPresence.filter(p=>presenceFresh(p));
 const assignedTasks=state.tasks.filter(t=>
  personIds.has(t.assigned_agent_id)||room.dept.includes(String(t.department||"").toLowerCase())
 );
 const taskMissionIds=new Set(assignedTasks.map(t=>t.mission_id).filter(Boolean));
 const missions=state.missions.filter(m=>
  taskMissionIds.has(m.id)||room.dept.includes(String(m.department||"").toLowerCase())
 );
 const relatedEvents=state.events.filter(e=>personIds.has(e.actor)||personIds.has(e.aggregate)).slice(0,8);
 const taskRows=assignedTasks.slice(0,8).map(t=>
  '<div class="knowledge-row"><strong>'+esc(t.title)+'</strong><span>'+esc(t.assigned_agent_id||"Unassigned")+' · '+esc(t.required_skill||"No skill label")+'</span><em>'+esc(t.status)+'</em><small>'+esc(t.id)+' · '+esc(t.attempt_count)+'/'+esc(t.max_attempts)+' attempts</small></div>'
 ).join("");
 const missionRows=missions.slice(0,6).map(m=>
  '<div class="knowledge-row"><strong>'+esc(m.title)+'</strong><span>'+esc(m.department)+' · '+esc(m.id)+'</span><em>'+esc(m.status)+'</em></div>'
 ).join("");
 const peopleRows=people.map(a=>{
  const p=state.presence[a.id],fresh=p&&presenceFresh(p);
  return '<button class="person-row" data-person="'+esc(a.id)+'"><span class="mini-avatar">'+esc(shortId(a.name))+'</span><span><strong>'+esc(a.name)+'</strong><small>'+esc(a.role)+'</small></span><span>'+esc(fresh?"LIVE":p?"STALE":"OFFLINE")+' ›</span></button>';
 }).join("");
 $("inspector-kind").textContent="OFFICE / ROOM";$("inspector-title").textContent=room.name;
 $("inspector-content").innerHTML=
  '<div class="room-preview"><span class="room-symbol">'+(room.kind==="meeting"?"▦":room.kind==="executive"?"◇":room.kind==="lab"?"⌘":"▤")+'</span><h4>'+esc(room.name)+'</h4><p>'+esc(room.sub)+'</p></div>'+
  '<div class="inspector-block"><small>REGISTERED PROFILES · NOT OCCUPANCY</small><strong>'+people.length+'</strong></div>'+
  '<div class="inspector-block"><small>EXPLICIT ROOM PRESENCE</small><strong>'+livePresence.length+' live · '+(roomPresence.length-livePresence.length)+' stale</strong><p>Only authenticated, fresh ledger presence events count as live.</p></div>'+
  '<div class="inspector-block"><small>LINKED DURABLE WORK</small><strong>'+assignedTasks.length+' tasks · '+missions.length+' missions</strong></div>'+
  '<div class="inspector-subhead">Assigned profiles</div>'+(peopleRows||'<p class="muted-copy">No registered profiles are assigned to this department area.</p>')+
  '<div class="inspector-subhead">Mission records</div>'+(missionRows||'<p class="muted-copy">No matching persisted missions.</p>')+
  '<div class="inspector-subhead">Task queue</div>'+(taskRows||'<p class="muted-copy">No matching durable tasks.</p>')+
  '<div class="inspector-subhead">Recent agent evidence</div>'+
  (relatedEvents.length?'<div class="mini-events">'+relatedEvents.map(e=>'<div><time>'+esc(e.time)+'</time><strong>'+esc(e.type)+'</strong><small>'+esc(e.actor)+' · '+esc(e.aggregate)+'</small></div>').join("")+'</div>':'<p class="muted-copy">No matching agent events in the current ledger window.</p>')+
  '<div class="inspector-note"><span>i</span><p>Room assignments organize records; they do not prove physical occupancy, active execution or a meeting. Tasks, missions and evidence are read from persisted Mission Control projections. No room action starts work.</p></div>';
 $("inspector-content").querySelectorAll("[data-person]").forEach(b=>b.addEventListener("click",()=>inspect("agent",b.dataset.person)));
}
async function openModal(a){
 const related=state.events.filter(e=>e.actor===a.id||e.aggregate===a.id);
 $("modal-body").innerHTML='<div class="eyebrow">INSTITUTIONAL AGENT RECORD</div><h2 id="modal-title">'+esc(a.name)+'</h2><p class="modal-lead">'+esc(a.role)+' · '+esc(a.department)+'</p><div class="modal-section"><h3>Identity & runtime</h3><p><b>Agent ID:</b> '+esc(a.id)+'</p><p><b>Runtime:</b> '+esc(a.runtime||"Unassigned")+'</p><p><b>Profile version:</b> '+esc(a.profile_version??"—")+'</p></div><div class="modal-section"><h3>Matching events in current ledger window</h3>'+(related.length?related.map(e=>'<p><time>'+esc(e.time)+'</time> · <b>'+esc(e.type)+'</b> · '+esc(e.domain)+' · '+esc(e.aggregate)+'</p>').join(""):'<p>No matching records in the returned event window.</p>')+'</div><div class="modal-section"><h3>Evidence boundary</h3><p>This view shows the records returned by WI Mission Control. It does not expose private model reasoning or imply unrecorded actions.</p></div>';
 $("detail-backdrop").hidden=false;
 try{const history=await get("/api/agents/"+encodeURIComponent(a.id)+"/events");if(!$("detail-backdrop").hidden){const sections=$("modal-body").querySelectorAll(".modal-section");if(sections[1])sections[1].innerHTML="<h3>Full recorded history (up to 100 events)</h3>"+(history.length?history.map(e=>"<p><time>"+esc(e.time)+"</time> · <b>"+esc(e.type)+"</b> · "+esc(e.domain)+" · "+esc(e.aggregate)+"</p>").join(""):"<p>No matching events in the ledger.</p>")}}catch(error){const sections=$("modal-body").querySelectorAll(".modal-section");if(sections[1])sections[1].innerHTML="<h3>Recorded history</h3><p>Could not load history: "+esc(error.message)+"</p>"}
}
function renderLists(){
 const missions=state.missions;
 $("mission-list").className=missions.length?"data-list":"empty-state";
 $("mission-list").innerHTML=missions.length?missions.slice(0,8).map(m=>'<div class="list-row"><div><strong>'+esc(m.title)+'</strong><small>'+esc(m.department)+' · '+esc(m.id)+'</small></div><span class="mission-status">'+esc(m.status)+'</span></div>').join(""):'No mission records are available.';
 $("agent-list").className=state.agents.length?"data-list":"empty-state";
 $("agent-list").innerHTML=state.agents.map(a=>'<button class="list-row clickable-row" data-agent="'+esc(a.id)+'"><div><strong>'+esc(a.name)+'</strong><small>'+esc(a.department)+' · '+esc(a.role)+'</small></div><span class="row-arrow">›</span></button>').join("")||"No agent profiles are available.";
 $("agent-list").querySelectorAll("[data-agent]").forEach(b=>b.addEventListener("click",()=>{const a=state.agents.find(x=>x.id===b.dataset.agent);if(a){state.floor=floors.whetzy.departments.includes(String(a.department).toLowerCase())?"whetzy":floors.financial.departments.includes(String(a.department).toLowerCase())?"financial":"core";renderMap();inspect("agent",a.id)}}));
 $("task-list").className=state.tasks.length?"data-list":"empty-state";
 $("task-list").innerHTML=state.tasks.slice(0,8).map(t=>'<div class="list-row"><div><strong>'+esc(t.title)+'</strong><small>'+esc(t.assigned_agent_id)+' · '+esc(t.required_skill)+' · '+esc(t.attempt_count)+'/'+esc(t.max_attempts)+' attempts</small></div><span class="mission-status">'+esc(t.status)+'</span></div>').join("")||"No durable tasks are queued or running.";
 $("event-list").className=state.events.length?"timeline-list":"timeline-list empty-state";
 $("event-list").innerHTML=state.events.slice(0,12).map(e=>'<div class="timeline-entry"><time>'+esc(e.time)+'</time><span class="timeline-actor">'+esc(e.actor)+' · '+esc(e.domain)+'</span><strong>'+esc(e.type)+'</strong><small>'+esc(e.aggregate)+'</small></div>').join("")||"No events have been recorded yet.";
}
function updateHealth(){
 const h=state.health;if(!h)return;
 $("connection-dot").classList.toggle("offline",false);$("connection-label").textContent="LOCAL CORE CONNECTED";
 $("health-title").textContent=h.runtime==="not_started"?"Core available · Runtime not started":"Local core responding";
 $("health-subtitle").textContent=h.external_connectors==="disabled"?"Read-only · External connectors disabled":"Connector state not verified";
 $("runtime-chip").textContent="RUNTIME NOT STARTED";
 $("agent-total").textContent=state.agents.length;$("mission-total").textContent=state.tasks.filter(t=>["QUEUED","RUNNING"].includes(t.status)).length;
 $("event-total").textContent=h.event_count??state.events.length;$("integrity-total").textContent=h.history_chain_valid?"VALID":"CHECK";
}
function renderWhetzyStewardship(){
 const k=state.whetzySummary||{};
 $("whetzy-proposal-total").textContent=k.total??"—";
 $("whetzy-proposal-proposed").textContent=k.proposed??"—";
 $("whetzy-proposal-review").textContent=k.awaiting_independent_review??"—";
 $("whetzy-proposal-owner").textContent=k.awaiting_owner_decision??"—";
 $("whetzy-proposal-approved").textContent=k.approved_for_isolated_implementation??"—";
 const rows=state.whetzyProposals.map(p=>'<div class="knowledge-row"><strong>'+esc(p.title)+'</strong><span>'+esc(p.proposal_type)+' · '+esc(p.product_area)+' · '+esc(p.risk_level)+'</span><em>'+esc(p.stage)+'</em><span>'+esc(p.hypothesis)+'</span></div>').join("");
 $("whetzy-proposal-list").innerHTML=rows||'<div class="knowledge-empty">No proposals recorded. The pipeline is ready for evidence-backed improvement proposals.</div>';
}

function renderRuntime(){
 const s=state.runtimeStatus||{};
 $("runtime-kernel-state").textContent=s.kernel||"UNKNOWN";
 $("runtime-models").textContent=s.provider_candidates_enabled??"—";
 $("runtime-adapters").textContent=s.live_model_adapters??"—";
 $("runtime-sessions").textContent=s.active_agent_sessions??"—";
 $("runtime-runs").textContent=s.recorded_runs??"—";
 $("runtime-reviews").textContent=s.awaiting_review??"—";
 $("runtime-execution-state").textContent=s.supervisor_available?"Owner-invoked bounded supervisor prepared":s.execution_enabled===false?"Execution inactive":"Runtime status";
 $("runtime-execution-note").textContent=s.supervisor_mode==="OWNER_INVOKED_BOUNDED_TICK"?"Manual batches only · max 8 agents · no background loop":s.note||"No runtime telemetry available.";
 const resources=state.runtimeResources||{};
 const gb=value=>value==null?"unavailable":(value/1073741824).toFixed(1)+" GB";
 $("runtime-resource-line").textContent="CPU cores: "+(resources.cpu?.logical_cores??"unavailable")+" (utilization not sampled) · RAM available: "+gb(resources.memory?.available_bytes)+" / "+gb(resources.memory?.total_bytes)+" · WI data disk free: "+gb(resources.disk?.free_bytes);
 $("owner-supervisor-tick").disabled=!ownerToken||!s.supervisor_available||s.lifecycle?.state!=="READY";
 const lifecycleState=s.lifecycle?.state||"NOT_ATTACHED";
 const workerState=s.worker_pool?.supervisor||"NOT_CONFIGURED";
 const operationsState=s.operations?.state||"NOT_CONFIGURED";
 const mailboxState=s.mailbox_processing?.state||"NOT_CONFIGURED";
 $("owner-runtime-start").disabled=!ownerToken||lifecycleState!=="PREPARED_NOT_STARTED";
 $("owner-runtime-stop").disabled=!ownerToken||lifecycleState!=="READY";
 $("owner-workers-start").disabled=!ownerToken||lifecycleState!=="READY"||workerState!=="READY_NOT_STARTED";
 $("owner-workers-stop").disabled=!ownerToken||!["RUNNING","STOPPING"].includes(workerState);
 $("owner-operations-start").disabled=!ownerToken||lifecycleState!=="READY"||operationsState!=="PREPARED_NOT_STARTED";
 $("owner-operations-stop").disabled=!ownerToken||!["RUNNING","STOPPING","DEGRADED"].includes(operationsState);
 $("owner-mailbox-start").disabled=!ownerToken||lifecycleState!=="READY"||mailboxState!=="PREPARED_NOT_STARTED";
 $("owner-mailbox-stop").disabled=!ownerToken||!["RUNNING","STOPPING","DEGRADED"].includes(mailboxState);
 $("runtime-control-state").textContent="Host: "+lifecycleState+" · Workers: "+workerState+" · Operations: "+operationsState+" · Agent messaging: "+mailboxState;
 const rows=state.runtimeRuns.map(r=>'<div class="knowledge-row"><strong>'+esc(r.task_id)+'</strong><span>'+esc(r.agent_id)+' · '+esc(r.provider)+' / '+esc(r.model_id)+'</span><em>'+esc(r.status)+'</em><span>SHA-256 · '+esc(r.artifact_hash.slice(0,16))+'…</span></div>').join("");
 $("runtime-run-list").innerHTML=rows||'<div class="knowledge-empty">No execution records yet. No workers are active.</div>';
}



async function ownerRequest(path,options={}){
 if(!ownerToken)throw new Error("Connect the Owner session first");
 const response=await fetch(path,{...options,headers:{...(options.headers||{}),Authorization:"Bearer "+ownerToken}});
 if(!response.ok)throw new Error((await response.text())||("HTTP "+response.status));
 return response.json();
}
async function refreshJarvisSavedPlans(){
 if(!ownerToken)throw new Error("Connect the FGT Owner session first");
 const plans=await ownerRequest("/api/owner/missions/plans");
 const select=$("jarvis-saved-plans-select");
 select.innerHTML=plans.length
  ?'<option value="">Choose a saved plan…</option>'+plans.map(p=>'<option value="'+esc(p.mission_id)+'">'+esc(p.mission_id)+' · '+esc(p.status)+' · '+esc((p.plan_digest||"").slice(0,12))+'</option>').join("")
  :'<option value="">No pending or dispatched plans</option>';
 select.disabled=!plans.length;
 $("jarvis-saved-plan-load").disabled=!plans.length;
 return plans;
}
function renderOwnerAgents(){
 const select=$("owner-agent-select");
 const current=select.value;
 select.innerHTML='<option value="">Choose an agent…</option><option value="JARVIS">JARVIS · Founder Direct Line</option>'+state.agents.map(a=>'<option value="'+esc(a.id)+'">'+esc(a.name)+' · '+esc(a.department)+'</option>').join("");
 if(current==="JARVIS"||state.agents.some(a=>a.id===current))select.value=current;
}
function renderOwnerThread(messages){
 const root=$("owner-thread");
 root.innerHTML=messages.length?messages.map(m=>'<article class="owner-message"><div><strong>'+esc(m.sender_id)+'</strong><span>'+esc(m.priority)+' · '+esc(m.created_at)+'</span></div><b>'+esc(m.subject)+'</b><p>'+esc(m.body)+'</p><small>'+esc(m.status)+'</small></article>').join(""):'<div class="knowledge-empty">No messages in this conversation yet.</div>';
 root.scrollTop=root.scrollHeight;
}
async function refreshOwnerThread(){
 if(!ownerToken||!ownerThreadId)return;
 const messages=await ownerRequest("/api/owner/coordination/thread/"+encodeURIComponent(ownerThreadId));
 renderOwnerThread(messages);
}
async function refreshOwnerExecutive(){
 if(!ownerToken)return;
 const [summary,inbox]=await Promise.all([
  ownerRequest("/api/executive/summary"),
  ownerRequest("/api/owner/coordination/inbox")
 ]);
 $("owner-exec-status").textContent=summary.authenticated?"Authenticated · "+(summary.runtime_state||"runtime state unknown"):"Not authenticated";
 const counts=summary.counts||{};
 $("owner-exec-missions").textContent=counts.missions??"—";
 $("owner-exec-tasks").textContent=counts.tasks??"—";
 $("owner-exec-reviews").textContent=counts.awaiting_owner_review??"—";
 $("owner-exec-unread").textContent=inbox.filter(m=>m.status==="UNREAD").length;
 const wi=summary.whetzy_integration||{};
 const whetzyLabels={
  not_connected:"Not connected",
  authorization_gateway_ready:"Authorization only · no source client",
  client_injected_unverified:"Client injected · connection unverified",
  read_observed_current_connectivity_unverified:"Historical read observed · current connection unverified"
 };
 $("owner-whetzy-status").textContent=(whetzyLabels[wi.status]||"Status unavailable")+" · "+(wi.effective_autonomy_label||"observer_only").replaceAll("_"," ");
 const auditLabel=wi.successful_source_read_observed?"Historical source-read evidence exists":
  wi.audit_observation_status==="unavailable"?"Audit evidence unavailable":"No successful source-read event observed";
 $("owner-whetzy-detail").textContent=[
  wi.github_reader_injected?"GitHub reader injected":"No GitHub reader injected",
  auditLabel,
  "Business metrics unavailable · current connectivity unverified"
 ].join(" · ");
 const root=$("owner-inbox");
 root.innerHTML=inbox.length?inbox.map(m=>'<article class="owner-message"><div><strong>'+esc(m.sender_id)+'</strong><span>'+esc(m.priority)+' · '+esc(m.created_at)+'</span></div><b>'+esc(m.subject)+'</b><p>'+esc(m.body)+'</p><small>'+esc(m.status)+'</small>'+(m.status==="UNREAD"?'<button type="button" class="owner-ack-button" data-message-id="'+esc(m.message_id)+'">Acknowledge</button>':'')+'</article>').join(""):'<div class="knowledge-empty">No messages addressed to FGT.</div>';
 root.querySelectorAll("[data-message-id]").forEach(button=>button.addEventListener("click",async()=>{
  button.disabled=true;
  try{
   await ownerRequest("/api/owner/coordination/acknowledge",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message_id:button.dataset.messageId})});
   await refreshOwnerExecutive();
  }catch(error){button.disabled=false;$("owner-auth-status").textContent="Could not acknowledge · "+error.message;}
 }));
}
async function safeOwnerRequest(path,options={}){
 try{return {data:await ownerRequest(path,options),error:null};}
 catch(error){return {data:null,error};}
}
function renderExecutiveBriefing(result){
 const root=$("owner-jarvis-briefing"),briefing=result?.content;
 if(!briefing){root.textContent="No immutable daily briefing has been generated.";return;}
 const states=briefing.source_state||{},count=k=>(states[k]||[]).length,owner=briefing.owner_required||[];
 $("owner-jarvis-approval-count").textContent=String(owner.filter(x=>x.type==="EXACT_ACTION_APPROVAL").length);
 root.innerHTML='<div class="owner-exec-brief-meta"><strong>'+esc(briefing.briefing_date)+'</strong><span>SHA-256 · '+esc((result.content_digest||"").slice(0,18))+'…</span></div>'+
  '<div class="owner-exec-state-grid">'+["verified","stale","missing","unavailable","blocked","estimated"].map(k=>'<span><b>'+count(k)+'</b> '+esc(k)+'</span>').join("")+'</div>'+
  '<p>'+esc((briefing.recommendations||[]).join(" "))+'</p>'+
  '<div class="owner-exec-owner-required">'+(owner.length?owner.map(x=>'<div><b>'+esc(x.type)+'</b><span>'+esc(x.title||x.action||x.id)+'</span><small>'+esc(x.status||x.severity||"OWNER REQUIRED")+'</small></div>').join(""):'<div class="knowledge-empty">No Owner-required items in this snapshot.</div>')+'</div>'+
  '<small>Revenue: NOT INCLUDED · projected income is not reported as collected.</small>';
}
async function refreshMemoryEvolution(){
 if(!ownerToken)return;
 const paths=["/api/owner/memory/summary","/api/owner/memory/review-queue",
  "/api/owner/profiles","/api/owner/skill-candidates","/api/owner/reflections",
  "/api/owner/memory/records",
  "/api/owner/evolution/evaluator","/api/owner/evolution/evaluations"];
 const [summary,queue,profiles,candidates,reflections,records,evaluator,evaluations]=await Promise.all(paths.map(path=>safeOwnerRequest(path)));
 if(summary.data){
  $("owner-memory-total").textContent=summary.data.indexed??"—";
  $("owner-memory-pending").textContent=summary.data.pending_review??"—";
  $("owner-memory-approved").textContent=summary.data.approved??"—";
  $("owner-memory-revoked").textContent=summary.data.revoked??"—";
 }else{
  $("owner-memory-total").textContent="—";$("owner-memory-pending").textContent="—";
  $("owner-memory-approved").textContent="—";$("owner-memory-revoked").textContent="—";
 }
 if(candidates.data)$("owner-memory-candidates").textContent=candidates.data.length;
 else $("owner-memory-candidates").textContent="—";
 if(reflections.data)$("owner-memory-reflections").textContent=reflections.data.length;
 else $("owner-memory-reflections").textContent="—";
 const queueRoot=$("owner-memory-review-list");
 if(queue.data){
  queueRoot.innerHTML=queue.data.length?queue.data.map(item=>'<article class="knowledge-row memory-review-row"><strong>'+esc(item.memory_type)+' · '+esc(item.memory_id)+'</strong><span>'+esc(item.author_agent_id)+' · '+esc(item.data_class)+' · '+esc(item.compartment)+'</span><small>'+esc(item.source_ref)+' · SHA-256 '+esc(String(item.source_hash||"").slice(0,16))+'…</small><input type="text" aria-label="Review evidence reference" placeholder="Reason / evidence reference" data-memory-reason><div class="memory-review-actions"><button type="button" data-memory-decision="APPROVE" data-memory-id="'+esc(item.memory_id)+'">Approve</button><button type="button" data-memory-decision="REJECT" data-memory-id="'+esc(item.memory_id)+'">Reject</button></div></article>').join(""):'<div class="knowledge-empty">No memory records await Owner review.</div>';
  queueRoot.querySelectorAll("[data-memory-decision]").forEach(button=>button.addEventListener("click",async()=>{
   const row=button.closest(".memory-review-row"),reason=row.querySelector("[data-memory-reason]").value.trim();
   if(!reason){$("owner-memory-status").textContent="A reason or evidence reference is required before review.";return;}
   button.disabled=true;
   try{
    await ownerRequest("/api/owner/memory/review",{method:"POST",headers:{"Content-Type":"application/json"},
     body:JSON.stringify({memory_id:button.dataset.memoryId,decision:button.dataset.memoryDecision,reason_ref:reason})});
    await refreshMemoryEvolution();
   }catch(error){button.disabled=false;$("owner-memory-status").textContent="Review not recorded · "+error.message;}
  }));
 }else queueRoot.textContent=queue.error?.message||"Memory review queue unavailable.";
 const recordRoot=$("owner-memory-record-list");
 if(records.data){
  recordRoot.innerHTML=records.data.length?records.data.map(item=>'<article class="knowledge-row memory-record-row"><strong>'+esc(item.memory_type)+' · '+esc(item.memory_id)+'</strong><span>'+esc(item.state)+' · '+esc(item.data_class)+' · '+esc(item.compartment)+'</span><small>'+esc(item.author_agent_id)+' · '+esc(item.source_ref)+'</small><div class="memory-review-actions"><button type="button" data-memory-export="'+esc(item.memory_id)+'">Export</button><input type="text" aria-label="Revocation reason code" placeholder="Revocation reason code" data-revoke-reason><button type="button" data-memory-revoke="'+esc(item.memory_id)+'" '+(item.state==="REVOKED"?"disabled":"")+'>Revoke</button></div><pre class="memory-export-content" hidden></pre></article>').join(""):'<div class="knowledge-empty">No memory records indexed.</div>';
  recordRoot.querySelectorAll("[data-memory-export]").forEach(button=>button.addEventListener("click",async()=>{
   const row=button.closest(".memory-record-row"),output=row.querySelector(".memory-export-content");
   try{const exported=await ownerRequest("/api/owner/memory/records/"+encodeURIComponent(button.dataset.memoryExport)+"/export");
    output.hidden=false;output.textContent=exported.content_record.content;}
   catch(error){$("owner-memory-status").textContent="Export unavailable · "+error.message;}
  }));
  recordRoot.querySelectorAll("[data-memory-revoke]").forEach(button=>button.addEventListener("click",async()=>{
   const row=button.closest(".memory-record-row"),reason=row.querySelector("[data-revoke-reason]").value.trim();
   if(!reason){$("owner-memory-status").textContent="A revocation reason code is required.";return;}
   button.disabled=true;
   try{await ownerRequest("/api/owner/memory/revoke",{method:"POST",headers:{"Content-Type":"application/json"},
     body:JSON.stringify({memory_id:button.dataset.memoryRevoke,reason_code:reason})});
    await refreshMemoryEvolution();}
   catch(error){button.disabled=false;$("owner-memory-status").textContent="Revocation not recorded · "+error.message;}
  }));
 }else recordRoot.textContent=records.error?.message||"Memory records unavailable.";
 const candidateRoot=$("owner-skill-candidate-list");
 if(candidates.data){
  candidateRoot.innerHTML=candidates.data.length?candidates.data.map(item=>'<article class="knowledge-row"><strong>'+esc(item.candidate_kind||"SKILL")+' · '+esc(item.target_id||item.skill_id)+' · '+esc(item.candidate_id)+'</strong><span>'+esc(item.state)+' · '+esc(item.risk_class)+'</span><small>'+esc(item.author_agent_id)+' · SHA-256 '+esc(String(item.artifact_hash||"").slice(0,18))+'…</small><small>Promotion and activation disabled.</small></article>').join(""):'<div class="knowledge-empty">No skill candidates recorded.</div>';
 }else candidateRoot.textContent=candidates.error?.message||"Skill candidate registry unavailable.";
 const reflectionRoot=$("owner-reflection-list");
 if(reflections.data){
  reflectionRoot.innerHTML=reflections.data.length?reflections.data.map(item=>'<article class="knowledge-row"><strong>'+esc(item.reflection_id)+'</strong><span>'+esc(item.state)+' · '+esc(item.agent_id)+'</span><small>Mission '+esc(item.mission_id)+' · Run '+esc(item.run_id)+'</small><small>Mission '+esc(item.mission_status)+' · Task '+esc(item.task_status)+' · Run '+esc(item.run_status)+'</small></article>').join(""):'<div class="knowledge-empty">No evidence-grounded reflections recorded.</div>';
 }else reflectionRoot.textContent=reflections.error?.message||"Reflection journal unavailable.";
 const profileRoot=$("owner-profile-history");
 if(profiles.data){
  const entries=Object.entries(profiles.data);
  profileRoot.innerHTML=entries.length?entries.map(([agent,versions])=>'<article class="knowledge-row"><strong>'+esc(agent)+'</strong><span>'+versions.length+' immutable profile versions</span><small>'+versions.map(v=>'v'+esc(v.profile_version)+' · '+esc(v.change_kind||"LEGACY")+' · '+esc(v.runtime_version)).join(" / ")+'</small></article>').join(""):'<div class="knowledge-empty">No profile history available.</div>';
 }else profileRoot.textContent=profiles.error?.message||"Profile history unavailable.";
 if(evaluator.data){
  $("owner-evolution-sandbox-status").textContent=evaluator.data.execution_enabled?
   "Sandbox adapter configured · limits "+JSON.stringify(evaluator.data.limits):
   "UNAVAILABLE · no verified OS/WASM adapter · candidate execution refused";
 }else $("owner-evolution-sandbox-status").textContent=evaluator.error?.message||"Sandbox status unavailable.";
 const evaluationRoot=$("owner-evolution-evaluation-list");
 if(evaluations.data){
  evaluationRoot.innerHTML=evaluations.data.length?evaluations.data.map(item=>'<article class="knowledge-row"><strong>'+esc(item.candidate_id)+' · '+esc(item.suite_id)+'</strong><span>'+esc(item.state)+'</span><small>'+esc(item.tests_run)+' tests · '+esc(item.tests_failed)+' failures · '+esc(item.isolation_provider||"no isolation attestation")+'</small></article>').join(""):'<div class="knowledge-empty">No sandbox evaluations recorded.</div>';
 }else evaluationRoot.textContent=evaluations.error?.message||"Evaluation history unavailable.";
 const errors=[summary,queue,profiles,candidates,reflections,records,evaluator,evaluations].filter(x=>x.error).length;
 $("owner-memory-status").textContent=errors?errors+" memory/evolution projections unavailable; see individual panels.":"Owner-authenticated · source-backed records · no activation or promotion performed.";
}
$("owner-memory-refresh")?.addEventListener("click",refreshMemoryEvolution);

async function refreshMarketplaceAssurance(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/business-studio/assurance?limit=50");
 const rows=(result.submissions||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.submission_id)+' · '+esc(x.status)+'</strong><span>'+esc(x.job_id)+'</span><small>'+esc(x.artifact_sha256)+' · '+esc(x.reviews.length)+' reviews · '+esc(x.disputes.length)+' disputes</small></article>');
 $("studio-assurance-list").innerHTML=rows.join("")||'<div class="knowledge-empty">No submissions. Only ACTIVE jobs may submit; no activation path is enabled.</div>';
}
async function refreshMarketplaceJobs(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/business-studio/jobs?limit=50");
 $("studio-job-list").innerHTML=(result.jobs||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.title)+' · '+esc(x.status)+'</strong><span>€0 · '+esc(x.currency)+' · '+esc(x.deadline)+'</span><small>'+esc(x.job_id)+' · '+esc(x.provider_id)+' · '+esc(x.capability_id)+' · execution '+esc(x.execution)+'</small></article>').join("")||'<div class="knowledge-empty">No marketplace job drafts.</div>';
}
async function refreshExternalProviders(){
 if(!ownerToken)return;
 const [providers,caps]=await Promise.all([
  ownerRequest("/api/owner/business-studio/providers?limit=50"),
  ownerRequest("/api/owner/business-studio/providers/capabilities?limit=100")
 ]);
 const providerRows=(providers.records||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.display_label)+' · '+esc(x.jurisdiction_code)+'</strong><span>'+esc(x.status)+'</span><small>'+esc(x.provider_id)+' · '+esc(x.data_processing_role)+' · external auth '+esc(x.external_authentication)+' · runtime '+esc(x.runtime_access)+'</small></article>');
 const capRows=(caps.records||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.capability_name)+' v'+esc(x.version)+' · '+esc(x.provider_label)+'</strong><span>'+esc(x.status)+'</span><small>'+esc(x.capability_id)+' · expires '+esc(x.expires_at)+' · '+esc(x.execution_authority)+'</small></article>');
 $("studio-provider-list").innerHTML=providerRows.concat(capRows).join("")||'<div class="knowledge-empty">No external provider dossiers.</div>';
}
async function refreshBusinessSupport(){
 if(!ownerToken)return;
 const [cases,retention]=await Promise.all([
  ownerRequest("/api/owner/business-studio/support/cases?limit=50"),
  ownerRequest("/api/owner/business-studio/support/retention")
 ]);
 $("studio-support-list").innerHTML=(cases.cases||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.case_id)+' · '+esc(x.category)+' · '+esc(x.severity)+'</strong><span>'+esc(x.status)+(x.legal_hold?' · LEGAL HOLD':'')+'</span><small>'+esc(x.summary)+' · '+esc(x.intake_actor_id)+' · retention '+esc(x.retention_until||"legacy review")+'</small></article>').join("")||'<div class="knowledge-empty">No support cases.</div>';
 $("studio-support-retention").textContent="Expired eligible: "+retention.expired_eligible_for_redaction+" · Legal holds: "+retention.legal_hold_cases+" · Open/unresolved: "+retention.open_or_unresolved_cases+" · Automatic deletion: DISABLED";
}
async function refreshBusinessVenturesDivision(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/business-ventures/division");
 const d=result.division||{},lead=result.division_lead||{};
 $("ventures-division-overview").innerHTML=
  '<article class="knowledge-row"><strong>'+esc(d.name||"WI Business Ventures & Revenue")+'</strong><span>'+esc(d.status||result.staffing_state)+'</span><p>'+esc(d.mandate||"")+'</p><small>Director: '+esc(lead.title||"Commercial Director")+' · '+esc(lead.status||"UNKNOWN")+' · Active assignments '+esc(result.active_assignment_count)+' · Default budget EUR '+esc(result.default_budget_eur)+'</small></article>'+
  '<article class="knowledge-row"><strong>Governance boundary</strong><small>Owner authority '+esc(d.owner_authority||"FGT")+' · autonomy '+esc(d.autonomy||"OWNER_GATED_STAGE_GATES")+' · customer contact '+(result.customer_contact_enabled?"ENABLED":"DISABLED")+' · spend '+(result.spend_enabled?"ENABLED":"DISABLED")+'</small><small>Revenue state: '+esc(result.revenue_evidence_state)+'</small></article>'+
  (result.portfolio_businesses||[]).map(b=>'<article class="knowledge-row"><strong>Portfolio · '+esc(b.name)+'</strong><span>'+esc(b.status)+'</span><small>Compartment '+esc(b.compartment||"venture-specific")+' · access '+esc(b.initial_wi_access||"separate")+' · revenue/customer data '+esc(b.revenue_and_customer_data||"segregated")+'</small></article>').join("");
 $("ventures-division-studios").innerHTML=(result.studios||[]).map(s=>
  '<article class="knowledge-row"><strong>'+esc(s.name)+'</strong><span>'+esc(s.staffing_state)+' · '+esc(s.lead_state)+'</span><p>'+esc(s.mission)+'</p><small>Lead role: '+esc(s.lead_position)+' · active assignments '+esc(s.active_assignment_count)+' · Academy '+esc(s.academy_curriculum_id)+'</small><div><b>Talent pool (not assigned)</b><small>'+(s.talent_pool||[]).map(a=>esc(a.display_name)+" · "+esc(a.home_department)+" · "+esc(a.qualification_state)+" / "+esc(a.enrollment_state)).join(" · ")+'</small></div></article>'
 ).join("")||'<div class="knowledge-empty">No studio registry entries.</div>';
 $("ventures-division-missions").innerHTML=(result.mission_templates||[]).map(m=>
  '<article class="knowledge-row"><strong>'+esc(m.name)+'</strong><span>'+esc(m.status)+' · EUR '+esc(m.budget_eur)+'</span><p>'+esc(m.problem_hypothesis)+'</p><small>Customer hypothesis: '+esc(m.customer_hypothesis)+'</small><small>Deliverables: '+(m.deliverables||[]).map(esc).join(" · ")+'</small><small>Acceptance: '+(m.acceptance_criteria||[]).map(esc).join(" · ")+'</small><small>Metrics: '+(m.success_metrics||[]).map(esc).join(" · ")+'</small></article>'
 ).join("")||'<div class="knowledge-empty">No draft mission templates loaded.</div>';
 $("ventures-division-status").textContent="FGT-authenticated · read-only organizational projection · "+esc(result.as_of||"current static config");
}
$("owner-ventures-division-refresh")?.addEventListener("click",async()=>{
 const button=$("owner-ventures-division-refresh");button.disabled=true;
 try{await refreshBusinessVenturesDivision();}
 catch(error){$("ventures-division-status").textContent="Division projection unavailable · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
async function refreshBusinessStudioWorkspace(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/business-studio/workspace?limit=30");
 await refreshBusinessSupport();
 await refreshExternalProviders();
 await refreshMarketplaceJobs();
 await refreshMarketplaceAssurance();
 await refreshCommercialCatalogAndChannels();
 const counts=result.counts||{};
 $("studio-assets").textContent=counts.assets??"—";
 $("studio-ventures").textContent=counts.ventures??"—";
 $("studio-versions").textContent=counts.product_versions??"—";
 $("studio-releases").textContent=counts.release_approvals_not_published??"—";
 $("studio-offers").textContent=counts.offers??"—";
 $("studio-listings").textContent=counts.channel_listings??"—";
 $("studio-subscriptions").textContent=counts.subscriptions??"—";
 $("studio-support").textContent=counts.support_cases??"—";
 const render=(id,items,mapper,empty)=>{
  const root=$(id);
  root.innerHTML=items?.length?items.map(mapper).join(""):'<div class="knowledge-empty">'+esc(empty)+'</div>';
 };
 render("studio-venture-list",[...(result.ventures||[]),...(result.assets||[])],x=>
  '<article class="knowledge-row"><strong>'+esc(x.title||x.name)+'</strong><span>'+esc(x.stage||x.lifecycle_state||x.asset_type)+'</span><small>'+esc(x.venture_id||x.asset_id)+' · '+esc(x.cost_ceiling_eur??x.owner_id)+' · '+esc(x.updated_at||"")+'</small></article>',
  "No ventures or assets.");
 render("studio-product-list",[...(result.development_plans||[]),...(result.product_versions||[]),...(result.review_cases||[])],x=>
  '<article class="knowledge-row"><strong>'+esc(x.plan_id||x.version_id||x.case_id)+'</strong><span>'+esc(x.status||x.product_version||"VERSION")+'</span><small>'+esc(x.asset_id)+' · '+esc(x.artifact_sha256||x.plan_sha256||"")+' · '+esc(x.decision_count??"")+' decisions</small></article>',
  "No development plans, versions or review cases.");
 render("studio-release-list",result.release_approvals,x=>
  '<article class="knowledge-row"><strong>'+esc(x.version_id)+'</strong><span>'+esc(x.status)+'</span><small>'+esc(x.approval_id)+' · artifact '+esc(x.artifact_sha256)+' · approved '+esc(x.approved_at)+'</small></article>',
  "No Owner release approvals.");
 render("studio-channel-list",[...(result.offers||[]),...(result.channels||[]),...(result.channel_listings||[])],x=>
  '<article class="knowledge-row"><strong>'+esc(x.title||x.provider_name||x.listing_id)+'</strong><span>'+esc(x.product_type||x.channel_type||x.status||"RECORD")+'</span><small>'+esc(x.offer_id||x.channel_id||x.asset_id)+' · '+esc(x.currency||"")+' '+esc(x.amount_minor??"")+' · '+esc(x.billing_interval||x.jurisdiction||"")+'</small></article>',
  "No offers or channels.");
 render("studio-customer-list",[...(result.subscriptions||[]),...(result.support_cases||[])],x=>
  '<article class="knowledge-row"><strong>'+esc(x.subscription_id||x.case_id)+'</strong><span>'+esc(x.status)+' · '+esc(x.interval||x.category||"")+' '+esc(x.severity||"")+'</span><small>'+esc(x.order_id||"")+' · '+esc(x.current_period_end||x.updated_at||"")+'</small></article>',
  "No subscription or support records.");
 $("studio-marketplace-status").innerHTML='<div class="knowledge-row"><strong>'+esc(result.marketplace?.status||"UNKNOWN")+'</strong><span>Provider dossiers '+esc(result.marketplace?.external_provider_identities??0)+' · capabilities '+esc(result.marketplace?.capability_dossiers??0)+' · jobs '+esc(result.marketplace?.scoped_jobs??0)+'</span><small>Submissions '+esc(result.marketplace?.submitted_deliverables??0)+' · open disputes '+esc(result.marketplace?.open_disputes??0)+' · W5 settlement evidence refs '+esc(result.marketplace?.w5_settlement_evidence_records??0)+'. No provider activation, work dispatch, public listing, payment or marketplace settlement.</small></div>';
 $("studio-workspace-status").textContent="Owner-authenticated · read-only projection · "+result.as_of;
}
async function refreshCommercialCatalogAndChannels(){
 if(!ownerToken)return;
 const offers=await ownerRequest("/api/owner/business-studio/offers?limit=50");
 const channels=await ownerRequest("/api/owner/business-studio/channels?limit=50");
 $("studio-offer-list").innerHTML=(offers.offers||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.title)+' · '+esc(x.pricing_model||"LEGACY")+'</strong><span>'+esc(x.status)+' · '+esc(x.currency)+' '+esc(x.amount_minor)+'</span><small>'+esc(x.offer_id)+' · '+esc(x.billing_interval)+' · tax '+esc(x.tax_treatment||"UNASSESSED")+' · fees '+esc(x.fee_treatment||"UNASSESSED")+'</small></article>').join("")||'<div class="knowledge-empty">No commercial offers.</div>';
 $("studio-channel-list").innerHTML=(channels.channels||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.provider_name)+' · '+esc(x.channel_type)+'</strong><span>'+esc(x.status)+'</span><small>'+esc(x.channel_id)+' · '+esc(x.jurisdiction)+' · '+esc(x.currency)+' · '+esc(x.listings.length)+' listing drafts · '+esc(x.external_connection)+'</small></article>').join("")||'<div class="knowledge-empty">No channel dossiers.</div>';
}
$("studio-offer-create")?.addEventListener("click",async()=>{
 const button=$("studio-offer-create");button.disabled=true;
 try{
  const payload={version_id:$("studio-offer-version").value.trim(),product_type:$("studio-offer-product").value,
   title:$("studio-offer-title").value.trim(),description:$("studio-offer-description").value.trim(),
   currency:$("studio-offer-currency").value.trim(),amount_minor:Number($("studio-offer-amount").value),
   billing_interval:$("studio-offer-interval").value,fulfillment_type:$("studio-offer-fulfillment").value,
   fulfillment_ref:$("studio-offer-fulfillment-ref").value.trim(),terms_ref:$("studio-offer-terms").value.trim(),
   support_policy_ref:$("studio-offer-support").value.trim(),pricing_model:$("studio-offer-model").value,
   pricing_details:JSON.parse($("studio-offer-details").value||"{}"),
   territory_codes:JSON.parse($("studio-offer-territories").value||"[]"),
   entitlement_ref:$("studio-offer-entitlement").value.trim()||null,
   previous_offer_id:$("studio-offer-previous").value.trim()||null};
  const result=await ownerRequest("/api/owner/business-studio/offers",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("studio-offer-action-status").textContent="Offer "+result.offer_id+" recorded as "+result.status+". Tax and fees remain UNASSESSED; no publication or payment.";
  $("studio-offer-approve-id").value=result.offer_id;
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-offer-action-status").textContent="Offer draft rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("studio-offer-approve")?.addEventListener("click",async()=>{
 const button=$("studio-offer-approve");button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/business-studio/offers/approve",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({offer_id:$("studio-offer-approve-id").value.trim(),approval_evidence_ref:$("studio-offer-approve-evidence").value.trim()})});
  $("studio-offer-action-status").textContent="Offer "+result.offer_id+" approved for channel configuration only; NOT PUBLISHED.";
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-offer-action-status").textContent="Offer approval rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("studio-channel-create")?.addEventListener("click",async()=>{
 const button=$("studio-channel-create");button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/business-studio/channels",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({channel_type:$("studio-channel-type").value,provider_name:$("studio-channel-provider").value.trim(),
    legal_entity_ref:$("studio-channel-entity").value.trim(),jurisdiction:$("studio-channel-jurisdiction").value.trim(),
    currency:$("studio-channel-currency").value.trim(),evidence_refs:JSON.parse($("studio-channel-evidence").value||"{}")})});
  $("studio-channel-action-status").textContent="Channel "+result.channel_id+" recorded. Not connected.";
  $("studio-channel-approve-id").value=result.channel_id;$("studio-listing-channel").value=result.channel_id;
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-channel-action-status").textContent="Channel dossier rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("studio-channel-approve")?.addEventListener("click",async()=>{
 const button=$("studio-channel-approve");button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/business-studio/channels/approve",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({channel_id:$("studio-channel-approve-id").value.trim(),owner_decision_ref:$("studio-channel-approve-evidence").value.trim()})});
  $("studio-channel-action-status").textContent="Channel "+result.channel_id+" approved; connection disabled.";
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-channel-action-status").textContent="Channel approval rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("studio-listing-prepare")?.addEventListener("click",async()=>{
 const button=$("studio-listing-prepare");button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/business-studio/listings/prepare",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({channel_id:$("studio-listing-channel").value.trim(),offer_id:$("studio-listing-offer").value.trim()})});
  $("studio-channel-action-status").textContent="Listing "+result.listing_id+" is "+result.status+"; publication disabled.";
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-channel-action-status").textContent="Listing preparation rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("studio-assurance-dispute")?.addEventListener("click",async()=>{
 const b=$("studio-assurance-dispute");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/assurance/disputes",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({submission_id:$("studio-assurance-submission").value.trim(),category:$("studio-assurance-category").value,
   evidence_ref:$("studio-assurance-evidence").value.trim(),reason:$("studio-assurance-reason").value.trim()})});
  $("studio-assurance-dispute-id").value=r.dispute_id;$("studio-assurance-status").textContent="Dispute "+r.dispute_id+" opened.";await refreshMarketplaceAssurance();
 }catch(e){$("studio-assurance-status").textContent="Dispute rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-assurance-resolve")?.addEventListener("click",async()=>{
 const b=$("studio-assurance-resolve");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/assurance/disputes/resolve",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({dispute_id:$("studio-assurance-dispute-id").value.trim(),resolution:$("studio-assurance-resolution").value,
   evidence_ref:$("studio-assurance-resolution-evidence").value.trim(),rationale:$("studio-assurance-resolution-rationale").value.trim()})});
  $("studio-assurance-status").textContent="Dispute "+r.dispute_id+" resolved by FGT: "+r.resolution;await refreshMarketplaceAssurance();
 }catch(e){$("studio-assurance-status").textContent="Resolution rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-assurance-refresh")?.addEventListener("click",async()=>{
 try{await refreshMarketplaceAssurance();}catch(e){$("studio-assurance-status").textContent=e.message;}
});
$("studio-job-create")?.addEventListener("click",async()=>{
 const b=$("studio-job-create");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/jobs",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({provider_id:$("studio-job-provider").value.trim(),capability_id:$("studio-job-capability").value.trim(),
   title:$("studio-job-title").value.trim(),task_scope:$("studio-job-scope").value.trim(),
   deliverable_types:JSON.parse($("studio-job-deliverables").value),acceptance_criteria:JSON.parse($("studio-job-criteria").value),
   deadline:$("studio-job-deadline").value.trim(),budget_minor:Number($("studio-job-budget").value),currency:"EUR",
   confidentiality_ref:$("studio-job-confidentiality").value.trim(),ip_license_ref:$("studio-job-ip").value.trim(),
   cancellation_ref:$("studio-job-cancellation").value.trim()})});
  $("studio-job-status").textContent="Job "+r.job_id+" recorded as "+r.status+"; execution remains DISABLED.";
  $("studio-job-approve-id").value=r.job_id;$("studio-job-cancel-id").value=r.job_id;await refreshMarketplaceJobs();
 }catch(e){$("studio-job-status").textContent="Job draft rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-job-approve")?.addEventListener("click",async()=>{
 const b=$("studio-job-approve");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/jobs/approve",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({job_id:$("studio-job-approve-id").value.trim(),approval_evidence_ref:$("studio-job-approve-evidence").value.trim()})});
  $("studio-job-status").textContent="Job "+r.job_id+" is "+r.status+"; activation and external contact remain disabled.";await refreshMarketplaceJobs();
 }catch(e){$("studio-job-status").textContent="Job approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-job-cancel")?.addEventListener("click",async()=>{
 const b=$("studio-job-cancel");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/jobs/cancel",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({job_id:$("studio-job-cancel-id").value.trim(),evidence_ref:$("studio-job-cancel-evidence").value.trim(),
   reason:$("studio-job-cancel-reason").value.trim()})});
  $("studio-job-status").textContent="Job "+r.job_id+" cancelled; "+r.execution+".";await refreshMarketplaceJobs();
 }catch(e){$("studio-job-status").textContent="Job cancellation rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-provider-create")?.addEventListener("click",async()=>{
 const b=$("studio-provider-create");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/providers",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({display_label:$("studio-provider-label").value.trim(),legal_entity_ref:$("studio-provider-legal").value.trim(),
   accountable_person_ref:$("studio-provider-person").value.trim(),jurisdiction_code:$("studio-provider-jurisdiction").value.trim(),
   legal_status_ref:$("studio-provider-legal-status").value.trim(),tax_status_ref:$("studio-provider-tax").value.trim(),
   terms_acceptance_ref:$("studio-provider-terms").value.trim(),privacy_review_ref:$("studio-provider-privacy").value.trim(),
   data_processing_role:$("studio-provider-role").value})});
  $("studio-provider-status").textContent="Provider "+r.provider_id+" recorded as "+r.status+". All external access remains denied.";
  $("studio-provider-cap-provider").value=r.provider_id;$("studio-provider-revoke-id").value=r.provider_id;await refreshExternalProviders();
 }catch(e){$("studio-provider-status").textContent="Provider dossier rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-provider-cap-create")?.addEventListener("click",async()=>{
 const b=$("studio-provider-cap-create");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/providers/capabilities",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({provider_id:$("studio-provider-cap-provider").value.trim(),capability_name:$("studio-provider-cap-name").value.trim(),
   version:Number($("studio-provider-cap-version").value),scope:JSON.parse($("studio-provider-cap-scope").value),
   evidence_refs:JSON.parse($("studio-provider-cap-evidence").value),expires_at:$("studio-provider-cap-expiry").value.trim()})});
  $("studio-provider-status").textContent="Capability "+r.capability_id+" recorded as DRAFT; execution denied.";
  $("studio-provider-cap-approve-id").value=r.capability_id;await refreshExternalProviders();
 }catch(e){$("studio-provider-status").textContent="Capability draft rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-provider-cap-approve")?.addEventListener("click",async()=>{
 const b=$("studio-provider-cap-approve");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/providers/capabilities/approve",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({capability_id:$("studio-provider-cap-approve-id").value.trim(),
   approval_evidence_ref:$("studio-provider-cap-approve-evidence").value.trim()})});
  $("studio-provider-status").textContent="Capability "+r.capability_id+" approved as "+r.status+"; provider activation and job authority remain disabled.";
  await refreshExternalProviders();
 }catch(e){$("studio-provider-status").textContent="Capability approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-provider-revoke")?.addEventListener("click",async()=>{
 const b=$("studio-provider-revoke");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/providers/revoke",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({provider_id:$("studio-provider-revoke-id").value.trim(),
   evidence_ref:$("studio-provider-revoke-evidence").value.trim(),reason:$("studio-provider-revoke-reason").value.trim()})});
  $("studio-provider-status").textContent="Provider "+r.provider_id+" revoked; all capability and access states disabled.";
  await refreshExternalProviders();
 }catch(e){$("studio-provider-status").textContent="Provider revocation rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-support-update")?.addEventListener("click",async()=>{
 const b=$("studio-support-update");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/support/cases/status",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({case_id:$("studio-support-case-id").value.trim(),status:$("studio-support-status").value,
   evidence_ref:$("studio-support-status-evidence").value.trim(),decision_note:$("studio-support-status-note").value.trim()})});
  $("studio-support-retention").textContent="Case "+r.case_id+" updated to "+r.status;await refreshBusinessSupport();
 }catch(e){$("studio-support-retention").textContent="Support update rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-support-hold-submit")?.addEventListener("click",async()=>{
 const b=$("studio-support-hold-submit");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/support/cases/legal-hold",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({case_id:$("studio-support-case-id").value.trim(),enabled:$("studio-support-hold").value==="true",
   evidence_ref:$("studio-support-hold-evidence").value.trim()})});
  $("studio-support-retention").textContent="Legal hold "+(r.legal_hold?"enabled":"released")+" for "+r.case_id;await refreshBusinessSupport();
 }catch(e){$("studio-support-retention").textContent="Legal hold rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-support-redact")?.addEventListener("click",async()=>{
 const b=$("studio-support-redact");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/support/cases/redact",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({case_id:$("studio-support-case-id").value.trim(),evidence_ref:$("studio-support-redact-evidence").value.trim(),
   reason:$("studio-support-redact-reason").value.trim()})});
  $("studio-support-retention").textContent="Case "+r.case_id+" redacted. Immutable event history retained.";await refreshBusinessSupport();
 }catch(e){$("studio-support-retention").textContent="Redaction rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("studio-support-retention-refresh")?.addEventListener("click",async()=>{
 try{await refreshBusinessSupport();}catch(e){$("studio-support-retention").textContent=e.message;}
});
$("studio-support-retention-run")?.addEventListener("click",async()=>{
 const b=$("studio-support-retention-run");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/business-studio/support/retention/redact",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({evidence_ref:$("studio-support-retention-evidence").value.trim(),limit:50})});
  $("studio-support-retention").textContent="Owner-approved redactions: "+r.count+"; automatic deletion remains DISABLED.";await refreshBusinessSupport();
 }catch(e){$("studio-support-retention").textContent="Retention action rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("owner-studio-refresh")?.addEventListener("click",async()=>{
 try{await refreshBusinessStudioWorkspace();}
 catch(error){$("studio-workspace-status").textContent="Business Studio unavailable · "+error.message;}
});

$("studio-venture-propose")?.addEventListener("click",async()=>{
 const button=$("studio-venture-propose");button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/business-studio/ventures",{method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify({action:"PROPOSE",venture_id:$("studio-venture-id").value.trim(),
    title:$("studio-venture-title").value.trim(),
    problem_statement:$("studio-venture-problem").value.trim(),
    evidence_refs:[$("studio-venture-evidence").value.trim()],cost_ceiling_eur:0})
  });
  $("studio-venture-action-status").textContent="Venture "+result.venture_id+" recorded as "+result.stage+" with EUR 0 ceiling. No execution or external action occurred.";
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-venture-action-status").textContent="Venture not recorded · "+error.message;}
 finally{button.disabled=!ownerToken;}
});

$("studio-venture-transition")?.addEventListener("click",async()=>{
 const button=$("studio-venture-transition");button.disabled=true;
 const payload={
  venture_id:$("studio-venture-transition-id").value.trim(),
  target:$("studio-venture-transition-target").value,
  evidence_ref:$("studio-venture-transition-evidence").value.trim()||null,
  governance_docket_id:$("studio-venture-transition-docket").value.trim()||null
 };
 try{
  const result=await ownerRequest("/api/owner/business-studio/ventures",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify({action:"TRANSITION",payload})});
  $("studio-venture-transition-status").textContent="Venture "+result.venture_id+" transitioned to "+result.stage+
   (result.governance_docket_id?" · governance docket "+result.governance_docket_id:" · no governance decision required for this technical stage")+
   ". No external action was performed.";
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-venture-transition-status").textContent="Venture transition rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("studio-asset-transition-button")?.addEventListener("click",async()=>{
 const button=$("studio-asset-transition-button");button.disabled=true;
 try{
  const action=$("studio-asset-transition").value;
  const payload={action,asset_id:$("studio-asset-id").value.trim(),
   evidence_refs:[$("studio-asset-evidence").value.trim()]};
  if(action==="APPROVE_ASSET")payload.approval_ref=$("studio-asset-approval").value.trim();
  const result=await ownerRequest("/api/owner/business-studio/ventures",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("studio-asset-action-status").textContent="Asset "+result.asset_id+" moved to "+result.lifecycle_state+". No publication, deployment or connection occurred.";
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-asset-action-status").textContent="Asset transition rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("studio-plan-create")?.addEventListener("click",async()=>{
 const button=$("studio-plan-create");button.disabled=true;
 const split=id=>$(id).value.split(",").map(x=>x.trim()).filter(Boolean);
 try{
  const result=await ownerRequest("/api/owner/business-studio/development-plans",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify({
    asset_id:$("studio-plan-asset").value.trim(),
    objective:$("studio-plan-objective").value.trim(),
    scope:split("studio-plan-scope"),
    acceptance_criteria:split("studio-plan-criteria"),
    evidence_refs:split("studio-plan-evidence")
   })});
  $("studio-plan-action-status").textContent="Development plan "+result.plan_id+" recorded. Execution NOT_AUTHORIZED · EUR 0 · workers not assigned.";
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-plan-action-status").textContent="Development plan not created · "+error.message;}
 finally{button.disabled=!ownerToken;}
});

$("studio-version-record")?.addEventListener("click",async()=>{
 const button=$("studio-version-record");button.disabled=true;
 const split=id=>$(id).value.split(",").map(x=>x.trim()).filter(Boolean);
 try{
  const result=await ownerRequest("/api/owner/business-studio/product-versions",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify({
    asset_id:$("studio-version-asset").value.trim(),
    development_plan_id:$("studio-version-plan").value.trim(),
    product_version:$("studio-version-number").value.trim(),
    artifact_ref:$("studio-version-artifact").value.trim(),
    artifact_sha256:$("studio-version-sha").value.trim(),
    changelog:$("studio-version-changelog").value.trim(),
    dependency_refs:split("studio-version-deps"),
    license_status:$("studio-version-license").value.trim(),
    license_evidence_refs:split("studio-version-license-evidence"),
    provenance_refs:split("studio-version-provenance"),
    rollback_ref:$("studio-version-rollback").value.trim()
   })});
  $("studio-version-action-status").textContent="Version "+result.product_version+" recorded for "+result.asset_id+". Release remains "+result.metadata.release_status+".";
  $("studio-version-plan").value=result.development_plan_id;
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-version-action-status").textContent="Product version not recorded · "+error.message;}
 finally{button.disabled=!ownerToken;}
});

$("studio-review-open")?.addEventListener("click",async()=>{
 const button=$("studio-review-open");button.disabled=true;
 const refs=$("studio-review-evidence").value.split(",").map(x=>x.trim()).filter(Boolean);
 try{
  const result=await ownerRequest("/api/owner/business-studio/reviews/open",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify({
    version_id:$("studio-review-version").value.trim(),opening_evidence_refs:refs
   })});
  $("studio-review-open-status").textContent="Independent QA case "+result.case_id+" opened for exact version "+result.version_id+". Author "+result.author_id+" cannot review this artifact.";
  $("studio-release-version").value=result.version_id;
  $("studio-release-case").value=result.case_id;
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-review-open-status").textContent="QA case not opened · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("studio-release-approve")?.addEventListener("click",async()=>{
 const button=$("studio-release-approve");button.disabled=true;
 try{
  const manifest=JSON.parse($("studio-release-manifest").value);
  const rights=$("studio-release-rights").value.split(",").map(x=>x.trim()).filter(Boolean);
  const result=await ownerRequest("/api/owner/business-studio/releases/approve",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify({
    version_id:$("studio-release-version").value.trim(),
    review_case_id:$("studio-release-case").value.trim(),
    governance_docket_id:$("studio-release-governance-docket").value.trim(),
    rights_evidence_refs:rights,release_manifest:manifest
   })});
  $("studio-release-action-status").textContent="Owner release approval recorded as "+result.status+". It remains unpublished and undeployed.";
  await refreshBusinessStudioWorkspace();
 }catch(error){$("studio-release-action-status").textContent="Release approval not recorded · "+error.message;}
 finally{button.disabled=!ownerToken;}
});

async function refreshCommercialWorkspace(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/commercial/workspace?limit=30");
 const counts=result.counts||{};
 $("commercial-opportunities").textContent=counts.opportunities??"—";
 $("commercial-eligible").textContent=counts.eligible_opportunities??"—";
 $("commercial-quotes").textContent=counts.approved_quotes_not_sent??"—";
 $("commercial-orders").textContent=counts.orders??"—";
 $("commercial-payouts").textContent=counts.payout_records??"—";
 $("commercial-pilots").textContent=counts.pilots??"—";
 $("commercial-experiments").textContent=(counts.experiments??"—")+" · "+(counts.active_experiments??"—");
 $("commercial-buyer-evidence").textContent=(counts.buyer_evidence_reviewed??"—")+" / "+(counts.buyer_evidence_records??"—");
 const render=(id,items,mapper,empty)=>{
  const root=$(id);
  root.innerHTML=items?.length?items.map(mapper).join(""):'<div class="knowledge-empty">'+esc(empty)+'</div>';
 };
 render("commercial-opportunity-list",result.opportunities,x=>
  '<article class="knowledge-row"><strong>'+esc(x.title)+'</strong><span>'+esc(x.category)+' · '+esc(x.state||"NOT_REVIEWED")+'</span><small>'+esc(x.opportunity_id)+' · '+esc(x.jurisdiction)+' · expires '+esc(x.expires_at)+'</small><small>Eligibility review: '+esc(JSON.stringify(x.eligibility_matrix||{}).slice(0,500))+'</small></article>',
  "No opportunity records.");
 render("commercial-experiment-list",result.experiments,x=>{
  const economics=x.unit_economics||{};
  const pipeline=Object.entries(economics.pipeline_counts||{}).map(([k,v])=>k+" "+v).join(" · ");
  const revenue= economics.revenue_collected_minor==null?"revenue unavailable":("collected "+x.currency+" "+economics.revenue_collected_minor+" minor");
  const cost=economics.documented_total_costs_minor==null?"costs unavailable":("costs "+x.currency+" "+economics.documented_total_costs_minor+" minor");
  return '<article class="knowledge-row"><strong>'+esc(x.title)+'</strong><span>'+esc(x.state)+' · evaluation '+esc(x.latest_evaluation||"UNKNOWN")+' · outcome '+esc(x.final_outcome||"NONE")+'</span><small>'+esc(x.experiment_id)+' · '+esc(x.measurement_count)+' measurements · '+esc(revenue)+' · '+esc(cost)+'</small><small>Economics: '+esc(x.unit_economics_status)+' · zero-budget ceiling '+esc(x.max_cost_minor)+' minor units</small><small>Buyer pipeline: '+esc(pipeline||"no buyer states")+'</small></article>';
 }, "No governed experiments.");
 render("commercial-buyer-evidence-list",result.buyer_evidence,x=>
  '<article class="knowledge-row"><strong>'+esc(x.evidence_type)+' · '+esc(x.evidence_id)+'</strong><span>'+esc(x.latest_review_state||"UNREVIEWED")+' · confidence '+esc(x.latest_review_confidence??"—")+'</span><small>'+esc(x.experiment_id)+' · '+esc(x.currency||"amount n/a")+' '+esc(x.amount_minor??"")+' minor units · '+esc(x.review_count)+' reviews</small><small>Reference '+esc(x.source_ref)+' · consent reference '+esc(x.consent_ref||"not recorded")+'</small></article>',
  "No buyer evidence recorded.");
 const pipeline=result.buyer_pipeline||{};
 $("commercial-buyer-pipeline").innerHTML=Object.keys(pipeline).length?'<div class="knowledge-row"><strong>Buyer pipeline counts</strong><small>'+Object.entries(pipeline).map(([k,v])=>esc(k)+" "+esc(v)).join(" · ")+'</small></div>':'';
 render("commercial-order-list",[...(result.quotes||[]),...(result.orders||[])],x=>
  '<article class="knowledge-row"><strong>'+esc(x.quote_id||x.order_id)+'</strong><span>'+esc(x.status||x.latest_event)+'</span><small>'+esc(x.currency)+' '+esc(x.amount_minor)+' minor units · '+esc(x.offer_id)+'</small></article>',
  "No quotes or orders.");
 render("commercial-payout-list",result.payout_records,x=>
  '<article class="knowledge-row"><strong>'+esc(x.settlement_id)+'</strong><span>'+esc(x.currency)+' · net '+esc(x.net_minor)+' minor units</span><small>Bank match: '+esc(x.bank_match_state||"NONE")+' · review '+esc(x.bank_statement_review_state||"—")+' · accounting '+esc(x.accounting_transfer_state)+' · bank verified: NO</small></article>',
  "No payout records.");
 render("commercial-venture-list",result.ventures,x=>
  '<article class="knowledge-row"><strong>'+esc(x.title)+'</strong><span>'+esc(x.stage)+'</span><small>'+esc(x.venture_id)+' · budget ceiling EUR '+esc(x.cost_ceiling_eur)+'</small></article>',
  "No venture records.");
 render("commercial-pilot-list",result.read_only_pilots,x=>
  '<article class="knowledge-row"><strong>'+esc(x.pilot_id)+'</strong><span>'+esc(x.status)+'</span><small>'+esc(x.principal_count)+' participants · '+esc((x.capabilities||[]).join(", "))+' · reviewer '+esc(x.reviewer_id||"pending")+'</small></article>',
  "No read-only pilots prepared.");
 $("commercial-workspace-status").textContent="Owner-authenticated · read-only projection · "+esc(result.as_of);
}
$("owner-commercial-refresh")?.addEventListener("click",async()=>{
 try{await refreshCommercialWorkspace();}
 catch(error){$("commercial-workspace-status").textContent="Workspace unavailable · "+error.message;}
});
$("commercial-pilot-prepare")?.addEventListener("click",async()=>{
 const payload={
  pilot_id:$("commercial-pilot-id").value.trim(),
  principal_ids:$("commercial-pilot-agents").value.split(",").map(x=>x.trim()).filter(Boolean),
  approval_ref:$("commercial-pilot-approval").value.trim(),
  scope:{capabilities:["runtime.status.read","context.read","artifact.read"],
   external_effects:false,financial_actions:false}
 };
 const button=$("commercial-pilot-prepare");button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/pilot/prepare",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("commercial-pilot-action-status").textContent="Pilot "+result.pilot_id+" prepared. Execution has not started.";
  $("commercial-pilot-accept-id").value=result.pilot_id;
  await refreshCommercialWorkspace();
 }catch(error){$("commercial-pilot-action-status").textContent="Pilot not prepared · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("commercial-pilot-accept")?.addEventListener("click",async()=>{
 const button=$("commercial-pilot-accept");button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/pilot/accept",{method:"POST",
   headers:{"Content-Type":"application/json"},body:JSON.stringify({
    pilot_id:$("commercial-pilot-accept-id").value.trim(),
    acceptance_ref:$("commercial-pilot-accept-ref").value.trim()
   })});
  $("commercial-pilot-action-status").textContent="FGT acceptance recorded for "+result.pilot_id+". No pilot execution occurred.";
  await refreshCommercialWorkspace();
 }catch(error){$("commercial-pilot-action-status").textContent="Pilot acceptance not recorded · "+error.message;}
 finally{button.disabled=!ownerToken;}
});

async function refreshFinancialRecovery(){
 if(!ownerToken)return;
 const r=await ownerRequest("/api/owner/finance/recovery");
 const retention=r.retention||{};
 const agents=(r.configured_agents||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.agent_id)+' · '+(x.enabled?"enabled":"disabled")+'</strong><small>'+esc(x.departments.join(", "))+' · '+esc(x.runtime_version)+'</small></article>').join("");
 const sessions=(r.agent_sessions||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.agent_id)+' · '+esc(x.active)+' active sessions</strong><small>'+esc(x.total)+' total · '+esc(x.revoked)+' revoked</small></article>').join("");
 $("financial-recovery-inventory").innerHTML='<article class="knowledge-row"><strong>Database integrity · '+esc(r.database_integrity.integrity_check)+'</strong><span>Foreign-key errors '+esc(r.database_integrity.foreign_key_errors)+' · schema v'+esc(r.database_integrity.schema_version)+'</span></article>'+
 '<article class="knowledge-row"><strong>Encrypted backup · '+esc(r.encrypted_backup.status)+'</strong><span>Records '+esc(r.encrypted_backup.records.length)+' · plaintext fallback '+esc(r.encrypted_backup.plaintext_fallback)+'</span></article>'+
 '<article class="knowledge-row"><strong>Retention preview</strong><span>Eligible '+esc(retention.artifacts_eligible??"unavailable")+' · legal holds excluded '+esc(retention.legal_hold_artifacts_excluded??"unavailable")+'</span></article>'+
 '<article class="knowledge-row"><strong>Owner sessions</strong><span>'+esc(r.owner_sessions.active??0)+' active · '+esc(r.owner_sessions.revoked??0)+' revoked</span></article>'+agents+sessions;
 $("financial-recovery-status").textContent="Encrypted provider "+(r.encrypted_backup.provider_ready?"READY":"NOT CONFIGURED")+" · live restore "+r.restore.live_restore+" · rollback rehearsal "+r.restore.rollback_rehearsal+" · access review "+r.access_review+" · external backup "+r.external_backup_destination+".";
 $("financial-backup-create").disabled=!ownerToken||!r.encrypted_backup.provider_ready;
 $("financial-restore-preview").disabled=!ownerToken||!r.restore.preview_supported;
}
$("financial-recovery-refresh")?.addEventListener("click",async()=>{
 const b=$("financial-recovery-refresh");b.disabled=true;
 try{await refreshFinancialRecovery();}catch(e){$("financial-recovery-status").textContent="Recovery status unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("financial-backup-create")?.addEventListener("click",async()=>{
 const b=$("financial-backup-create");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/recovery/backups",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({evidence_ref:$("financial-backup-evidence").value.trim()})});
  $("financial-recovery-status").textContent="Backup result · "+r.status+" · encryption "+(r.encryption_state||"not created")+" · live restore DISABLED.";
  if(r.artifact_ref)$("financial-restore-artifact").value=r.artifact_ref;
  await refreshFinancialRecovery();
 }catch(e){$("financial-recovery-status").textContent="Backup creation blocked · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("financial-restore-preview")?.addEventListener("click",async()=>{
 const b=$("financial-restore-preview");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/recovery/restore-preview",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({artifact_ref:$("financial-restore-artifact").value.trim()})});
  $("financial-recovery-status").textContent="Restore preview "+(r.preview_valid?"VALID":"INVALID")+" · schema v"+r.schema_version+" · tables "+r.table_count+" · live restore "+r.live_restore+" · restore execution "+r.restore_execution+".";
 }catch(e){$("financial-recovery-status").textContent="Restore preview rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshTaxObligations(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/finance/tax-obligations?limit=100");
 $("tax-obligation-list").innerHTML=(result.obligations||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.obligation_type)+' · '+esc(x.status)+'</strong><span>'+esc(x.jurisdiction_code)+' · due '+esc(x.due_date)+' · '+esc(x.deadline_state)+'</span><small>'+esc(x.obligation_id)+' · '+esc(x.currency)+' '+esc(x.source_stated_amount_minor??"amount unassessed")+' · tax '+esc(x.tax_treatment)+' · filing '+esc(x.filing)+'</small></article>').join("")||'<div class="knowledge-empty">No statutory obligations recorded.</div>';
}
$("tax-obligations-refresh")?.addEventListener("click",async()=>{
 const b=$("tax-obligations-refresh");b.disabled=true;
 try{await refreshTaxObligations();}catch(e){$("tax-obligation-status").textContent="Obligation inventory unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("tax-obligation-create")?.addEventListener("click",async()=>{
 const b=$("tax-obligation-create");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/tax-obligations",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({policy_id:$("tax-policy-id").value.trim(),obligation_type:$("tax-obligation-type").value,
    jurisdiction_code:$("tax-jurisdiction").value.trim(),period_ref:$("tax-period").value.trim(),
    due_date:$("tax-due-date").value,currency:$("tax-currency").value.trim(),
    source_stated_amount_minor:$("tax-amount").value===""?null:Number($("tax-amount").value),
    counterparty_ref_hash:$("tax-counterparty").value.trim()||null,
    source_evidence_ref:$("tax-source-evidence").value.trim(),
    source_document_sha256:$("tax-source-digest").value.trim(),
    adviser_review_ref:$("tax-adviser-reference").value.trim(),
    idempotency_key:$("tax-idempotency").value.trim()})});
  $("tax-obligation-approve-id").value=r.obligation_id;
  $("tax-obligation-status").textContent="Obligation "+r.obligation_id+" recorded as "+r.status+"; tax treatment UNASSESSED and filing/payment disabled.";
  await refreshTaxObligations();
 }catch(e){$("tax-obligation-status").textContent="Obligation draft rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("tax-obligation-approve")?.addEventListener("click",async()=>{
 const b=$("tax-obligation-approve");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/tax-obligations/approve",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({obligation_id:$("tax-obligation-approve-id").value.trim(),
    approval_evidence_ref:$("tax-obligation-approval").value.trim()})});
  $("tax-obligation-status").textContent="Obligation "+r.obligation_id+" approved for tracking only; tax UNASSESSED, filing and payments disabled.";
  await refreshTaxObligations();
 }catch(e){$("tax-obligation-status").textContent="Obligation tracking approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshTreasuryCompartments(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/finance/treasury-compartments?limit=100");
 $("treasury-compartment-list").innerHTML=(result.compartments||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.compartment)+' · v'+esc(x.version)+' · '+esc(x.status)+'</strong><span>'+esc(x.currency)+' · limit '+esc(x.max_exposure_minor)+' minor units</span><small>'+esc(x.compartment_id)+' · accounts '+esc(x.account_codes.join(", "))+' · actual exposure '+esc(x.actual_exposure)+' · execution '+esc(x.execution)+'</small></article>').join("")||'<div class="knowledge-empty">No treasury classifications recorded.</div>';
}
$("cashflow-forecast-run")?.addEventListener("click",async()=>{
 const b=$("cashflow-forecast-run");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/cash-flow/forecast",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({currency:$("cashflow-currency").value.trim(),horizon_days:Number($("cashflow-horizon").value),
    baseline_evidence_ref:$("cashflow-baseline-evidence").value.trim(),
    inflow_best_bps:Number($("cashflow-inflow-best").value),inflow_base_bps:Number($("cashflow-inflow-base").value),
    inflow_worst_bps:Number($("cashflow-inflow-worst").value),outflow_best_bps:Number($("cashflow-outflow-best").value),
    outflow_base_bps:Number($("cashflow-outflow-base").value),outflow_worst_bps:Number($("cashflow-outflow-worst").value)})});
  const names=["best","base","worst"];
  $("cashflow-forecast-results").innerHTML=names.map(k=>'<article class="knowledge-row"><strong>'+esc(k.toUpperCase())+' scenario</strong><span>In '+esc(r.scenarios[k].inflows_minor)+' · Out '+esc(r.scenarios[k].outflows_minor)+' · Net '+esc(r.scenarios[k].net_movement_minor)+' minor units</span><small>Ending ledger balance '+esc(r.scenarios[k].ending_ledger_balance_minor??"NOT AVAILABLE")+'</small></article>').join("");
  $("cashflow-forecast-status").textContent="Forecast "+r.as_of_date+" → "+r.through_date+" · "+r.source_document_count+" approved due-date documents · overdue "+r.overdue_document_count+" · ledger baseline "+r.opening_balance_state+" · runway "+r.runway_state+" · bank NOT VERIFIED · actual cash NOT VERIFIED.";
 }catch(e){$("cashflow-forecast-status").textContent="Cash-flow forecast rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("treasury-compartments-refresh")?.addEventListener("click",async()=>{
 const b=$("treasury-compartments-refresh");b.disabled=true;
 try{await refreshTreasuryCompartments();}catch(e){$("treasury-compartment-status").textContent="Treasury inventory unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("treasury-compartment-create")?.addEventListener("click",async()=>{
 const b=$("treasury-compartment-create");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/treasury-compartments",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({compartment:$("treasury-compartment").value,version:Number($("treasury-version").value),
    currency:$("treasury-currency").value.trim(),account_codes:JSON.parse($("treasury-accounts").value),
    max_exposure_minor:Number($("treasury-limit").value),risk_limit_evidence_ref:$("treasury-limit-evidence").value.trim(),
    classification_evidence_ref:$("treasury-class-evidence").value.trim(),risk_notes:$("treasury-risk-notes").value.trim()})});
  $("treasury-approve-id").value=r.compartment_id;$("treasury-suspend-id").value=r.compartment_id;
  $("treasury-compartment-status").textContent="Compartment "+r.compartment_id+" recorded as "+r.status+"; execution and custody disabled.";
  await refreshTreasuryCompartments();
 }catch(e){$("treasury-compartment-status").textContent="Treasury draft rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("treasury-compartment-approve")?.addEventListener("click",async()=>{
 const b=$("treasury-compartment-approve");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/treasury-compartments/approve",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({compartment_id:$("treasury-approve-id").value.trim(),approval_evidence_ref:$("treasury-approve-evidence").value.trim()})});
  $("treasury-compartment-status").textContent="Approved "+r.compartment_id+" as read-only classification; custody, withdrawals and execution remain disabled.";
  await refreshTreasuryCompartments();
 }catch(e){$("treasury-compartment-status").textContent="Treasury approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("treasury-compartment-suspend")?.addEventListener("click",async()=>{
 const b=$("treasury-compartment-suspend");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/treasury-compartments/suspend",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({compartment_id:$("treasury-suspend-id").value.trim(),evidence_ref:$("treasury-suspend-evidence").value.trim(),
    reason:$("treasury-suspend-reason").value.trim()})});
  $("treasury-compartment-status").textContent="Compartment "+r.compartment_id+" suspended.";
  await refreshTreasuryCompartments();
 }catch(e){$("treasury-compartment-status").textContent="Treasury suspension rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshTokenReadiness(){
 if(!ownerToken)return;
 const overview=await ownerRequest("/api/owner/token-readiness/overview");
 $("token-readiness-overview").innerHTML='<span>i</span><p><strong>'+esc(overview.program)+'</strong> · launch '+esc(overview.launch_eligibility)+' · legal clearance '+esc(overview.external_legal_clearance)+' · external audit '+esc(overview.external_security_audit)+' · publication '+esc(overview.publication)+' · fundraising '+esc(overview.fundraising)+' · live markets '+esc(overview.live_market_activity)+'</p><p>Blockers: '+esc((overview.blockers||[]).join(" · "))+'</p>';
 $("token-readiness-kill-switches").innerHTML=Object.entries(overview.kill_switches||{}).map(([k,v])=>'<article class="knowledge-row"><strong>'+esc(k.replaceAll("_"," "))+'</strong><span>'+esc(v)+'</span></article>').join("")||'<div class="knowledge-empty">No kill-switch data.</div>';
 const result=await ownerRequest("/api/owner/token-readiness/proposals?limit=50");
 $("token-readiness-list").innerHTML=(result.proposals||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.name)+' · '+esc(x.symbol)+' · '+esc(x.status)+'</strong><span>'+esc(x.proposal_id)+' · revision '+esc(x.revision)+'</span><small>'+esc(x.purpose)+' · alternatives: '+esc((x.alternatives||[]).join(", "))+' · issuer: '+esc(x.issuer_hypothesis)+' · decisions: '+esc(x.decisions.length)+' · issuance '+esc(x.issuance)+' · wallets '+esc(x.wallets)+'</small></article>').join("")||'<div class="knowledge-empty">No token research proposals.</div>';
 const legal=await ownerRequest("/api/owner/token-readiness/legal-dossiers?limit=50");
 $("token-legal-list").innerHTML=(legal.legal_dossiers||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.jurisdiction_code)+' · '+esc(x.classification_hypothesis)+'</strong><span>'+esc(x.dossier_id)+' · '+esc(x.evidence_state)+'</span><small>'+esc((x.legal_topics||[]).join(", "))+' · conclusion '+esc(x.legal_conclusion)+' · launch '+esc(x.launch_eligibility)+' · counsel '+esc(x.counsel_identity_ref||"not provided")+'</small></article>').join("")||'<div class="knowledge-empty">No legal dossiers.</div>';
 const issuers=await ownerRequest("/api/owner/token-readiness/issuer-dossiers?limit=50");
 $("token-issuer-list").innerHTML=(issuers.issuer_dossiers||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.issuer_type)+' · '+esc(x.jurisdiction_code)+'</strong><span>'+esc(x.issuer_dossier_id)+' · '+esc(x.verification_state)+'</span><small>'+esc(x.accountable_party_ref)+' · Founder separate '+esc(x.founder_personal_separate)+' · Whetzy excluded '+esc(x.whetzy_excluded)+' · agent ownership disabled '+esc(x.agent_ownership_disabled)+'</small></article>').join("")||'<div class="knowledge-empty">No issuer dossiers.</div>';
 const participation=await ownerRequest("/api/owner/token-readiness/participation?limit=100");
 $("token-participation-list").innerHTML=(participation.declarations||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.agent_id)+' · '+(x.interested?"OPTED_IN":"OPTED_OUT")+'</strong><span>'+esc(x.declaration_id)+' · v'+esc(x.version)+'</span><small>'+esc(x.scope)+' · ownership '+esc(x.ownership)+' · allocation '+esc(x.token_allocation)+' · compensation '+esc(x.compensation)+' · wallet '+esc(x.wallet)+'</small></article>').join("")||'<div class="knowledge-empty">No agent interest declarations.</div>';
 const reviews=await ownerRequest("/api/owner/token-readiness/reviews?limit=100");
 $("token-reviews-list").innerHTML=(reviews.reviews||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.artifact_type)+' · '+esc(x.review_category)+' · '+esc(x.decision)+'</strong><span>'+esc(x.review_id)+' · '+esc(x.reviewer_id)+'</span><small>'+esc(x.review_status)+' · legal opinion '+esc(x.legal_opinion)+' · external audit '+esc(x.external_audit)+' · launch '+esc(x.launch_eligibility)+'</small></article>').join("")||'<div class="knowledge-empty">No token reviews.</div>';
 const specs=await ownerRequest("/api/owner/token-readiness/contract-specs?limit=50");
 $("token-spec-list").innerHTML=(specs.specifications||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.chain_family)+' · '+esc(x.token_standard)+' · v'+esc(x.spec_version)+'</strong><span>'+esc(x.spec_id)+' · '+esc(x.security_review)+'</span><small>'+esc(x.threats.length)+' threat categories · '+esc(x.invariants.length)+' invariants · '+esc(x.payload_sha256)+' · '+esc(x.compilation)+' · deployment '+esc(x.deployment)+'</small></article>').join("")||'<div class="knowledge-empty">No contract specifications.</div>';
 const scenarios=await ownerRequest("/api/owner/token-readiness/tokenomics-scenarios?limit=50");
 $("tokenomics-list").innerHTML=(scenarios.scenarios||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.scenario_name)+' · '+esc(x.status)+'</strong><span>'+esc(x.scenario_id)+' · '+esc(x.assumptions_sha256)+'</span><small>Supply '+esc(x.outputs.max_supply)+' · decimals '+esc(x.outputs.decimals)+' · largest allocation '+esc(x.outputs.concentration.largest_allocation_percent)+'% · valuation '+esc(x.outputs.valuation)+' · issuance '+esc(x.issuance)+'</small></article>').join("")||'<div class="knowledge-empty">No tokenomics scenarios.</div>';
 const disclosures=await ownerRequest("/api/owner/token-readiness/disclosures?limit=100");
 $("token-disclosure-list").innerHTML=(disclosures.disclosures||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.title)+' · '+esc(x.status)+'</strong><span>'+esc(x.disclosure_id)+' · '+esc(x.proposal_id)+' · v'+esc(x.version)+'</span><small>Audience '+esc(x.audience)+' · risk '+esc((x.risk_flags||[]).join(", ")||"none detected")+' · reviewer '+esc(x.reviewer_id||"pending")+' · publication '+esc(x.publication)+' · launch '+esc(x.launch_eligibility)+'</small></article>').join("")||'<div class="knowledge-empty">No disclosure drafts.</div>';
}

$("token-disclosures-refresh")?.addEventListener("click",async()=>{
 const b=$("token-disclosures-refresh");b.disabled=true;
 try{await refreshTokenReadiness();}catch(e){$("token-disclosure-status").textContent="Disclosure queue unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-disclosure-create")?.addEventListener("click",async()=>{
 const b=$("token-disclosure-create");b.disabled=true;
 try{
  const payload={proposal_id:$("token-disclosure-proposal").value.trim(),revision:Number($("token-disclosure-revision").value),
   title:$("token-disclosure-title").value.trim(),audience:$("token-disclosure-audience").value.trim(),
   channel_hypothesis:$("token-disclosure-channel").value.trim(),body:$("token-disclosure-body").value.trim(),
   source_digests:JSON.parse($("token-disclosure-sources").value),conflict_statement:$("token-disclosure-conflicts").value.trim(),
   claims:JSON.parse($("token-disclosure-claims").value)};
  const result=await ownerRequest("/api/owner/token-readiness/disclosures",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("token-disclosure-review-id").value=result.disclosure_id;
  $("token-disclosure-status").textContent="Draft "+result.disclosure_id+" queued · risk flags "+(result.risk_flags.join(", ")||"none detected")+" · publication DISABLED.";
  await refreshTokenReadiness();
 }catch(e){$("token-disclosure-status").textContent="Disclosure draft rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-disclosure-review")?.addEventListener("click",async()=>{
 const b=$("token-disclosure-review");b.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/token-readiness/disclosures/reviews",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({disclosure_id:$("token-disclosure-review-id").value.trim(),decision:$("token-disclosure-decision").value,
    rationale:$("token-disclosure-rationale").value.trim()})});
  $("token-disclosure-status").textContent="Human review recorded · "+result.decision+" · scope "+result.approval_scope+" · publication DISABLED.";
  await refreshTokenReadiness();
 }catch(e){$("token-disclosure-status").textContent="Disclosure review rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-participation-refresh")?.addEventListener("click",async()=>{
 const b=$("token-participation-refresh");b.disabled=true;
 try{await refreshTokenReadiness();}catch(e){$("token-readiness-status").textContent="Participation inventory unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-reviews-refresh")?.addEventListener("click",async()=>{
 const b=$("token-reviews-refresh");b.disabled=true;
 try{await refreshTokenReadiness();}catch(e){$("token-readiness-status").textContent="Token review inventory unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-readiness-refresh")?.addEventListener("click",async()=>{
 const b=$("token-readiness-refresh");b.disabled=true;
 try{await refreshTokenReadiness();}catch(e){$("token-readiness-status").textContent="Token readiness unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-charter-create")?.addEventListener("click",async()=>{
 const b=$("token-charter-create");b.disabled=true;
 try{
  const payload={name:$("token-charter-name").value.trim(),symbol:$("token-charter-symbol").value.trim(),purpose:$("token-charter-purpose").value.trim(),token_necessity:$("token-charter-necessity").value.trim(),alternatives:JSON.parse($("token-charter-alternatives").value),issuer_hypothesis:$("token-charter-issuer").value.trim(),jurisdiction_hypotheses:JSON.parse($("token-charter-jurisdictions").value),rights_summary:$("token-charter-rights").value.trim(),distribution_model:$("token-charter-distribution").value};
  const result=await ownerRequest("/api/owner/token-readiness/proposals",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("token-charter-decision-id").value=result.proposal_id;
  $("token-readiness-status").textContent="Research charter "+result.proposal_id+" recorded · RESEARCH_ONLY. Issuance, wallets and publication remain DISABLED.";
  await refreshTokenReadiness();
 }catch(e){$("token-readiness-status").textContent="Token charter rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-spec-record")?.addEventListener("click",async()=>{
 const b=$("token-spec-record");b.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/token-readiness/contract-specs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
   proposal_id:$("token-spec-proposal-id").value.trim(),spec_version:Number($("token-spec-version").value),
   chain_family:$("token-spec-chain").value,token_standard:$("token-spec-standard").value,
   upgradeability_model:$("token-spec-upgrade").value.trim(),privileged_roles:JSON.parse($("token-spec-roles").value),
   supply_cap_rule:$("token-spec-cap").value.trim(),vesting_rule:$("token-spec-vesting").value.trim(),
   emergency_controls:$("token-spec-emergency").value.trim(),recovery_model:$("token-spec-recovery").value.trim(),
   threats:JSON.parse($("token-spec-threats").value),invariants:JSON.parse($("token-spec-invariants").value),
   source_spec_sha256:$("token-spec-source").value.trim(),invariant_test_plan_sha256:$("token-spec-test-plan").value.trim()})});
  $("token-spec-status").textContent="Specification "+result.spec_id+" recorded · NOT_COMPILED · deployment and signing DISABLED.";
  await refreshTokenReadiness();
 }catch(e){$("token-spec-status").textContent="Contract specification rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("tokenomics-create")?.addEventListener("click",async()=>{
 const b=$("tokenomics-create");b.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/token-readiness/tokenomics-scenarios",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
   proposal_id:$("tokenomics-proposal-id").value.trim(),scenario_name:$("tokenomics-name").value.trim(),
   max_supply:$("tokenomics-supply").value.trim(),decimals:Number($("tokenomics-decimals").value),
   allocation_percentages:JSON.parse($("tokenomics-allocations").value),
   vesting_schedule:JSON.parse($("tokenomics-vesting").value)})});
  $("tokenomics-status").textContent="Scenario "+result.scenario_id+" recorded · SIMULATION_ONLY_NOT_AWARD · valuation NOT_COMPUTED · issuance DISABLED.";
  await refreshTokenReadiness();
 }catch(e){$("tokenomics-status").textContent="Tokenomics scenario rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-issuer-record")?.addEventListener("click",async()=>{
 const b=$("token-issuer-record");b.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/token-readiness/issuer-dossiers",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
   proposal_id:$("token-issuer-proposal-id").value.trim(),issuer_type:$("token-issuer-type").value,
   accountable_party_ref:$("token-issuer-party").value.trim(),jurisdiction_code:$("token-issuer-jurisdiction").value.trim(),
   governance_model:$("token-issuer-governance").value.trim(),liability_scope:$("token-issuer-liability").value.trim(),
   legal_entity_evidence_sha256:$("token-issuer-legal-digest").value.trim()||null,
   beneficial_ownership_evidence_sha256:$("token-issuer-beneficial-digest").value.trim()||null,
   governance_evidence_sha256:$("token-issuer-governance-digest").value.trim()||null})});
  $("token-issuer-status").textContent="Issuer dossier "+result.issuer_dossier_id+" recorded · UNVERIFIED · launch BLOCKED.";
  await refreshTokenReadiness();
 }catch(e){$("token-issuer-status").textContent="Issuer dossier rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-legal-record")?.addEventListener("click",async()=>{
 const b=$("token-legal-record");b.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/token-readiness/legal-dossiers",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
   proposal_id:$("token-legal-proposal-id").value.trim(),jurisdiction_code:$("token-legal-jurisdiction").value.trim(),
   rights_and_functions:$("token-legal-rights").value.trim(),distribution_assumption:$("token-legal-distribution").value.trim(),
   classification_hypothesis:$("token-legal-classification").value.trim(),legal_topics:JSON.parse($("token-legal-topics").value),
   review_scope:$("token-legal-scope").value.trim(),source_evidence_sha256:$("token-legal-source").value.trim(),
   as_of_date:$("token-legal-date").value,counsel_identity_ref:$("token-legal-counsel").value.trim()||null,
   counsel_memo_sha256:$("token-legal-memo").value.trim()||null})});
  $("token-legal-status").textContent="Dossier "+result.dossier_id+" recorded · legal conclusion UNASSESSED · launch BLOCKED.";
  await refreshTokenReadiness();
 }catch(e){$("token-legal-status").textContent="Legal dossier rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("token-charter-decide")?.addEventListener("click",async()=>{
 const b=$("token-charter-decide");b.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/token-readiness/decisions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({proposal_id:$("token-charter-decision-id").value.trim(),decision:$("token-charter-decision").value,rationale:$("token-charter-rationale").value.trim(),evidence_ref:$("token-charter-evidence").value.trim()})});
  $("token-readiness-status").textContent="Founder decision recorded: "+result.decision+" · financial rights NONE · issuance DISABLED.";
  await refreshTokenReadiness();
 }catch(e){$("token-readiness-status").textContent="Token decision rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshFinancialOperationsOverview(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/finance/operations?limit=100");
 await refreshTreasuryCompartments();
 await refreshTaxObligations();
 await refreshFinancialRecovery();
 const orders=result.orders||[],documents=result.documents||[],settlements=result.settlement_totals||[];
 $("finance-journal-integrity").textContent=result.accounting_verification?.ok?"PASS · structural":"REVIEW";
 $("finance-open-orders").textContent=orders.filter(x=>x.status==="PENDING_PAYMENT").length;
 $("finance-settlement-count").textContent=settlements.reduce((n,x)=>n+Number(x.count||0),0);
 $("finance-document-count").textContent=documents.length;
 $("finance-operations-status").textContent="Read-only snapshot · cash "+result.actual_cash_position+" · bank "+result.bank_authenticity+" · revenue recognition "+result.revenue_recognition+" · tax/VAT "+result.tax_vat+" · distributable profit "+result.distributable_profit;
 $("finance-settlement-overview").innerHTML=settlements.map(x=>'<article class="knowledge-row"><strong>'+esc(x.currency)+' · '+esc(x.count)+' settlement records</strong><span>Gross '+esc(x.gross_minor)+' · fee '+esc(x.fee_minor)+' · net '+esc(x.net_minor)+' minor units</span><small>Recorded evidence totals only · not bank verified · not revenue recognition · not distributable profit</small></article>').join("")||'<div class="knowledge-empty">No settlement evidence totals recorded.</div>';
}
$("finance-operations-refresh")?.addEventListener("click",async()=>{
 const b=$("finance-operations-refresh");b.disabled=true;
 try{await refreshFinancialOperationsOverview();}
 catch(e){$("finance-operations-status").textContent="Financial overview unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshAccountingDocuments(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/finance/documents");
 $("accounting-document-list").innerHTML=(result.documents||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.document_type)+' · '+esc(x.status)+'</strong><span>'+esc(x.currency)+' '+esc(x.source_stated_gross_minor)+' minor units</span><small>'+esc(x.document_id)+' · '+esc(x.document_reference)+' · tax '+esc(x.tax_treatment)+' · journal '+esc(x.journal_posted)+' · '+esc((x.payment_evidence||[]).length)+' payment evidence records · bank verified NO</small></article>').join("")||'<div class="knowledge-empty">No invoice or expense evidence recorded.</div>';
}
async function refreshAccountingChartTemplates(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/finance/chart-templates");
 $("accounting-chart-list").innerHTML=(result.templates||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.template_name)+' · v'+esc(x.version)+'</strong><span>'+esc(x.status)+'</span><small>'+esc(x.template_id)+' · '+esc(x.accounts.length)+' account templates · accounts seeded '+esc(x.accounts_seeded)+'</small></article>').join("")||'<div class="knowledge-empty">No chart templates recorded.</div>';
}
async function refreshPeriodClosePackages(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/finance/period-close");
 $("accounting-close-list").innerHTML=(result.packages||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.period)+' · v'+esc(x.version)+' · '+esc(x.status)+'</strong><span>'+esc(x.package_id)+'</span><small>SHA-256 '+esc(x.snapshot_sha256)+' · reviewer '+esc(x.reviewed_by||"pending")+'</small></article>').join("")||'<div class="knowledge-empty">No period-close packages recorded.</div>';
}
$("accounting-period-close-refresh")?.addEventListener("click",async()=>{
 const b=$("accounting-period-close-refresh");b.disabled=true;
 try{await refreshPeriodClosePackages();}catch(e){$("accounting-close-status").textContent="Period close inventory unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-close-prepare")?.addEventListener("click",async()=>{
 const b=$("accounting-close-prepare");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/period-close",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({period:$("accounting-close-period").value.trim(),source_evidence_ref:$("accounting-close-source").value.trim()})});
  $("accounting-close-package-id").value=r.package_id;
  $("accounting-close-status").textContent="Snapshot "+r.package_id+" prepared · critical exceptions "+r.critical_exceptions.length+" · warnings "+r.warnings.length+" · close not authorized.";
  await refreshPeriodClosePackages();
 }catch(e){$("accounting-close-status").textContent="Period close preparation rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-close-approve")?.addEventListener("click",async()=>{
 const b=$("accounting-close-approve");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/period-close/approve",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({package_id:$("accounting-close-package-id").value.trim(),approval_evidence_ref:$("accounting-close-approval").value.trim()})});
  $("accounting-close-status").textContent="Period "+r.period+" is "+r.status+"; lock "+r.period_lock+".";
  await refreshPeriodClosePackages();await refreshAccountingControls();
 }catch(e){$("accounting-close-status").textContent="Period close approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshAccountingControls(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/finance/accounting-controls");
 $("accounting-opening-list").innerHTML=(result.opening_balances||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.effective_date)+' · '+esc(x.currency)+' · '+esc(x.status)+'</strong><span>'+esc(x.opening_id)+'</span><small>'+esc(x.lines.length)+' lines · journal '+esc(x.journal_id||"not posted")+' · reviewer '+esc(x.reviewed_by||"pending")+' · evidence '+esc(x.source_sha256)+'</small></article>').join("")||'<div class="knowledge-empty">No opening-balance records.</div>';
 $("accounting-period-list").innerHTML=(result.periods||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.period)+' · '+esc(x.status)+'</strong><small>'+esc(x.evidence_ref)+' · '+esc(x.updated_at)+'</small></article>').join("")||'<div class="knowledge-empty">No explicit period locks.</div>';
 await refreshPeriodClosePackages();
}
$("accounting-controls-refresh")?.addEventListener("click",async()=>{
 const b=$("accounting-controls-refresh");b.disabled=true;
 try{await refreshAccountingControls();}catch(e){$("accounting-controls-status").textContent="Accounting controls unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-chart-apply")?.addEventListener("click",async()=>{
 const b=$("accounting-chart-apply");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/accounting-controls/chart-apply",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({template_id:$("accounting-chart-apply-id").value.trim(),evidence_ref:$("accounting-chart-apply-evidence").value.trim()})});
  $("accounting-controls-status").textContent="Chart "+r.template_id+" · "+r.status+" · "+r.account_count+" account definitions; no balances created.";
  $("accounting-chart-apply-id").value=r.template_id;
  await refreshAccountingChartTemplates();await refreshAccountingControls();
 }catch(e){$("accounting-controls-status").textContent="Chart application rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-opening-create")?.addEventListener("click",async()=>{
 const b=$("accounting-opening-create");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/accounting-controls/opening-balances",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({policy_id:$("accounting-opening-policy").value.trim(),template_id:$("accounting-opening-template").value.trim(),
    effective_date:$("accounting-opening-date").value,currency:$("accounting-opening-currency").value.trim(),
    lines:JSON.parse($("accounting-opening-lines").value),source_evidence_ref:$("accounting-opening-source").value.trim(),
    source_sha256:$("accounting-opening-sha").value.trim(),idempotency_key:$("accounting-opening-idempotency").value.trim()})});
  $("accounting-controls-status").textContent="Opening balance "+r.opening_id+" recorded as "+r.status+". It must be independently reviewed before FGT posting.";
  $("accounting-opening-approve-id").value=r.opening_id;
  await refreshAccountingControls();
 }catch(e){$("accounting-controls-status").textContent="Opening-balance draft rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-opening-approve")?.addEventListener("click",async()=>{
 const b=$("accounting-opening-approve");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/accounting-controls/opening-balances/approve",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({opening_id:$("accounting-opening-approve-id").value.trim(),approval_evidence_ref:$("accounting-opening-approve-evidence").value.trim()})});
  $("accounting-controls-status").textContent="Opening "+r.opening_id+" · "+r.status+" · journal "+r.journal_id+" · bank authenticity not claimed.";
  await refreshAccountingControls();
 }catch(e){$("accounting-controls-status").textContent="Opening-balance approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-period-save")?.addEventListener("click",async()=>{
 const b=$("accounting-period-save");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/accounting-controls/period-locks",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({period:$("accounting-period").value.trim(),closed:$("accounting-period-action").value==="true",
    evidence_ref:$("accounting-period-evidence").value.trim()})});
  $("accounting-controls-status").textContent="Accounting period "+r.period+" recorded as "+r.status+".";
  await refreshAccountingControls();
 }catch(e){$("accounting-controls-status").textContent="Period control rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshAccountingPolicies(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/finance/accounting-policies");
 await refreshAccountingChartTemplates();
 await refreshAccountingDocuments();
 await refreshAccountingControls();
 await refreshFinancialOperationsOverview();
 $("accounting-policy-list").innerHTML=(result.policies||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.entity_key)+' · v'+esc(x.version)+'</strong><span>'+esc(x.status)+'</span><small>'+esc(x.jurisdiction_code)+' · '+esc(x.functional_currency)+' · '+esc(x.accounting_basis)+' · tax UNASSESSED · statutory NOT CERTIFIED</small></article>').join("")||'<div class="knowledge-empty">No accounting policies recorded.</div>';
}
$("owner-accounting-policy-refresh")?.addEventListener("click",async()=>{
 const b=$("owner-accounting-policy-refresh");b.disabled=true;
 try{await refreshAccountingPolicies();}catch(e){$("accounting-policy-status").textContent="Accounting policy inventory unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshContributionEconomy(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/economy/contributions?limit_agents=100&events_per_agent=1000");
 await refreshEconomyPolicies();
 const totals=result.totals||{};
 $("contribution-agents").textContent=totals.agents_included??"—";
 $("contribution-assessments").textContent=totals.assessments??"—";
 $("contribution-independent").textContent=totals.independent_assessments??"—";
 $("contribution-void").textContent=totals.void_assessments??"—";
 $("contribution-points").textContent=totals.non_financial_points??"—";
 $("owner-contribution-list").innerHTML=(result.agents||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.agent_id)+'</strong><span>'+esc(x.independently_assessed_count)+' independent · '+esc(x.void_count)+' void</span><small>'+esc(x.non_financial_points)+' non-financial points · sample '+esc(x.sample_size_total)+' · scalar reputation '+esc(x.reputation_scalar)+'</small></article>').join("")||'<div class="knowledge-empty">No merit assessments in the canonical ledger.</div>';
 $("owner-contribution-status").textContent="Read-only EventLedger projection · "+result.as_of+" · permissions and financial entitlements unchanged.";
}
async function refreshEconomyPolicies(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/economy/policies?limit=100");
 $("economy-policy-list").innerHTML=(result.policies||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.policy_name)+' v'+esc(x.version)+'</strong><span>'+esc(x.status)+'</span><small>'+esc(x.policy_id)+' · max share '+esc(x.max_agent_share_percent)+'% · min assessments '+esc(x.min_assessments)+' · non-financial only</small></article>').join("")||'<div class="knowledge-empty">No versioned policies.</div>';
}
async function refreshContributionGovernance(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/economy/governance");
 $("owner-contribution-governance").innerHTML=(result.bodies||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.body.name)+'</strong><span>'+esc(x.body.body_type)+' · '+(x.body.active?"ACTIVE":"INACTIVE")+'</span><small>'+esc(x.body.body_id)+' · '+esc(x.seats.length)+' seats · FGT reserved authority</small></article>').join("")||'<div class="knowledge-empty">No governance bodies configured.</div>';
}
$("owner-contribution-governance-refresh")?.addEventListener("click",async()=>{
 const b=$("owner-contribution-governance-refresh");b.disabled=true;
 try{await refreshContributionGovernance();}catch(e){$("owner-contribution-status").textContent="Governance inventory unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshContributionIntegrity(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/economy/integrity?events_per_agent=1000");
 $("owner-contribution-integrity").innerHTML=(result.flags||[]).map(x=>'<article class="knowledge-row"><strong>'+esc(x.kind)+' · '+esc(x.severity||"REVIEW")+'</strong><span>'+esc((x.agents||[]).join(" · "))+'</span><small>'+esc((x.event_ids||[]).join(" · ")||"Review signal only")+'</small></article>').join("")||'<div class="knowledge-empty">No automated integrity signals. This is not proof of absence of collusion.</div>';
 $("owner-contribution-status").textContent="Integrity signals are triage prompts only. No sanctions, score changes or permissions were changed.";
}
$("owner-contribution-integrity-refresh")?.addEventListener("click",async()=>{
 const b=$("owner-contribution-integrity-refresh");b.disabled=true;
 try{await refreshContributionIntegrity();}catch(e){$("owner-contribution-status").textContent="Integrity analysis unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-document-create")?.addEventListener("click",async()=>{
 const b=$("accounting-document-create");b.disabled=true;
 try{const type=$("accounting-document-type").value;
  const r=await ownerRequest("/api/owner/finance/documents",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({entity_key:"WI_OPERATING",document_type:type,
    counterparty_ref_hash:$("accounting-document-counterparty").value.trim(),
    document_reference:$("accounting-document-reference").value.trim(),
    document_date:$("accounting-document-date").value,
    due_date:$("accounting-document-due-date").value||null,
    currency:$("accounting-document-currency").value.trim(),
    source_stated_gross_minor:Number($("accounting-document-gross").value),
    source_stated_tax_minor:$("accounting-document-tax").value===""?null:Number($("accounting-document-tax").value),
    expense_category:type==="EXPENSE_RECEIPT"?$("accounting-document-category").value:null,
    source_evidence_ref:$("accounting-document-evidence").value.trim(),
    source_document_sha256:$("accounting-document-digest").value.trim()})});
  $("accounting-document-id").value=r.document_id;$("accounting-document-status").textContent="Document "+r.document_id+" recorded. Tax/accounting UNASSESSED; journal and payment disabled.";
  await refreshAccountingDocuments();
 }catch(e){$("accounting-document-status").textContent="Document evidence rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-payment-record")?.addEventListener("click",async()=>{
 const b=$("accounting-payment-record");b.disabled=true;
 try{
  const r=await ownerRequest("/api/owner/finance/documents/payment-evidence",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({document_id:$("accounting-payment-document-id").value.trim(),
    payment_direction:$("accounting-payment-direction").value,payment_date:$("accounting-payment-date").value,
    currency:$("accounting-payment-currency").value.trim(),amount_minor:Number($("accounting-payment-amount").value),
    source_evidence_ref:$("accounting-payment-source").value.trim(),
    source_document_sha256:$("accounting-payment-digest").value.trim(),
    idempotency_key:$("accounting-payment-idempotency").value.trim()})});
  $("accounting-payment-status").textContent="Evidence "+r.payment_evidence_id+" recorded as "+r.status+"; bank verified NO; no cash movement or journal.";
  await refreshAccountingDocuments();
 }catch(e){$("accounting-payment-status").textContent="Payment evidence rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-document-approve")?.addEventListener("click",async()=>{
 const b=$("accounting-document-approve");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/finance/documents/approve",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({document_id:$("accounting-document-id").value.trim(),approval_evidence_ref:$("accounting-document-approval").value.trim()})});
  $("accounting-document-status").textContent="Document "+r.document_id+" approved for bookkeeping evidence only; no journal or payment.";
  await refreshAccountingDocuments();
 }catch(e){$("accounting-document-status").textContent="Document approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-chart-create")?.addEventListener("click",async()=>{
 const b=$("accounting-chart-create");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/finance/chart-templates",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({policy_id:$("accounting-chart-policy").value.trim(),template_name:$("accounting-chart-name").value.trim(),
   version:Number($("accounting-chart-version").value),accounts:JSON.parse($("accounting-chart-accounts").value),
   source_evidence_ref:$("accounting-chart-source").value.trim()})});
  $("accounting-chart-id").value=r.template_id;$("accounting-policy-status").textContent="Chart "+r.template_id+" recorded as "+r.status+"; no accounts seeded.";
  await refreshAccountingChartTemplates();
 }catch(e){$("accounting-policy-status").textContent="Chart template rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-chart-approve")?.addEventListener("click",async()=>{
 const b=$("accounting-chart-approve");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/finance/chart-templates/approve",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({template_id:$("accounting-chart-id").value.trim(),approval_evidence_ref:$("accounting-chart-approval").value.trim()})});
  $("accounting-policy-status").textContent="Chart "+r.template_id+" approved as "+r.status+"; no accounts seeded and no opening balances.";
  await refreshAccountingChartTemplates();
 }catch(e){$("accounting-policy-status").textContent="Chart approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-policy-create")?.addEventListener("click",async()=>{
 const b=$("accounting-policy-create");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/finance/accounting-policies",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({entity_key:$("accounting-entity-key").value,version:Number($("accounting-policy-version").value),
   legal_entity_evidence_ref:$("accounting-legal-evidence").value.trim(),jurisdiction_code:$("accounting-jurisdiction").value.trim(),
   fiscal_year_start:$("accounting-fiscal-year").value.trim(),accounting_basis:$("accounting-basis").value,
   functional_currency:$("accounting-functional-currency").value.trim(),reporting_currency:$("accounting-reporting-currency").value.trim(),
   accountant_review_ref:$("accounting-accountant-review").value.trim()||null,
   tax_adviser_review_ref:$("accounting-tax-review").value.trim()||null})});
  $("accounting-policy-id").value=r.policy_id;$("accounting-policy-status").textContent="Policy "+r.policy_id+" recorded as "+r.status+"; tax UNASSESSED and posting disabled.";
  await refreshAccountingPolicies();
 }catch(e){$("accounting-policy-status").textContent="Accounting policy rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("accounting-policy-approve")?.addEventListener("click",async()=>{
 const b=$("accounting-policy-approve");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/finance/accounting-policies/approve",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({policy_id:$("accounting-policy-id").value.trim(),approval_evidence_ref:$("accounting-policy-approval").value.trim()})});
  $("accounting-policy-status").textContent="Policy "+r.policy_id+" is "+r.status+"; statutory accounting NOT CERTIFIED and posting disabled.";
  await refreshAccountingPolicies();
 }catch(e){$("accounting-policy-status").textContent="Accounting policy approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("economy-policy-create")?.addEventListener("click",async()=>{
 const b=$("economy-policy-create");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/economy/policies",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({policy_name:$("economy-policy-name").value.trim(),version:Number($("economy-policy-version").value),
   max_agent_share_percent:Number($("economy-policy-share").value),min_assessments:Number($("economy-policy-min-assessments").value),
   minimum_sample_size:Number($("economy-policy-min-sample").value),policy_evidence_ref:$("economy-policy-evidence").value.trim(),
   supersedes_policy_id:$("economy-policy-supersedes").value.trim()||null})});
  $("economy-policy-id").value=r.policy_id;$("owner-contribution-status").textContent="Policy "+r.policy_id+" recorded as DRAFT; no reward authority.";
  await refreshEconomyPolicies();
 }catch(e){$("owner-contribution-status").textContent="Policy draft rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("economy-policy-approve")?.addEventListener("click",async()=>{
 const b=$("economy-policy-approve");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/economy/policies/approve",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({policy_id:$("economy-policy-id").value.trim(),approval_evidence_ref:$("economy-policy-approval").value.trim()})});
  $("owner-contribution-status").textContent="Policy "+r.policy_id+" approved for simulation only; awards remain disabled.";
  await refreshEconomyPolicies();
 }catch(e){$("owner-contribution-status").textContent="Policy approval rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("economy-policy-simulate")?.addEventListener("click",async()=>{
 const b=$("economy-policy-simulate");b.disabled=true;
 try{const r=await ownerRequest("/api/owner/economy/reward-simulation/policy",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({policy_id:$("economy-policy-id").value.trim(),recognition_slots:Number($("economy-policy-simulation-slots").value)})});
  $("contribution-simulation-results").innerHTML=Object.entries(r.scenarios||{}).map(([name,x])=>'<article class="knowledge-row"><strong>'+esc(name)+'</strong><span>'+esc(x.total_slots)+' slots · top '+esc(x.top_share_percent)+'%</span><small>Gini '+esc(x.gini)+'</small></article>').join("")||'<div class="knowledge-empty">No eligible agents.</div>';
  $("owner-contribution-status").textContent="Policy "+r.policy_id+" v"+r.policy_version+" · SIMULATION_ONLY_NOT_AWARD.";
 }catch(e){$("owner-contribution-status").textContent="Policy simulation rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("contribution-simulate")?.addEventListener("click",async()=>{
 const b=$("contribution-simulate");b.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/economy/reward-simulation",{method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({recognition_slots:Number($("contribution-recognition-slots").value),
    max_agent_share_percent:Number($("contribution-max-share").value)})});
  $("contribution-simulation-results").innerHTML=Object.entries(result.scenarios||{}).map(([name,scenario])=>'<article class="knowledge-row"><strong>'+esc(name)+'</strong><span>'+esc(scenario.total_slots)+' recognition slots · top '+esc(scenario.top_share_percent)+'%</span><small>Gini '+esc(scenario.gini)+' · '+scenario.allocations.map(x=>esc(x.agent_id)+': '+esc(x.recognition_slots)).join(' · ')+'</small></article>').join("")||'<div class="knowledge-empty">No eligible merit assessments.</div>';
  $("owner-contribution-status").textContent="SIMULATION_ONLY_NOT_AWARD · no balances, tokens, cash, career events or permissions were created.";
 }catch(e){$("owner-contribution-status").textContent="Reward simulation rejected · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
$("owner-contribution-refresh")?.addEventListener("click",async()=>{
 const b=$("owner-contribution-refresh");b.disabled=true;
 try{await refreshContributionEconomy();}catch(e){$("owner-contribution-status").textContent="Contribution projection unavailable · "+e.message;}
 finally{b.disabled=!ownerToken;}
});
async function refreshAcademy(){
 if(!ownerToken)return;
 const paths=["/api/owner/academy/summary","/api/owner/academy/curricula",
  "/api/owner/academy/enrollments","/api/owner/academy/assessments",
  "/api/owner/academy/certifications","/api/owner/academy/mentorships",
  "/api/owner/academy/promotions","/api/owner/academy/succession-roles"];
 const [summary,curricula,enrollments,assessments,certifications,mentorships,promotions,succession]=
  await Promise.all(paths.map(path=>safeOwnerRequest(path)));
 const metrics=[["curricula","owner-academy-curricula-count"],["enrollments","owner-academy-enrollments-count"],
  ["assessments","owner-academy-assessments-count"],["certificates","owner-academy-certificates-count"],
  ["active_mentorships","owner-academy-mentorships-count"],["pending_promotions","owner-academy-promotions-count"]];
 metrics.forEach(([key,id])=>$(id).textContent=summary.data?.[key]??"—");
 const render=(id,response,mapper,empty)=>{
  const root=$(id);
  if(!response.data){root.textContent=response.error?.message||"Unavailable";return;}
  root.innerHTML=response.data.length?response.data.map(mapper).join(""):'<div class="knowledge-empty">'+esc(empty)+'</div>';
 };
 render("owner-academy-curricula",curricula,x=>'<article class="knowledge-row"><strong>'+esc(x.title)+'</strong><span>'+esc(x.curriculum_id)+' · v'+esc(x.version)+'</span><small>'+esc(x.department)+' · SHA-256 '+esc(String(x.definition_hash||"").slice(0,16))+'…</small></article>',"No curricula registered.");
 render("owner-academy-enrollments",enrollments,x=>'<article class="knowledge-row"><strong>'+esc(x.agent_id)+' · '+esc(x.curriculum_id)+'</strong><span>'+esc(x.state)+'</span><small>'+esc(x.enrollment_id)+' · v'+esc(x.curriculum_version)+'</small></article>',"No enrollments.");
 render("owner-academy-assessments",assessments,x=>'<article class="knowledge-row academy-action-row"><strong>'+esc(x.agent_id)+' · '+esc(x.skill_id)+'</strong><span>'+esc(x.state)+' · '+Math.round(Number(x.score)*100)+'%</span><small>Assessor '+esc(x.assessor_id)+' · '+esc(x.sample_size)+' verified evidence samples</small>'+(x.state==="PASSED"?'<div class="academy-action-form"><input data-cert-id placeholder="Certificate record ID"><input data-cert-approval placeholder="FGT approval reference"><button type="button" data-issue-certificate="'+esc(x.assessment_id)+'">Issue certificate</button></div>':'')+'</article>',"No assessments.");

 render("owner-academy-certifications",certifications,x=>'<article class="knowledge-row academy-action-row"><strong>'+esc(x.agent_id)+' · '+esc(x.certification_id)+'</strong><span>'+esc(x.state)+' · '+esc(x.level)+'</span><small>'+esc(x.certificate_record_id)+' · expires '+esc(x.expires_at)+'</small>'+(x.state==="ISSUED"?'<div class="academy-action-form"><input data-cert-revoke-reason placeholder="Revocation reason reference"><button type="button" data-revoke-certificate="'+esc(x.certificate_record_id)+'">Revoke certificate</button></div>':'')+'</article>',"No certificates.");
 render("owner-academy-mentorships",mentorships,x=>'<article class="knowledge-row"><strong>'+esc(x.learner_id)+' ← '+esc(x.mentor_id)+'</strong><span>'+esc(x.state)+'</span><small>'+esc(x.department)+' · '+esc(x.mentor_evidence_ref)+'</small></article>',"No mentorships.");
 render("owner-academy-promotions",promotions,x=>'<article class="knowledge-row academy-action-row"><strong>'+esc(x.agent_id)+' · '+esc(x.proposed_state)+'</strong><span>'+esc(x.state)+'</span><small>'+esc(x.proposal_id)+' · '+esc(x.rationale)+'</small>'+(x.state==="PENDING_OWNER_REVIEW"?'<div class="academy-action-form"><input data-promotion-reason placeholder="FGT decision reason reference"><button type="button" data-promotion-review="APPROVE" data-proposal="'+esc(x.proposal_id)+'">Approve descriptive rank</button><button type="button" data-promotion-review="REJECT" data-proposal="'+esc(x.proposal_id)+'">Reject</button></div>':'')+'</article>',"No promotion proposals.");
 render("owner-academy-succession",succession,x=>'<article class="knowledge-row"><strong>'+esc(x.title||x.role_id)+'</strong><span>'+esc(x.criticality||"UNRATED")+'</span><small>'+esc(x.department)+' · incumbent '+esc(x.incumbent_agent_id)+'</small></article>',"No succession roles.");
 $("owner-academy-assessments").querySelectorAll("[data-issue-certificate]").forEach(button=>button.addEventListener("click",async()=>{
  const row=button.closest(".academy-action-row"),certificate_record_id=row.querySelector("[data-cert-id]").value.trim(),
   approval_ref=row.querySelector("[data-cert-approval]").value.trim();
  if(!certificate_record_id||!approval_ref){$("owner-academy-status").textContent="Certificate ID and FGT approval reference are required.";return;}
  button.disabled=true;
  try{await ownerRequest("/api/owner/academy/certificates/issue",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({certificate_record_id,assessment_id:button.dataset.issueCertificate,approval_ref})});await refreshAcademy();}
  catch(error){button.disabled=false;$("owner-academy-status").textContent="Certificate not issued · "+error.message;}
 }));
 $("owner-academy-certifications").querySelectorAll("[data-revoke-certificate]").forEach(button=>button.addEventListener("click",async()=>{
  const row=button.closest(".academy-action-row"),reason_ref=row.querySelector("[data-cert-revoke-reason]").value.trim();
  if(!reason_ref){$("owner-academy-status").textContent="Revocation reason reference required.";return;}
  button.disabled=true;
  try{await ownerRequest("/api/owner/academy/certificates/revoke",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({certificate_record_id:button.dataset.revokeCertificate,reason_ref})});await refreshAcademy();}
  catch(error){button.disabled=false;$("owner-academy-status").textContent="Certificate not revoked · "+error.message;}
 }));
 $("owner-academy-promotions").querySelectorAll("[data-promotion-review]").forEach(button=>button.addEventListener("click",async()=>{
  const row=button.closest(".academy-action-row"),reason_ref=row.querySelector("[data-promotion-reason]").value.trim();
  if(!reason_ref){$("owner-academy-status").textContent="FGT decision reason reference required.";return;}
  button.disabled=true;
  try{await ownerRequest("/api/owner/academy/promotion/review",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({proposal_id:button.dataset.proposal,decision:button.dataset.promotionReview,reason_ref})});await refreshAcademy();}
  catch(error){button.disabled=false;$("owner-academy-status").textContent="Promotion review not recorded · "+error.message;}
 }));
 const errors=[summary,curricula,enrollments,assessments,certifications,mentorships,promotions,succession].filter(x=>x.error).length;
 $("owner-academy-status").textContent=errors?errors+" Academy projections unavailable; no missing values are inferred.":"Owner-authenticated · canonical records · no permission changes or automatic promotions.";
}
$("owner-academy-refresh")?.addEventListener("click",refreshAcademy);
$("academy-mentor-assign")?.addEventListener("click",async()=>{
 const payload={assignment_id:$("academy-mentor-assignment-id").value.trim(),
  learner_id:$("academy-mentor-learner").value.trim(),mentor_id:$("academy-mentor-agent").value.trim(),
  skill_id:$("academy-mentor-skill").value.trim(),department:$("academy-mentor-department").value.trim(),
  compartment:"PUBLIC",goal:$("academy-mentor-goal").value.trim()};
 try{await ownerRequest("/api/owner/academy/mentorship/assign",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("academy-mentor-action-status").textContent="Mentorship assignment recorded.";await refreshAcademy();}
 catch(error){$("academy-mentor-action-status").textContent="Mentorship not assigned · "+error.message;}
});
$("academy-role-create")?.addEventListener("click",async()=>{
 const payload={role_id:$("academy-role-id").value.trim(),title:$("academy-role-title").value.trim(),
  department:$("academy-role-department").value.trim(),incumbent_agent_id:$("academy-role-incumbent").value.trim(),
  criticality:$("academy-role-criticality").value.trim()};
 try{await ownerRequest("/api/owner/academy/succession/roles/create",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("academy-succession-action-status").textContent="Succession role created.";await refreshAcademy();}
 catch(error){$("academy-succession-action-status").textContent="Role not created · "+error.message;}
});
$("academy-role-add-candidate")?.addEventListener("click",async()=>{
 try{await ownerRequest("/api/owner/academy/succession/candidates/add",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({role_id:$("academy-role-id").value.trim(),candidate_agent_id:$("academy-role-candidate").value.trim()})});
  $("academy-succession-action-status").textContent="Candidate added; independent readiness assessment still required.";await refreshAcademy();}
 catch(error){$("academy-succession-action-status").textContent="Candidate not added · "+error.message;}
});
$("academy-role-appoint")?.addEventListener("click",async()=>{
 try{await ownerRequest("/api/owner/academy/succession/appoint",{method:"POST",headers:{"Content-Type":"application/json"},
  body:JSON.stringify({role_id:$("academy-role-id").value.trim(),candidate_agent_id:$("academy-role-candidate").value.trim(),
   approval_ref:$("academy-role-approval").value.trim()})});
  $("academy-succession-action-status").textContent="Successor ratified as an organizational role only.";await refreshAcademy();}
 catch(error){$("academy-succession-action-status").textContent="Successor not ratified · "+error.message;}
});

async function refreshJarvisExecutive(){
 if(!ownerToken)return;
 const paths=["/api/owner/jarvis/authority","/api/owner/executive/telemetry","/api/owner/executive/alerts",
  "/api/owner/executive/briefing","/api/owner/executive/notifications/policy"];
 const [authority,telemetry,alerts,briefing,notifications]=await Promise.all(paths.map(p=>safeOwnerRequest(p)));
 if(authority.data){
  $("owner-jarvis-authority").textContent=authority.data.mandate_status;
  $("owner-jarvis-scopes").textContent="Allowed: "+(authority.data.allowed_scopes||[]).join(" · ")+" · execution "+(authority.data.execution_capability?"enabled":"disabled");
 }else{$("owner-jarvis-authority").textContent="Unavailable";$("owner-jarvis-scopes").textContent=authority.error?.message||"Authority projection unavailable.";}
 if(telemetry.data){
  const sources=telemetry.data.sources||{};
  const rows=Object.entries(sources).map(([name,v])=>'<article><div><b>'+esc(name.replaceAll("_"," "))+'</b><span class="telemetry-state '+esc(String(v.status||"UNAVAILABLE").toLowerCase())+'">'+esc(v.status||"UNKNOWN")+'</span></div><small>'+esc(v.source||"No source")+' · observed '+esc(v.observed_at||"unknown")+' · expires '+esc(v.expires_at||"unknown")+'</small>'+(v.detail?'<p>'+esc(v.detail)+'</p>':'')+'</article>').join("");
  $("owner-jarvis-telemetry").innerHTML=rows||'<div class="knowledge-empty">No canonical telemetry sources are attached.</div>';
  $("owner-jarvis-telemetry-status").textContent=Object.keys(sources).length+" sources · "+telemetry.data.freshness_seconds+"s freshness window";
 }else{$("owner-jarvis-telemetry").textContent=telemetry.error?.message||"Telemetry unavailable.";$("owner-jarvis-telemetry-status").textContent="Unavailable";}
 if(alerts.data){
  const rows=alerts.data.alerts||[];
  $("owner-jarvis-alert-count").textContent=String(rows.filter(x=>["OPEN","ACKNOWLEDGED"].includes(x.status)).length);
  $("owner-jarvis-alert-status").textContent="Durable queue · external delivery disabled";
  $("owner-jarvis-alert-freshness").textContent=rows.length+" alerts · source evidence labelled";
  $("owner-jarvis-alerts").innerHTML=rows.length?rows.map(a=>'<article><div><b>'+esc(a.severity)+' · '+esc(a.title)+'</b><span>'+esc(a.status)+' · '+esc(a.evidence_status)+'</span></div><p>'+esc(a.summary)+'</p><small>'+esc(a.assigned_to)+' · '+esc(a.created_at)+'</small>'+(a.status==="OPEN"?'<button type="button" data-alert-ack="'+esc(a.alert_id)+'">Acknowledge</button>':'')+(a.status==="OPEN"&&a.assigned_to!=="JARVIS"?'<button type="button" data-alert-assign="'+esc(a.alert_id)+'">Assign to JARVIS</button>':'')+'</article>').join(""):'<div class="knowledge-empty">No open executive alerts.</div>';
  $("owner-jarvis-alerts").querySelectorAll("[data-alert-ack]").forEach(b=>b.addEventListener("click",async()=>{b.disabled=true;try{await ownerRequest("/api/owner/executive/alerts/acknowledge",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({alert_id:b.dataset.alertAck})});await refreshJarvisExecutive();}catch(e){b.disabled=false;$("owner-auth-status").textContent=e.message;}}));
  $("owner-jarvis-alerts").querySelectorAll("[data-alert-assign]").forEach(b=>b.addEventListener("click",async()=>{b.disabled=true;try{await ownerRequest("/api/owner/executive/alerts/assign",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({alert_id:b.dataset.alertAssign,assigned_to:"JARVIS"})});await refreshJarvisExecutive();}catch(e){b.disabled=false;$("owner-auth-status").textContent=e.message;}}));
 }else{$("owner-jarvis-alert-count").textContent="—";$("owner-jarvis-alert-status").textContent="Unavailable";$("owner-jarvis-alerts").textContent=alerts.error?.message||"Alert queue unavailable.";}
 if(briefing.data?.available){renderExecutiveBriefing(briefing.data.briefing);}
 else{$("owner-jarvis-briefing").textContent=briefing.error?.message||"No daily briefing has been generated.";$("owner-jarvis-approval-count").textContent="—";}
 if(notifications.data){
  $("owner-jarvis-notifications").textContent=notifications.data.external_delivery_enabled?"ENABLED":"DISABLED";
  $("owner-jarvis-notification-detail").textContent="No send adapter · "+Object.keys(notifications.data.channels||{}).length+" channels explicitly disabled.";
 }else{$("owner-jarvis-notifications").textContent="UNKNOWN";$("owner-jarvis-notification-detail").textContent=notifications.error?.message||"Policy unavailable.";}
}
$("owner-exec-refresh")?.addEventListener("click",async()=>{await refreshJarvisExecutive();});
$("owner-exec-generate-briefing")?.addEventListener("click",async()=>{
 const b=$("owner-exec-generate-briefing");b.disabled=true;
 try{const result=await ownerRequest("/api/owner/executive/briefing/generate",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});renderExecutiveBriefing(result);await refreshJarvisExecutive();}
 catch(error){$("owner-jarvis-briefing").textContent=error.message;}
 finally{b.disabled=false;}
});
$("owner-journal-load")?.addEventListener("click",async()=>{
 const id=$("owner-journal-docket").value.trim();if(!id){$("owner-jarvis-journal").textContent="Enter a docket ID.";return;}
 try{const result=await ownerRequest("/api/owner/governance/decisions/"+encodeURIComponent(id)+"/journal");
  $("owner-jarvis-journal").innerHTML='<div><b>'+esc(result.docket.title)+'</b><p>'+esc(result.docket.question)+'</p></div>'+
   (result.journal||[]).map(e=>'<article><div><b>'+esc(e.event_type)+'</b><span>'+esc(e.at)+'</span></div><pre>'+esc(JSON.stringify(e.payload,null,2))+'</pre></article>').join("")||
   '<div class="knowledge-empty">No supplemental journal entries recorded for this docket.</div>';
 }catch(error){$("owner-jarvis-journal").textContent=error.message;}
});

async function loadInstitutionalDocket(docketId){
 const result=await ownerRequest("/api/owner/governance/dockets/"+encodeURIComponent(docketId));
 const docket=result.docket||{};
 $("owner-governance-docket-id").value=docket.docket_id||docketId;
 $("owner-governance-docket-detail").innerHTML=
  '<article class="knowledge-row"><strong>'+esc(docket.title||docket.docket_id)+'</strong><span>'+esc(docket.status)+' · '+esc(docket.impact)+'</span><small>'+esc(docket.body_name||docket.body_id)+' · author '+esc(docket.author_id)+' · Owner ratification '+(docket.requires_owner?"REQUIRED":"NOT REQUIRED")+'</small><p>'+esc(docket.question||"")+'</p></article>'+
  '<article class="knowledge-row"><strong>Recorded attendance · '+esc(result.attendance.length)+'</strong><small>'+(result.attendance.length?result.attendance.map(x=>esc(x.agent_id)+" · "+esc(x.attended_at)).join(" · "):"No attendance events recorded")+'</small></article>'+
  (result.motions||[]).map(m=>'<article class="knowledge-row"><strong>Motion · '+esc(m.motion_id)+'</strong><span>'+esc(m.agent_id)+'</span><p>'+esc(m.text)+'</p><small>'+esc(m.votes.length)+' recorded votes · '+esc(m.amendments.length)+' amendments</small><div>'+(m.votes||[]).map(v=>'<span>'+esc(v.agent_id)+': '+esc(v.choice)+' · '+esc(v.created_at)+'</span>').join("<br>")+'</div></article>').join("")+
  '<article class="knowledge-row"><strong>Recusals · '+esc(result.recusals.length)+'</strong><small>'+(result.recusals.length?result.recusals.map(x=>esc(x.declared_by)+" · "+esc(x.reason_ref)).join(" · "):"No recusal events recorded")+'</small></article>'+
  '<article class="knowledge-row"><strong>Canonical resolution</strong><span>'+esc(result.resolution?.outcome||"NOT RESOLVED")+'</span><small>Owner decision: '+esc(result.resolution?.owner_decision||"PENDING / NOT REQUIRED")+' · journal entries '+esc(result.journal_entry_count)+'</small></article>'+
  '<div class="inspector-note"><span>i</span><p>Read-only projection from persisted governance records. It does not create attendance, vote, approve a decision or grant permissions.</p></div>';
}
async function refreshInstitutionalGovernanceDockets(){
 if(!ownerToken)return;
 const result=await ownerRequest("/api/owner/governance/dockets?limit=100");
 const target=$("owner-governance-dockets");
 target.innerHTML=(result.dockets||[]).map(d=>'<article class="knowledge-row"><strong>'+esc(d.title)+'</strong><span>'+esc(d.status)+' · '+esc(d.impact)+'</span><small>'+esc(d.body_name)+' · '+esc(d.attendance_count)+' attendance · '+esc(d.motion_count)+' motions · '+esc(d.vote_count)+' votes · '+esc(d.resolution_outcome||"NO RESOLUTION")+'</small><button type="button" data-governance-docket="'+esc(d.docket_id)+'">Inspect canonical record</button></article>').join("")||
  '<div class="knowledge-empty">No governance dockets are recorded. No meeting or attendance is inferred.</div>';
 target.querySelectorAll("[data-governance-docket]").forEach(button=>button.addEventListener("click",async()=>{
  try{await loadInstitutionalDocket(button.getAttribute("data-governance-docket"));}
  catch(error){$("owner-governance-docket-detail").textContent=error.message;}
 }));
 $("owner-governance-dockets-refresh").disabled=false;
 $("owner-governance-docket-load").disabled=false;
}
$("owner-governance-dockets-refresh")?.addEventListener("click",async()=>{
 const button=$("owner-governance-dockets-refresh");button.disabled=true;
 try{await refreshInstitutionalGovernanceDockets();}
 catch(error){$("owner-governance-dockets").textContent="Governance docket inventory unavailable · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("owner-governance-docket-load")?.addEventListener("click",async()=>{
 const id=$("owner-governance-docket-id").value.trim();
 if(!id){$("owner-governance-docket-detail").textContent="Enter a docket ID.";return;}
 try{await loadInstitutionalDocket(id);}
 catch(error){$("owner-governance-docket-detail").textContent=error.message;}
});

$("owner-governance-seat-appoint")?.addEventListener("click",async()=>{
 const button=$("owner-governance-seat-appoint");button.disabled=true;
 const payload={
  seat_id:$("owner-governance-seat-id").value.trim(),
  body_id:$("owner-governance-seat-body").value.trim(),
  agent_id:$("owner-governance-seat-agent").value.trim(),
  seat_type:$("owner-governance-seat-type").value,
  voting:$("owner-governance-seat-voting").value==="true",
  appointment_ref:$("owner-governance-seat-evidence").value.trim()
 };
 try{
  const result=await ownerRequest("/api/owner/governance/seats/appoint",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("owner-governance-action-status").textContent="FGT appointed seat "+result.seat_id+". The appointment is recorded in the governance ledger.";
  await refreshContributionGovernance();
 }catch(error){$("owner-governance-action-status").textContent="Seat appointment rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("owner-governance-seat-revoke")?.addEventListener("click",async()=>{
 const button=$("owner-governance-seat-revoke");button.disabled=true;
 const payload={seat_id:$("owner-governance-seat-revoke-id").value.trim(),
  reason_ref:$("owner-governance-seat-revoke-evidence").value.trim()};
 try{
  const result=await ownerRequest("/api/owner/governance/seats/revoke",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("owner-governance-action-status").textContent="FGT revoked seat "+result.seat_id+". Existing historical votes and appointments remain auditable.";
  await refreshContributionGovernance();
 }catch(error){$("owner-governance-action-status").textContent="Seat revocation rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("owner-governance-ratify")?.addEventListener("click",async()=>{
 const button=$("owner-governance-ratify");button.disabled=true;
 const payload={docket_id:$("owner-governance-ratify-docket").value.trim(),
  decision:$("owner-governance-ratify-decision").value,
  rationale_ref:$("owner-governance-ratify-evidence").value.trim()};
 try{
  const result=await ownerRequest("/api/owner/governance/resolutions/ratify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("owner-governance-action-status").textContent="FGT recorded "+result.decision+" for "+result.docket_id+". No runtime permission or external action is created.";
  await refreshInstitutionalGovernanceDockets();
  await loadInstitutionalDocket(payload.docket_id);
 }catch(error){$("owner-governance-action-status").textContent="Resolution decision rejected · "+error.message;}
 finally{button.disabled=!ownerToken;}
});

$("owner-connect")?.addEventListener("click",async()=>{
 const bootstrap=$("owner-token").value.trim();
 if(!bootstrap){$("owner-auth-status").textContent="Enter the local bootstrap credential.";return;}
 $("owner-connect").disabled=true;
 try{
  const response=await fetch("/api/owner/session",{method:"POST",headers:{"Authorization":"Bearer "+bootstrap,"Content-Type":"application/json"},body:"{}"});
  if(!response.ok)throw new Error((await response.text())||("HTTP "+response.status));
  const session=await response.json();
  if(!session.access_token||session.token_type!=="Bearer")throw new Error("Invalid session response");
  ownerToken=session.access_token;
  $("owner-token").value="";
  await refresh();
  await refreshOwnerExecutive();
  await refreshJarvisExecutive();
  $("owner-governance-dockets-refresh").disabled=false;
  $("owner-governance-docket-load").disabled=false;
  $("owner-governance-seat-appoint").disabled=false;
  $("owner-governance-seat-revoke").disabled=false;
  $("owner-governance-ratify").disabled=false;
  try{await refreshInstitutionalGovernanceDockets();}
  catch(governanceError){$("owner-governance-dockets").textContent="Governance inventory unavailable · "+governanceError.message;}
  await refreshMemoryEvolution();
  await refreshAcademy();
  try{await refreshRuntimeRecovery();}
  catch(recoveryError){$("runtime-recovery-status").textContent="Recovery inventory unavailable · "+recoveryError.message;}
  try{await refreshCommercialWorkspace();}
  catch(workspaceError){$("commercial-workspace-status").textContent="Workspace unavailable · "+workspaceError.message;}
  $("owner-ventures-division-refresh").disabled=false;
  try{await refreshBusinessVenturesDivision();}
  catch(divisionError){$("ventures-division-status").textContent="Division projection unavailable · "+divisionError.message;}
  try{await refreshBusinessStudioWorkspace();}
  catch(studioError){$("studio-workspace-status").textContent="Business Studio unavailable · "+studioError.message;}
  try{await refreshTokenReadiness();}
  catch(tokenError){$("token-readiness-status").textContent="Token readiness unavailable · "+tokenError.message;}
  try{await window.refreshWealthCapital?.();}
  catch(wealthError){$("w10-aqil-status").textContent="Wealth & capital workspace unavailable · "+wealthError.message;}
  $("owner-auth-status").textContent="Authenticated · short-lived Owner session";
  $("owner-auth-status").classList.add("connected");
  $("owner-send-message").disabled=false;
  $("owner-process-message").disabled=$("owner-agent-select").value==="JARVIS";
  const jarvisPlanPending=(jarvisMissionPlan?.status==="PLAN_AWAITING_OWNER_APPROVAL"||jarvisMissionPlan?.status==="PLAN_DISPATCHED_RECOVERY")&&jarvisMissionPlan.mission_persisted===true;
  const jarvisOutcomeUncertain=jarvisMissionPlan?.status==="OUTCOME_UNCERTAIN";
  $("jarvis-plan-propose").disabled=jarvisPlanPending||jarvisOutcomeUncertain;
  $("jarvis-plan-dispatch").disabled=!jarvisPlanPending;
  if(jarvisMissionPlan?.status==="PLAN_DISPATCHED_RECOVERY")$("jarvis-plan-dispatch").textContent="Reconcile queued plan";
  else $("jarvis-plan-dispatch").textContent="FGT · Approve & queue plan";
  ["jarvis-founder-request-id","jarvis-contract-json","jarvis-tasks-json"].forEach(id=>$(id).readOnly=jarvisPlanPending||jarvisOutcomeUncertain);
  $("jarvis-saved-plans-refresh").disabled=false;
  $("jarvis-saved-plans-select").disabled=false;
  $("jarvis-saved-plan-load").disabled=true;
  try{await refreshJarvisSavedPlans();}catch(error){$("jarvis-plan-status").textContent="Saved plan recovery unavailable · "+error.message;}
  $("runtime-recovery-refresh").disabled=false;
  $("runtime-action-reconcile").disabled=false;
  $("runtime-budget-reconcile").disabled=false;
  $("owner-supervisor-tick").disabled=!state.runtimeStatus?.supervisor_available;
  $("owner-inbox-refresh").disabled=false;
  $("owner-exec-refresh").disabled=false;
  $("owner-exec-generate-briefing").disabled=false;
  $("owner-memory-refresh").disabled=false;
  $("owner-academy-refresh").disabled=false;
  $("owner-commercial-refresh").disabled=false;
  $("owner-studio-refresh").disabled=false;
  $("studio-venture-propose").disabled=false;
   $("studio-venture-transition").disabled=false;
  $("studio-asset-transition-button").disabled=false;
  $("studio-plan-create").disabled=false;
  $("studio-version-record").disabled=false;
  $("studio-review-open").disabled=false;
  $("studio-release-approve").disabled=false;
  $("commercial-pilot-prepare").disabled=false;
  $("commercial-pilot-accept").disabled=false;
  $("academy-mentor-assign").disabled=false;$("academy-role-create").disabled=false;
  $("academy-role-add-candidate").disabled=false;$("academy-role-appoint").disabled=false;
  $("owner-journal-load").disabled=false;
  $("research-search-button").disabled=false;
  renderOwnerAgents();
 }catch(error){
  ownerToken="";
  $("owner-auth-status").textContent="Authentication failed · "+error.message;
  $("owner-auth-status").classList.remove("connected");
  $("owner-send-message").disabled=true;
  $("owner-process-message").disabled=true;
  $("jarvis-plan-propose").disabled=true;
  $("jarvis-plan-dispatch").disabled=true;
  $("jarvis-saved-plans-refresh").disabled=true;
  $("jarvis-saved-plans-select").disabled=true;
  $("jarvis-saved-plan-load").disabled=true;
  $("owner-supervisor-tick").disabled=true;
  ["owner-runtime-start","owner-runtime-stop","owner-workers-start","owner-workers-stop",
   "owner-operations-start","owner-operations-stop","owner-mailbox-start","owner-mailbox-stop"].forEach(id=>{const control=$(id);if(control)control.disabled=true;});
  $("owner-inbox-refresh").disabled=true;
  $("jarvis-plan-propose").disabled=true;
  $("jarvis-plan-dispatch").disabled=true;
  $("owner-exec-refresh").disabled=true;
  $("owner-exec-generate-briefing").disabled=true;
  $("owner-memory-refresh").disabled=true;
  $("owner-academy-refresh").disabled=true;
  $("owner-commercial-refresh").disabled=true;
  $("owner-studio-refresh").disabled=true;
  $("studio-venture-propose").disabled=true;
   $("studio-venture-transition").disabled=true;
  $("studio-asset-transition-button").disabled=true;
  $("studio-plan-create").disabled=true;
  $("studio-version-record").disabled=true;
  $("studio-review-open").disabled=true;
  $("studio-release-approve").disabled=true;
  $("commercial-pilot-prepare").disabled=true;
  $("commercial-pilot-accept").disabled=true;
  $("academy-mentor-assign").disabled=true;$("academy-role-create").disabled=true;
  $("academy-role-add-candidate").disabled=true;$("academy-role-appoint").disabled=true;
  $("owner-journal-load").disabled=true;
  $("research-search-button").disabled=true;
 }finally{$("owner-connect").disabled=false;}
});
$("owner-inbox-refresh")?.addEventListener("click",async()=>{
 try{await refreshOwnerExecutive();await refreshJarvisExecutive();await refreshAcademy();$("owner-auth-status").textContent="Executive view refreshed";}
 catch(error){ownerToken="";$("owner-auth-status").textContent="Session expired or unavailable · "+error.message;$("owner-send-message").disabled=true;$("owner-inbox-refresh").disabled=true;$("jarvis-plan-propose").disabled=true;$("jarvis-plan-dispatch").disabled=true;$("jarvis-saved-plans-refresh").disabled=true;$("jarvis-saved-plans-select").disabled=true;$("jarvis-saved-plan-load").disabled=true;}
});
$("owner-agent-select")?.addEventListener("change",()=>{
 ownerThreadId="";
 $("owner-thread-state").textContent="New conversation";
 $("owner-thread").textContent="Write a message to start a new conversation.";
 $("owner-process-message").disabled=!ownerToken||$("owner-agent-select").value==="JARVIS";
 if($("owner-agent-select").value!=="JARVIS"&&!((jarvisMissionPlan?.status==="PLAN_AWAITING_OWNER_APPROVAL"||jarvisMissionPlan?.status==="PLAN_DISPATCHED_RECOVERY")&&jarvisMissionPlan.mission_persisted===true)&&jarvisMissionPlan?.status!=="OUTCOME_UNCERTAIN"){
  $("jarvis-founder-request-id").value="";
  jarvisMissionPlan=null;
  $("jarvis-plan-dispatch").disabled=true;
  $("jarvis-plan-result").textContent="Select JARVIS and send a Founder request to create a new provenance anchor.";
 }
});
$("owner-send-message")?.addEventListener("click",async()=>{
 const recipient=$("owner-agent-select").value,subject=$("owner-message-subject").value.trim(),body=$("owner-message-body").value.trim();
 if(recipient==="JARVIS"&&(jarvisMissionPlan?.status==="PLAN_AWAITING_OWNER_APPROVAL"||jarvisMissionPlan?.status==="PLAN_DISPATCHED_RECOVERY")&&jarvisMissionPlan.mission_persisted===true){
  $("owner-thread-state").textContent="A persisted plan is still awaiting FGT approval. Dispatch or resolve it before creating another Founder request.";
  return;
 }
 if(recipient==="JARVIS"&&jarvisMissionPlan?.status==="OUTCOME_UNCERTAIN"){
  $("owner-thread-state").textContent="The previous JARVIS proposal outcome is uncertain. Inspect the canonical mission state before creating another request.";
  return;
 }
 if(!recipient||!subject||!body){$("owner-thread-state").textContent="Select an agent and complete the subject and message.";return;}
 const button=$("owner-send-message");button.disabled=true;
 try{
  const sent=await ownerRequest("/api/owner/coordination/messages",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({recipient_id:recipient,subject,body,priority:$("owner-message-priority").value})});
  ownerThreadId=sent.correlation_id;
  if(recipient==="JARVIS"){
   $("jarvis-founder-request-id").value=sent.message_id;
   jarvisMissionPlan=null;
   $("jarvis-plan-reset").disabled=true;
   $("jarvis-plan-propose").disabled=!ownerToken;
   $("jarvis-plan-result").textContent="Founder request recorded · create a structured MissionContract proposal below.";
  }else if(!((jarvisMissionPlan?.status==="PLAN_AWAITING_OWNER_APPROVAL"||jarvisMissionPlan?.status==="PLAN_DISPATCHED_RECOVERY")&&jarvisMissionPlan.mission_persisted===true)&&jarvisMissionPlan?.status!=="OUTCOME_UNCERTAIN"){
   $("jarvis-founder-request-id").value="";
  }
  $("owner-message-body").value="";
  $("owner-thread-state").textContent="Stored · ready for an explicitly requested response if runtime host is attached";
  $("owner-process-message").disabled=recipient==="JARVIS";
  if(recipient==="JARVIS"){
   $("owner-thread-state").textContent="Founder request stored · JARVIS is a virtual proposal endpoint, not an active agent worker. Use the structured Mission Workbench; no response or execution is implied.";
  }
  await refreshOwnerThread();
 }catch(error){$("owner-thread-state").textContent="Could not send · "+error.message;}
 finally{button.disabled=false;}
});


$("jarvis-saved-plans-refresh")?.addEventListener("click",async()=>{
 const button=$("jarvis-saved-plans-refresh");button.disabled=true;
 try{
  const plans=await refreshJarvisSavedPlans();
  $("jarvis-plan-status").textContent=plans.length+" saved pending/dispatched plans verified for FGT recovery.";
 }catch(error){$("jarvis-plan-status").textContent="Could not load saved plans · "+error.message;}
 finally{button.disabled=!ownerToken;}
});
$("jarvis-saved-plan-load")?.addEventListener("click",async()=>{
 const missionId=$("jarvis-saved-plans-select").value;
 if(!missionId){$("jarvis-plan-status").textContent="Select a saved plan first.";return;}
 const button=$("jarvis-saved-plan-load");button.disabled=true;
 try{
  const saved=await ownerRequest("/api/owner/missions/plans/"+encodeURIComponent(missionId));
  if(saved.ledger_verified!==true||!/^[a-f0-9]{64}$/.test(saved.plan_digest||""))throw new Error("Saved plan integrity evidence is missing.");
  const awaiting=saved.status==="AWAITING_APPROVAL"&&saved.dispatch_verified===false;
  const dispatched=saved.status==="DISPATCHED"&&saved.dispatch_verified===true&&typeof saved.approval_ref==="string"&&saved.approval_ref.length>0;
  if(!awaiting&&!dispatched)throw new Error("Saved plan is not in a recoverable approval/dispatch state.");
  jarvisMissionPlan={
   status:awaiting?"PLAN_AWAITING_OWNER_APPROVAL":"PLAN_DISPATCHED_RECOVERY",
   mission_persisted:true,dispatch_permitted:false,execution_started:false,
   mission_id:saved.mission_id,contract:{mission_id:saved.mission_id},
   plan_digest:saved.plan_digest,approval_ref:saved.approval_ref||null,
   plan:saved.plan,lifecycle:saved.lifecycle||null,restored_from_server:true
  };
  const founderId=saved.plan?.contract_snapshot?.founder_request?.request_id;
  if(typeof founderId==="string")$("jarvis-founder-request-id").value=founderId;
  $("jarvis-plan-result").textContent=JSON.stringify(saved,null,2);
  ["jarvis-founder-request-id","jarvis-contract-json","jarvis-tasks-json"].forEach(id=>$(id).readOnly=true);
  $("jarvis-plan-propose").disabled=true;
  $("jarvis-plan-dispatch").disabled=false;
  $("jarvis-plan-dispatch").textContent=dispatched?"Reconcile queued plan":"FGT · Approve & queue plan";
  $("jarvis-plan-reset").disabled=true;
  const lifecycle=saved.lifecycle||{};
  $("jarvis-plan-status").textContent=dispatched
   ?"Saved plan is DISPATCHED · task lifecycle "+(lifecycle.state||"UNAVAILABLE")+" · parent sync "+(lifecycle.parent_status_sync||"UNAVAILABLE")+" · task states "+JSON.stringify(saved.task_status_counts||{})+". The same approval reference is loaded for idempotent queue reconciliation."
   :"Saved plan integrity verified · mission "+saved.mission_status+" · awaiting explicit FGT approval. No tasks are queued.";
 }catch(error){
  $("jarvis-plan-status").textContent="Could not restore saved plan · "+error.message;
 }finally{button.disabled=!ownerToken;}
});

$("jarvis-plan-propose")?.addEventListener("click",async()=>{
 const founderRequestId=$("jarvis-founder-request-id").value.trim();
 if(!founderRequestId){$("jarvis-plan-status").textContent="Founder request ID is required. Send a message to JARVIS first.";return;}
 let proposal,tasks;
 try{
  proposal=JSON.parse($("jarvis-contract-json").value);
  tasks=JSON.parse($("jarvis-tasks-json").value);
  if(!proposal||typeof proposal!=="object"||Array.isArray(proposal)||!Array.isArray(tasks))throw new Error("Contract must be a JSON object and tasks must be a JSON array.");
 }catch(error){$("jarvis-plan-status").textContent="Invalid proposal JSON · "+error.message;return;}
 const button=$("jarvis-plan-propose"),dispatch=$("jarvis-plan-dispatch");
 button.disabled=true;dispatch.disabled=true;jarvisMissionPlan=null;
 $("jarvis-plan-status").textContent="Validating Founder provenance, contract scope, task bindings and resource limits…";
 try{
  const result=await ownerRequest("/api/owner/jarvis/mission-plan/propose",{
   method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({founder_request_id:founderRequestId,proposal,tasks})
  });
  jarvisMissionPlan=result;
  $("jarvis-plan-result").textContent=JSON.stringify(result,null,2);
  if(result.status==="PLAN_AWAITING_OWNER_APPROVAL"&&result.mission_persisted===true&&result.dispatch_permitted===false&&result.execution_started===false){
   $("jarvis-plan-status").textContent="Inert plan persisted · review the exact contract, tasks and digest below. Nothing is queued or running. Inputs are locked to this exact plan.";
   ["jarvis-founder-request-id","jarvis-contract-json","jarvis-tasks-json"].forEach(id=>$(id).readOnly=true);
   button.disabled=true;
   dispatch.disabled=false;
   try{await refreshJarvisSavedPlans();}catch(error){}
  }else if(result.status==="HOLD_FOR_CLARIFICATION"&&result.mission_persisted===false&&result.dispatch_permitted===false){
   $("jarvis-plan-status").textContent="HOLD FOR CLARIFICATION · no mission or task was persisted. Resolve the open questions and submit a revised proposal.";
  }else{
   jarvisMissionPlan={status:"OUTCOME_UNCERTAIN",raw_result:result};
   ["jarvis-founder-request-id","jarvis-contract-json","jarvis-tasks-json"].forEach(id=>$(id).readOnly=true);
   $("jarvis-plan-status").textContent="Unexpected JARVIS response state · proposal may have persisted. Inspect the canonical mission state before retrying.";
   button.disabled=true;
  }
 }catch(error){
  jarvisMissionPlan={status:"OUTCOME_UNCERTAIN"};
  ["jarvis-founder-request-id","jarvis-contract-json","jarvis-tasks-json"].forEach(id=>$(id).readOnly=true);
  $("jarvis-plan-result").textContent="No accepted plan response.\n"+error.message;
  $("jarvis-plan-status").textContent="Proposal outcome uncertain or rejected · "+error.message+". Inspect the canonical mission state before resubmitting; the workbench is locked to prevent duplicate creation.";
  button.disabled=true;
 }finally{
  if(jarvisMissionPlan?.status==="OUTCOME_UNCERTAIN"||jarvisMissionPlan?.status==="PLAN_AWAITING_OWNER_APPROVAL")button.disabled=true;
  else button.disabled=!ownerToken;
 }
});
$("jarvis-plan-dispatch")?.addEventListener("click",async()=>{
 const result=jarvisMissionPlan;
 const isPending=result?.status==="PLAN_AWAITING_OWNER_APPROVAL";
 const isRecovery=result?.status==="PLAN_DISPATCHED_RECOVERY";
 if(!ownerToken||!result||(!isPending&&!isRecovery)||result.dispatch_permitted!==false||result.execution_started!==false){
  $("jarvis-plan-status").textContent="No recoverable inert plan is eligible for explicit FGT approval.";return;
 }
 if(isRecovery&&!result.approval_ref){
  $("jarvis-plan-status").textContent="The dispatched plan has no stored approval reference; automatic reconciliation is blocked.";return;
 }
 const confirmation=isRecovery
  ?"This plan is already marked DISPATCHED. Repeat its exact approval reference to confirm the same queue result idempotently; no new task should be created. Continue?"
  :"FGT approval required. Queue this exact plan digest? This does not start RuntimeHost or workers.";
 if(!window.confirm(confirmation))return;
 const button=$("jarvis-plan-dispatch");button.disabled=true;
 try{
  const approvalRef=result.approval_ref||(result.approval_ref="FGT-JARVIS-WORKBENCH:"+crypto.randomUUID());
  const missionId=result.mission_id||result.contract?.mission_id;
  if(!missionId)throw new Error("Restored plan is missing its canonical mission ID.");
  const dispatched=await ownerRequest("/api/owner/missions/plan/dispatch",{
   method:"POST",headers:{"Content-Type":"application/json"},
   body:JSON.stringify({mission_id:missionId,plan_digest:result.plan_digest,approval_ref:approvalRef})
  });
  $("jarvis-plan-result").textContent=JSON.stringify({proposal:result,dispatch:dispatched},null,2);
  if(dispatched.dispatched===true&&dispatched.status==="QUEUED"){
   const currentMissionState=dispatched.mission_status
    ?" Current mission: "+dispatched.mission_status+". Task states: "+Object.entries(dispatched.task_status_counts||{}).map(([status,count])=>status+"="+count).join(", ")+"."
    :"";
   $("jarvis-plan-status").textContent=(dispatched.idempotent_replay===true||isRecovery)
    ?"Canonical dispatch record confirmed · existing queue evidence reconciled idempotently. Workers/runtime were not started by this action."+currentMissionState
    :"FGT approval recorded · tasks queued. Workers/runtime were not started; execution is still a separate operational step."+currentMissionState;
   jarvisMissionPlan=null;
   ["jarvis-founder-request-id","jarvis-contract-json","jarvis-tasks-json"].forEach(id=>$(id).readOnly=false);
   $("jarvis-plan-propose").disabled=true;
   $("jarvis-plan-reset").disabled=false;
   $("jarvis-plan-dispatch").textContent="FGT · Approve & queue plan";
   try{await refreshJarvisSavedPlans();}catch(error){}
  }else{
   jarvisMissionPlan=result;
   $("jarvis-plan-status").textContent="Dispatch returned an unrecognized state. Exact approval reference retained; inspect canonical mission state before retrying.";
   ["jarvis-founder-request-id","jarvis-contract-json","jarvis-tasks-json"].forEach(id=>$(id).readOnly=true);
   $("jarvis-plan-propose").disabled=true;
  }
 }catch(error){
  $("jarvis-plan-status").textContent="Dispatch rejected or outcome uncertain · "+error.message+". The exact approval reference is retained for an idempotent retry; inspect canonical mission state before deciding.";
 }finally{button.disabled=true;}
});
$("jarvis-plan-reset")?.addEventListener("click",()=>{
 if((jarvisMissionPlan?.status==="PLAN_AWAITING_OWNER_APPROVAL"||jarvisMissionPlan?.status==="PLAN_DISPATCHED_RECOVERY")&&jarvisMissionPlan.mission_persisted===true){
  $("jarvis-plan-status").textContent="This persisted plan still awaits FGT approval. It cannot be cleared from the browser.";
  return;
 }
 if(jarvisMissionPlan?.status==="OUTCOME_UNCERTAIN"){
  $("jarvis-plan-status").textContent="Proposal outcome is uncertain. Inspect the canonical mission state before clearing or resubmitting.";
  return;
 }
 jarvisMissionPlan=null;
 $("jarvis-founder-request-id").value="";
 ["jarvis-founder-request-id","jarvis-contract-json","jarvis-tasks-json"].forEach(id=>$(id).readOnly=false);
 $("jarvis-plan-result").textContent="No MissionContract or plan has been prepared.";
 $("jarvis-plan-status").textContent="Ready for a new Founder request.";
 $("jarvis-plan-propose").disabled=!ownerToken;
 $("jarvis-plan-dispatch").disabled=true;
 $("jarvis-plan-reset").disabled=true;
});

$("owner-process-message")?.addEventListener("click",async()=>{
 if($("owner-agent-select").value==="JARVIS"){$("owner-thread-state").textContent="JARVIS is a virtual Founder Direct Line endpoint, not a worker mailbox. Use the structured Mission Workbench.";return;}
 if(!ownerToken||!ownerThreadId){$("owner-thread-state").textContent="Authenticate and select a conversation first.";return;}
 const messages=await ownerRequest("/api/owner/coordination/thread/"+encodeURIComponent(ownerThreadId));
 const original=messages.find(m=>m.recipient_id===$("owner-agent-select").value);
 if(!original){$("owner-thread-state").textContent="Owner message not found in this thread.";return;}
 const button=$("owner-process-message");button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/coordination/process",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message_id:original.message_id})});
  $("owner-thread-state").textContent=result.status==="ANSWERED"?"Agent response generated · evidence artifact recorded":"Agent already answered · existing response returned";
  await refreshOwnerThread();
 }catch(error){
  $("owner-thread-state").textContent="No response generated · "+error.message;
 }finally{button.disabled=false;}
});

async function runtimeControl(path,payload={},label){
 const node=$("runtime-control-state");
 const buttons=["owner-runtime-start","owner-runtime-stop","owner-workers-start","owner-workers-stop","owner-operations-start","owner-operations-stop"];
 buttons.forEach(id=>$(id).disabled=true);
 try{
  const result=await ownerRequest(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  node.textContent=label+" · "+(result.status?.state||result.status?.supervisor||"accepted");
  await refresh();
 }catch(error){node.textContent=label+" · "+error.message;await refresh();}
}
$("owner-runtime-start")?.addEventListener("click",()=>runtimeControl("/api/owner/runtime/start",{},"Runtime host start"));
$("owner-runtime-stop")?.addEventListener("click",()=>runtimeControl("/api/owner/runtime/stop",{timeout_seconds:30},"Runtime host stop"));
$("owner-workers-start")?.addEventListener("click",()=>runtimeControl("/api/owner/runtime/workers/start",{max_tasks_per_agent:1},"Worker pool start"));
$("owner-workers-stop")?.addEventListener("click",()=>runtimeControl("/api/owner/runtime/workers/stop",{timeout_seconds:30},"Worker pool stop"));
$("owner-operations-start")?.addEventListener("click",()=>runtimeControl("/api/owner/runtime/operations/start",{},"Operations loop start"));
$("owner-operations-stop")?.addEventListener("click",()=>runtimeControl("/api/owner/runtime/operations/stop",{timeout_seconds:30},"Operations loop stop"));
$("owner-mailbox-start")?.addEventListener("click",()=>runtimeControl("/api/owner/runtime/mailbox/start",{},"Agent messaging start"));
$("owner-mailbox-stop")?.addEventListener("click",()=>runtimeControl("/api/owner/runtime/mailbox/stop",{timeout_seconds:30},"Agent messaging stop"));

async function refreshRuntimeRecovery(){
 const status=$("runtime-recovery-status");
 if(!ownerToken){status.textContent="Connect the Owner session first.";return;}
 status.textContent="Loading unresolved records…";
 try{
  const [actions,budgets]=await Promise.all([
   ownerRequest("/api/owner/runtime/actions/unresolved"),
   ownerRequest("/api/owner/resource-budgets/outstanding")
  ]);
  $("runtime-action-unresolved-list").innerHTML=actions.length?actions.map(a=>
   '<div class="knowledge-row"><strong>'+esc(a.agent_id)+' · '+esc(a.status)+'</strong><span>'+esc(a.mission_id||"No mission")+' · '+esc(a.created_at)+'</span><small>'+esc(a.idempotency_key)+'</small><button type="button" data-load-action-agent="'+esc(a.agent_id)+'" data-load-action-key="'+esc(a.idempotency_key)+'">Load action</button></div>'
  ).join(""):'<div class="knowledge-empty">No unresolved external actions.</div>';
  $("runtime-budget-outstanding-list").innerHTML=budgets.reservations.length?budgets.reservations.map(b=>
   '<div class="knowledge-row"><strong>'+esc(b.reservation_type)+' · '+esc(b.dimension||b.provider||"provider")+' · '+esc(b.status)+'</strong><span>'+esc(b.request_id)+' · '+esc(b.reserved_units)+' reserved'+(b.actual_units==null?'':' · '+esc(b.actual_units)+' accounted')+(b.actual_is_estimate?' · ESTIMATE':'')+'</span><small>'+esc(b.actor_id)+' · '+esc(b.period)+' · '+esc(b.created_at)+'</small><button type="button" data-load-budget-type="'+esc(b.reservation_type)+'" data-load-budget-request="'+esc(b.request_id)+'">Load reservation</button></div>'
  ).join(""):'<div class="knowledge-empty">No outstanding resource reservations.</div>';
  $("runtime-action-unresolved-list").querySelectorAll("[data-load-action-agent]").forEach(button=>button.addEventListener("click",()=>{
   $("runtime-action-agent").value=button.dataset.loadActionAgent;
   $("runtime-action-key").value=button.dataset.loadActionKey;
  }));
  $("runtime-budget-outstanding-list").querySelectorAll("[data-load-budget-type]").forEach(button=>button.addEventListener("click",()=>{
   $("runtime-budget-type").value=button.dataset.loadBudgetType;
   $("runtime-budget-request").value=button.dataset.loadBudgetRequest;
  }));
  status.textContent="Loaded · "+actions.length+" unresolved actions · "+budgets.count+" outstanding reservations"+
   (budgets.truncated?" · inventory truncated":"");
 }catch(error){status.textContent="Recovery inventory unavailable · "+error.message;}
}
$("runtime-recovery-refresh")?.addEventListener("click",refreshRuntimeRecovery);
$("runtime-action-reconcile")?.addEventListener("click",async()=>{
 const button=$("runtime-action-reconcile");
 const payload={agent_id:$("runtime-action-agent").value.trim(),
  idempotency_key:$("runtime-action-key").value.trim(),
  decision:$("runtime-action-decision").value,
  evidence_ref:$("runtime-action-evidence").value.trim()};
 if(!payload.agent_id||!payload.idempotency_key||!payload.evidence_ref){
  $("runtime-recovery-status").textContent="Agent ID, idempotency key and evidence reference are required.";return;
 }
 button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/runtime/actions/reconcile",{
   method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("runtime-recovery-status").textContent="Action "+result.status+" · matching tool budget "+result.budget_disposition+" · no replay";
  await refreshRuntimeRecovery();
 }catch(error){$("runtime-recovery-status").textContent="Action reconciliation denied · "+error.message;}
 finally{button.disabled=false;}
});
$("runtime-budget-reconcile")?.addEventListener("click",async()=>{
 const button=$("runtime-budget-reconcile");
 const disposition=$("runtime-budget-disposition").value;
 const payload={reservation_type:$("runtime-budget-type").value,
  request_id:$("runtime-budget-request").value.trim(),disposition,
  evidence_ref:$("runtime-budget-evidence").value.trim()};
 if(!payload.request_id||!payload.evidence_ref){
  $("runtime-recovery-status").textContent="Request ID and evidence reference are required.";return;
 }
 if(disposition==="SETTLE_EVIDENCED_USAGE"){
  const raw=$("runtime-budget-units").value;
  if(raw===""||!Number.isSafeInteger(Number(raw))||Number(raw)<0){
   $("runtime-recovery-status").textContent="Evidenced usage requires a non-negative integer.";return;
  }
  payload.accounted_units=Number(raw);
 }
 button.disabled=true;
 try{
  const result=await ownerRequest("/api/owner/resource-budgets/reconcile",{
   method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  $("runtime-recovery-status").textContent="Reservation "+result.status+" · "+result.disposition+
   (result.accounted_units_are_estimated?" · estimate":"");
  await refreshRuntimeRecovery();
 }catch(error){$("runtime-recovery-status").textContent="Budget reconciliation denied · "+error.message;}
 finally{button.disabled=false;}
});


$("owner-supervisor-tick")?.addEventListener("click",async()=>{
 if(!ownerToken){$("supervisor-run-state").textContent="Authenticate as Owner first.";return;}
 const button=$("owner-supervisor-tick");button.disabled=true;
 const requestId=(globalThis.crypto&&crypto.randomUUID)?crypto.randomUUID():"wi-tick-"+Date.now()+"-"+Math.random().toString(16).slice(2);
 try{
  const result=await ownerRequest("/api/owner/runtime/supervise",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({request_id:requestId,max_agents:4})});
  $("supervisor-run-state").textContent=result.status+" · "+result.tasks_claimed+" tasks claimed · "+result.awaiting_review+" awaiting independent review · "+result.idle_agents+" idle · "+result.errors+" errors";
  await refresh();
 }catch(error){$("supervisor-run-state").textContent="No supervised batch executed · "+error.message;}
 finally{button.disabled=false;}
});

async function refreshInstitutionalReadiness(){
 const [providers,researchProviders,academy,wallet,learning]=await Promise.all([get("/api/providers/status"),get("/api/research/providers/status"),get("/api/academy/competency-audit"),get("/api/wallet/readiness"),get("/api/learning/summary")]);
 $("provider-count").textContent=(providers.enabled_models||0)+" enabled";
 $("provider-list").innerHTML=(providers.providers||[]).map(p=>'<div class="knowledge-row"><strong>'+esc(p.provider)+'</strong><span>'+esc(p.model_id||"model not selected")+'</span><em>'+esc(p.activation)+'</em><small>Credential: '+(p.credential_configured===true?"configured":p.credential_configured===false?"missing":"not required / local")+' · Benchmark: '+esc(p.benchmark_version||"none")+'</small></div>').join("")+(researchProviders.providers||[]).map(p=>'<div class="knowledge-row"><strong>'+esc(p.provider)+'</strong><span>Public web search · '+esc(String(p.free_credits_per_month||0))+' free credits/month</span><em>'+esc(p.activation)+'</em><small>Credential: '+(p.credential_configured?"configured":"missing")+' · no card: '+(p.no_credit_card_required?"yes":"not confirmed")+'</small></div>').join("")||'<div class="knowledge-empty">No provider candidates registered.</div>';
 $("academy-count").textContent="ASSESSMENT REQUIRED";
 $("academy-agents").textContent=academy.registered_agents??"—";
 $("academy-status").textContent=academy.status==="AUDIT_PLAN_ONLY"?"Universal skills and department specialties are mapped for independent assessment. No agent is self-certified.":"Assessment plan unavailable.";
 const domains=academy.agents?.[0]?.assessment_plan||[];
 $("academy-domains").innerHTML=domains.map(d=>'<span>'+esc(d.domain)+' · '+esc(d.skills.length)+' skills</span>').join("");
 $("learning-proposals").textContent=learning.proposals??"—";
 $("learning-review").textContent=learning.under_review??"—";
 $("learning-promoted").textContent=learning.promoted??"—";
 $("learning-state").textContent="EVIDENCE GATED";
 $("wallet-state").textContent=wallet.connected?"CONNECTED":"DISABLED";
 $("wallet-mode").textContent=wallet.mode||"Not connected";
 $("wallet-permission").textContent=(wallet.permission||"No permissions")+" · "+(wallet.custody||"No custody");
}


$("research-search-button")?.addEventListener("click",async()=>{
 const query=$("research-query").value.trim();
 if(!query){$("research-search-status").textContent="Enter a public research query.";return;}
 const button=$("research-search-button");button.disabled=true;button.textContent="Searching…";
 $("research-search-status").textContent="Searching public sources. Results will remain quarantined.";
 try{
  const result=await ownerRequest("/api/owner/research/search",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({query})});
  $("research-search-status").textContent=result.result_count+" candidate sources · SHA-256 "+result.results_hash.slice(0,16)+"… · "+result.status;
  $("research-results").innerHTML=(result.results||[]).map(r=>'<article class="research-result"><div><strong>'+esc(r.title||r.publisher_domain)+'</strong><span>'+esc(r.publisher_domain)+' · '+esc(r.published_date||"date unknown")+'</span></div><a href="'+esc(r.url)+'" target="_blank" rel="noopener noreferrer">Open source ↗</a><p>'+esc(r.snippet)+'</p><small>Perspective: NOT ASSESSED · Claim: UNVERIFIED · Intake: QUARANTINED</small></article>').join("")||'<div class="knowledge-empty">No eligible HTTPS source results returned.</div>';
 }catch(error){$("research-search-status").textContent="Search unavailable · "+error.message;}
 finally{button.disabled=!ownerToken;button.textContent="Search the web";}
});

async function refreshCoordination(){
 const s=await get("/api/coordination/summary");
 $("coord-messages").textContent=s.messages??"—";
 $("coord-unread").textContent=s.unread??"—";
 $("coord-threads").textContent=s.threads??"—";
 $("coord-transport").textContent=s.transport??"—";
}

async function refreshRoadmap(){
 const roadmap=await get("/api/institution/roadmap");
 $("roadmap-release-state").textContent=roadmap.release_state?.production_ready?"READY":"NOT READY";
 $("roadmap-list").innerHTML=(roadmap.leaps||[]).map(leap=>'<article class="roadmap-row"><div class="roadmap-number">'+esc(String(leap.number).padStart(2,"0"))+'</div><div class="roadmap-copy"><strong>'+esc(leap.name)+'</strong><span>'+esc(leap.status.replaceAll("_"," "))+'</span><small>'+(leap.remaining||[]).slice(0,2).map(esc).join(" · ")+'</small></div></article>').join("");
}

async function refreshOperations(){
 const [departments,plans,ventures,research]=await Promise.all([
  get("/api/institution/departments"),get("/api/operations/plans"),get("/api/ventures"),get("/api/research/summary")
 ]);
 $("ops-departments").textContent=departments.total??"—";
 $("ops-plans").textContent=plans.length??"—";
 $("ops-ventures").textContent=ventures.length??"—";
 $("ops-sources").textContent=research.sources??"—";
 $("ops-claims").textContent=research.claims??"—";
}
function renderKnowledge(){
 const k=state.knowledge||{};
 $("knowledge-sources").textContent=k.sources??"—";
 $("knowledge-enabled").textContent=k.enabled_sources??"—";
 $("knowledge-quarantine").textContent=k.quarantined_documents??"—";
 $("knowledge-reviewed").textContent=k.reviewed_documents??"—";
 $("knowledge-claims").textContent=k.claims??"—";
 const sourceRows=state.knowledgeSources.map(s=>'<div class="knowledge-row"><strong>'+esc(s.publisher)+'</strong><span>'+esc(s.source_id)+' · '+esc(s.license_status)+'</span><em class="'+(s.enabled?"knowledge-enabled":"knowledge-disabled")+'">'+(s.enabled?"ENABLED":"DISABLED")+'</em></div>').join("");
 const docRows=state.knowledgeDocuments.map(d=>'<div class="knowledge-row"><strong>'+esc(d.title)+'</strong><span>'+esc(d.publisher)+' · SHA256 '+esc(String(d.sha256||"").slice(0,12))+'…</span><em>'+esc(d.review_status)+'</em></div>').join("");
 const claimRows=state.knowledgeClaims.map(c=>'<div class="knowledge-row"><strong>'+esc(c.normalized_claim)+'</strong><span>'+esc(c.claim_type)+' · '+esc(c.assessed_by||"Not independently assessed")+'</span><em>'+esc(c.status)+'</em></div>').join("");
 $("knowledge-source-list").innerHTML=sourceRows||'<div class="knowledge-empty">No approved source records. Registry starts empty by design.</div>';
 $("knowledge-document-list").innerHTML=docRows||'<div class="knowledge-empty">No ingested documents.</div>';
 $("knowledge-claim-list").innerHTML=claimRows||'<div class="knowledge-empty">No claim dossiers yet.</div>';
}
async function refresh(){
 if(!ownerToken){
  try{
   state.health=await get("/api/health");
   state.connectionStale=false;
   updateHealth();
   $("connection-label").textContent="OWNER SESSION REQUIRED";
   $("health-title").textContent="Connect the Owner session";
   $("health-subtitle").textContent="Internal operations, agent records and institutional telemetry are protected.";
   return;
  }catch(err){
   state.connectionStale=true;
   $("connection-dot").classList.add("offline");
   $("connection-label").textContent="LOCAL CORE UNAVAILABLE";
   $("health-title").textContent="Local API unavailable";
   $("health-subtitle").textContent=err.message;
   return;
  }
 }
 try{
  const [health,agents,missions,tasks,events,layout,presence,whetzySummary,whetzyProposals,runtimeStatus,runtimeRuns,runtimeResources,knowledge,knowledgeSources,knowledgeDocuments,knowledgeClaims]=await Promise.all([get("/api/health"),get("/api/agents"),get("/api/missions"),get("/api/tasks"),get("/api/events"),get("/api/office-layout"),get("/api/presence"),get("/api/whetzy/summary"),get("/api/whetzy/proposals"),get("/api/runtime/status"),get("/api/runtime/runs"),get("/api/runtime/resources"),get("/api/knowledge/summary"),get("/api/knowledge/sources"),get("/api/knowledge/documents"),get("/api/knowledge/claims")]);
  state.health=health;state.agents=agents;state.missions=missions;state.tasks=tasks;state.events=events;state.layout=layout;state.whetzySummary=whetzySummary;state.whetzyProposals=whetzyProposals;state.runtimeStatus=runtimeStatus;state.runtimeRuns=runtimeRuns;state.runtimeResources=runtimeResources;state.knowledge=knowledge;state.knowledgeSources=knowledgeSources;state.knowledgeDocuments=knowledgeDocuments;state.knowledgeClaims=knowledgeClaims;state.previousPresence=state.presence;state.presence=Object.fromEntries(presence.map(p=>[p.agent_id,p]));state.connectionStale=false;
  // The checked-in, versioned layout is the editable source for floors and rooms.
  floors=Object.fromEntries(Object.entries(layout.floors).map(([key,value])=>[key,{title:value.title,subtitle:value.subtitle,caption:value.caption,departments:value.departments}]));
  roomDefs=Object.fromEntries(Object.entries(layout.floors).map(([key,value])=>[key,value.rooms]));
  state.lastSync=new Date();
  updateHealth();renderMap();renderLists();renderWhetzyStewardship();renderRuntime();renderKnowledge();refreshOperations().catch(()=>{});refreshCoordination().catch(()=>{});refreshInstitutionalReadiness().catch(()=>{});refreshRoadmap().catch(()=>{});
  $("last-updated").textContent="Synced "+state.lastSync.toLocaleTimeString();
 }catch(err){
  state.connectionStale=true;renderMap();
  $("connection-dot").classList.add("offline");$("connection-label").textContent="LOCAL CORE UNAVAILABLE";
  $("health-title").textContent="Local API unavailable";$("health-subtitle").textContent=err.message;
 }
}
function selectFloor(floor){if(!floors[floor])return;state.floor=floor;state.selected=null;renderMap();$("inspector-kind").textContent="OVERVIEW";$("inspector-title").textContent="Campus overview";$("inspector-content").innerHTML='<div class="overview-card"><div class="overview-orb">WI</div><h4>'+esc(floors[floor].title)+'</h4><p>Explore the offices, workstations and registered profiles in this division.</p></div><div class="inspector-note"><span>i</span><p>Only persisted records are displayed. Agent movement requires real runtime events.</p></div>'}
document.querySelectorAll(".floor-button,.division-link").forEach(b=>b.addEventListener("click",()=>selectFloor(b.dataset.floor)));
$("refresh-button").addEventListener("click",refresh);
$("zoom-in").addEventListener("click",()=>{state.zoom=Math.min(1.3,state.zoom+.1);applyMapTransform()});
$("zoom-out").addEventListener("click",()=>{state.zoom=Math.max(.8,state.zoom-.1);applyMapTransform()});
$("camera-left")?.addEventListener("click",()=>{state.cameraYaw=(state.cameraYaw-12+360)%360;renderMap()});
$("camera-right")?.addEventListener("click",()=>{state.cameraYaw=(state.cameraYaw+12)%360;renderMap()});
$("camera-reset")?.addEventListener("click",()=>{state.cameraYaw=0;state.zoom=1;applyMapTransform();renderMap()});
$("view-mode-button")?.addEventListener("click",()=>{state.viewMode=state.viewMode==="3d"?"2d":"3d";state.perspective=false;renderMap();$("view-mode-button").setAttribute("aria-pressed",String(state.viewMode==="3d"));});
$("overview-button").addEventListener("click",()=>selectFloor(state.floor));
$("perspective-button")?.addEventListener("click",()=>{
 state.perspective=!state.perspective;
 $("perspective-button").setAttribute("aria-pressed",String(state.perspective));
 $("perspective-button").querySelector("span").textContent=state.perspective?"Top-down view":"Angled view";
 applyMapTransform();
});
$("modal-close").addEventListener("click",()=>$("detail-backdrop").hidden=true);
$("detail-backdrop").addEventListener("click",e=>{if(e.target===$("detail-backdrop"))$("detail-backdrop").hidden=true});
document.addEventListener("keydown",e=>{if(e.key==="Escape")$("detail-backdrop").hidden=true});
refresh();setInterval(refresh,10000);
