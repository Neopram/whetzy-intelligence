/* WI RPG layer — local-only fictional campaign state. No network calls, no agent runtime. */
(() => {
  "use strict";
  const KEY = "wi-rpg-demo-v1";
  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const roster = [
    {id:"demo-wi",name:"WI Director",role:"Grand Strategist",className:"Sovereign",dept:"WI Core",sigil:"✦",color:"violet",bio:"Custodian of institutional continuity. Guides the guild, but cannot override policy."},
    {id:"demo-pixel",name:"Pixel",role:"Product Excellence",className:"Artificer",dept:"Product",sigil:"◇",color:"pink",bio:"Turns complex systems into clear, humane experiences."},
    {id:"demo-eng",name:"Nova",role:"Systems Engineer",className:"Spellblade",dept:"Engineering",sigil:"⌘",color:"blue",bio:"Builds reliable systems and challenges fragile assumptions."},
    {id:"demo-learn",name:"Sage",role:"Learning Scientist",className:"Scholar",dept:"Learning Science",sigil:"✧",color:"teal",bio:"Studies how knowledge is acquired, retained and demonstrated."},
    {id:"demo-creative",name:"Echo",role:"Creative Producer",className:"Bard",dept:"Creative Studio",sigil:"♫",color:"pink",bio:"Shapes research into compelling stories and useful learning assets."},
    {id:"demo-growth",name:"Orbit",role:"Growth Strategist",className:"Ranger",dept:"Growth",sigil:"◎",color:"green",bio:"Maps distribution channels and designs measurable experiments."},
    {id:"demo-ops",name:"Mosaic",role:"Operations Coordinator",className:"Warden",dept:"Operations",sigil:"▦",color:"gold",bio:"Connects teams, workflows and institutional commitments."},
    {id:"demo-audit",name:"Aster",role:"Independent Auditor",className:"Sentinel",dept:"Audit",sigil:"⬡",color:"teal",bio:"Challenges claims, checks evidence and protects the integrity of decisions."},
    {id:"demo-vega",name:"Vega",role:"Markets Research Lead",className:"Oracle",dept:"Financial Intelligence",sigil:"☼",color:"violet",bio:"Builds market hypotheses and separates signal from noise."},
    {id:"demo-quant",name:"Vector",role:"Quant Researcher",className:"Arcanist",dept:"Quant",sigil:"∑",color:"blue",bio:"Tests quantitative ideas with reproducible methods."},
    {id:"demo-risk",name:"Sentinel",role:"Risk Reviewer",className:"Paladin",dept:"Risk",sigil:"⬢",color:"gold",bio:"Looks for failure modes, downside and hidden assumptions."},
    {id:"demo-trade",name:"Pulse",role:"Research Operations",className:"Duelist",dept:"Research Operations",sigil:"↗",color:"green",bio:"Organizes paper research workflows. No live trading authority."},
    {id:"demo-portfolio",name:"Atlas",role:"Portfolio Strategist",className:"Guardian",dept:"Portfolio",sigil:"⬟",color:"violet",bio:"Compares allocation scenarios without executing transactions."},
    {id:"demo-core",name:"Cipher",role:"Core Systems Analyst",className:"Runesmith",dept:"Core Systems",sigil:"⌘",color:"blue",bio:"Strengthens architecture, reliability and institutional memory."},
    {id:"demo-security",name:"Locke",role:"Security Analyst",className:"Shadowguard",dept:"Security",sigil:"⛨",color:"teal",bio:"Models threats and validates safeguards."}
  ];
  const quests = [
    {id:"q-campus",name:"A living institution",type:"Main quest",rank:"S",xp:120,desc:"Explore the headquarters and meet the guild members.",steps:["Meet the Director","Inspect three specialists","Visit the Guild Hall"],reward:"Headquarters Pathfinder"},
    {id:"q-evidence",name:"The evidence standard",type:"Governance",rank:"A",xp:90,desc:"Learn why every institutional claim needs provenance.",steps:["Study evidence rules","Review an audit case"],reward:"Evidence Keeper"},
    {id:"q-cross",name:"Cross-discipline fellowship",type:"Guild quest",rank:"A",xp:100,desc:"Pair specialists from different departments to solve a shared challenge.",steps:["Choose a mentor","Create a fellowship proposal"],reward:"Bridge Builder"},
    {id:"q-research",name:"Signals in the archive",type:"Research",rank:"B",xp:75,desc:"Build a research brief with source quality and uncertainty labels.",steps:["Open the Codex","Record a research question"],reward:"Archive Seeker"},
    {id:"q-succession",name:"Continuity protocol",type:"Governance",rank:"S",xp:150,desc:"Examine leadership succession without granting inherited privileges.",steps:["Inspect governance charter","Review a succession proposal"],reward:"Continuity Steward"}
  ];
  const skillDefs = [
    {id:"systems",name:"Systems thinking",branch:"Strategy",cost:35,desc:"Map dependencies and reason about second-order effects."},
    {id:"research",name:"Research methodology",branch:"Intelligence",cost:30,desc:"Form hypotheses, assess sources and record uncertainty."},
    {id:"evidence",name:"Evidence evaluation",branch:"Governance",cost:40,desc:"Distinguish assertions, observations and verified evidence."},
    {id:"mentoring",name:"Mentorship",branch:"Guild",cost:25,desc:"Teach, review and transfer skills across departments."},
    {id:"security",name:"Security reasoning",branch:"Assurance",cost:45,desc:"Apply least privilege and threat-aware design."},
    {id:"innovation",name:"Venture discovery",branch:"Innovation",cost:35,desc:"Identify problems and test opportunities responsibly."}
  ];
  const fresh = () => ({xp:120,level:1,renown:0,coins:40,selected:"demo-wi",tab:"characters",completed:[],accepted:[],skills:{},mentor:null,notes:[],inventory:["WI Field Journal","Guild Emblem"],equipped:"Guild Emblem",approvals:[],dialogue:{},visited:["headquarters"],audit:[]});
  let save;
  try { save = {...fresh(), ...(JSON.parse(localStorage.getItem(KEY)||"{}"))}; } catch { save=fresh(); }
  const persist = () => { try { localStorage.setItem(KEY,JSON.stringify(save)); } catch {} };
  const log = (title,detail) => { save.notes.unshift({title,detail,at:new Date().toLocaleString()}); save.notes=save.notes.slice(0,40); save.audit.unshift({title,at:new Date().toISOString()}); save.audit=save.audit.slice(0,80); persist(); };
  const gain = (xp,detail) => { save.xp+=xp; save.renown+=Math.max(1,Math.floor(xp/10)); while(save.xp>=save.level*180){save.xp-=save.level*180;save.level++;} log("Experience earned",detail+" · +"+xp+" XP"); };
  const agent = () => roster.find(a=>a.id===save.selected)||roster[0];
  const unlocked = id => save.skills[id]||0;
  function mount(){
    if(!$("rpg-campaign")) {
      const footer=document.querySelector(".footer");
      if(!footer)return;
      const section=document.createElement("section"); section.id="rpg-campaign"; section.className="rpg-campaign";
      section.innerHTML='<div class="rpg-heading"><div><div class="eyebrow">WI ROLEPLAYING CAMPAIGN · LOCAL SAVE</div><h2>The Guild Chronicles</h2><p>Build your character network, complete institutional quests and develop skills through evidence-based progression.</p></div><div class="rpg-player"><span class="player-sigil">✦</span><div><b>Guild Steward</b><small id="rpg-level">Level 1 · 120 XP</small></div></div></div><div class="rpg-hud"><div><small>RENOWN</small><b id="rpg-renown">0</b></div><div><small>GUILD COINS</small><b id="rpg-coins">40</b></div><div><small>QUESTS CLEARED</small><b id="rpg-cleared">0</b></div><div><small>SKILL MASTERY</small><b id="rpg-mastery">0</b></div><div class="rpg-xp"><span id="rpg-xp-label">120 / 180 XP</span><i><b id="rpg-xp-bar"></b></i></div></div><div class="rpg-tabs" role="tablist"><button data-rpg-tab="characters">Characters</button><button data-rpg-tab="quests">Quest board</button><button data-rpg-tab="academy">Academy</button><button data-rpg-tab="guild">Guild hall</button><button data-rpg-tab="codex">Codex & inventory</button><button data-rpg-tab="council">Council</button></div><div id="rpg-view" class="rpg-view"></div><div class="rpg-disclaimer">CAMPAIGN SAVE · STORED ONLY IN THIS BROWSER · FICTIONAL CHARACTERS · NO LIVE AGENTS OR EXTERNAL ACTIONS</div>';
      footer.parentNode.insertBefore(section,footer);
    }
    $("rpg-campaign").addEventListener("click",onClick);
    render();
  }
  function hud(){
    $("rpg-level").textContent="Level "+save.level+" · "+save.xp+" XP";
    $("rpg-renown").textContent=save.renown;
    $("rpg-coins").textContent=save.coins;
    $("rpg-cleared").textContent=save.completed.length;
    $("rpg-mastery").textContent=Object.values(save.skills).reduce((a,b)=>a+b,0);
    const cap=save.level*180;
    $("rpg-xp-label").textContent=save.xp+" / "+cap+" XP";
    $("rpg-xp-bar").style.width=Math.min(100,save.xp/cap*100)+"%";
  }
  function tabs(){document.querySelectorAll("[data-rpg-tab]").forEach(b=>b.classList.toggle("active",b.dataset.rpgTab===save.tab));}
  function portrait(a,large=false){return '<div class="rpg-portrait '+a.color+(large?' large':'')+'"><span>'+a.sigil+'</span><i></i></div>';}
  function renderCharacters(){
    const a=agent();
    return '<div class="rpg-character-layout"><div class="rpg-roster"><div class="rpg-subhead"><b>THE ROSTER</b><small>'+roster.length+' fictional guild characters</small></div>'+roster.map(x=>'<button class="rpg-character '+(x.id===a.id?'chosen':'')+'" data-character="'+x.id+'">'+portrait(x)+'<span><b>'+esc(x.name)+'</b><small>'+esc(x.className)+' · '+esc(x.dept)+'</small></span><i>›</i></button>').join("")+'</div><article class="rpg-character-sheet">'+portrait(a,true)+'<div class="rpg-character-meta"><span class="rpg-rank">✦ GUILD MEMBER</span><h3>'+esc(a.name)+'</h3><b>'+esc(a.className)+' · '+esc(a.role)+'</b><p>'+esc(a.bio)+'</p><div class="rpg-stat-grid"><div><small>DEPARTMENT</small><b>'+esc(a.dept)+'</b></div><div><small>PROFILE</small><b>Registered · demo</b></div><div><small>CLASS</small><b>'+esc(a.className)+'</b></div><div><small>SKILL POINTS</small><b>'+Object.values(save.skills).reduce((n,v)=>n+v,0)+'</b></div></div><div class="rpg-actions"><button class="rpg-primary" data-action="dialogue">Speak with '+esc(a.name)+'</button><button class="rpg-secondary" data-action="visit">Visit office</button></div><div class="rpg-dialogue" id="rpg-dialogue">'+(save.dialogue[a.id]?'<b>'+esc(a.name)+':</b> '+esc(save.dialogue[a.id]):'Select “Speak” to begin a conversation.')+'</div></div></div>';
  }
  function renderQuests(){
    return '<div class="rpg-section-intro"><div><h3>Quest board</h3><p>Campaign objectives produce local journal records and progression. Completing a quest does not execute external work.</p></div><span class="rpg-rank">'+save.completed.length+'/'+quests.length+' CLEARED</span></div><div class="rpg-quest-grid">'+quests.map(q=>{const done=save.completed.includes(q.id),accepted=save.accepted.includes(q.id);return '<article class="rpg-quest '+(done?'done':'')+'"><div class="rpg-quest-top"><span>'+esc(q.type.toUpperCase())+'</span><b>RANK '+q.rank+'</b></div><h4>'+esc(q.name)+'</h4><p>'+esc(q.desc)+'</p><ul>'+q.steps.map(s=>'<li>'+esc(s)+'</li>').join("")+'</ul><div class="rpg-quest-reward"><span>✦ '+q.xp+' XP · '+esc(q.reward)+'</span><b>'+(done?'CLEARED':accepted?'IN JOURNAL':'AVAILABLE')+'</b></div><button class="'+(done?'rpg-secondary':'rpg-primary')+'" data-quest="'+q.id+'" '+(done?'disabled':'')+'>'+(done?'Quest completed':accepted?'Complete quest':'Accept quest')+'</button></article>'}).join("")+'</div>';
  }
  function renderAcademy(){
    return '<div class="rpg-section-intro"><div><h3>Academy of disciplines</h3><p>Spend guild coins to unlock skill levels. Each unlock is a demo learning record, not proof of real-world competence.</p></div><span class="rpg-rank">SKILL TREE</span></div><div class="rpg-skill-grid">'+skillDefs.map(s=>{const lv=unlocked(s.id);return '<article class="rpg-skill"><span class="rpg-skill-icon">'+(lv?'✦':'◇')+'</span><small>'+esc(s.branch.toUpperCase())+'</small><h4>'+esc(s.name)+'</h4><p>'+esc(s.desc)+'</p><div class="rpg-skill-level">LEVEL '+lv+' <span>'+(lv?'✦'.repeat(Math.min(5,lv)):'UNTRAINED')+'</span></div><button class="rpg-secondary" data-skill="'+s.id+'" '+(save.coins<s.cost?'disabled':'')+'>Train · '+s.cost+' coins</button></article>'}).join("")+'</div>';
  }
  function renderGuild(){
    const mentor=roster.find(a=>a.id===save.mentor);
    return '<div class="rpg-section-intro"><div><h3>Guild hall & mentorship</h3><p>Mentorship is a proposed learning relationship. It does not grant authority or access.</p></div><span class="rpg-rank">FELLOWSHIP</span></div><div class="rpg-mentor-card"><div class="rpg-mentor-emblem">⚔</div><div><small>YOUR CURRENT MENTOR</small><h3>'+(mentor?esc(mentor.name):'No mentor selected')+'</h3><p>'+(mentor?esc(mentor.className)+' · '+esc(mentor.dept):'Choose a specialist to guide your learning path.')+'</p></div></div><div class="rpg-mentor-grid">'+roster.filter(a=>a.id!==save.selected).map(a=>'<article class="rpg-mentor-option">'+portrait(a)+'<div><b>'+esc(a.name)+'</b><small>'+esc(a.role)+'</small></div><button data-mentor="'+a.id+'">'+(save.mentor===a.id?'Selected':'Request mentorship')+'</button></article>').join("")+'</div><div class="rpg-note">Mentor requests are recorded in this browser only. In production, both participants and their permissions would need to be verified.</div>';
  }
  function renderCodex(){
    return '<div class="rpg-codex-grid"><article class="rpg-panel"><div class="rpg-subhead"><b>FIELD JOURNAL</b><small>'+save.notes.length+' entries</small></div><div class="rpg-journal">'+(save.notes.length?save.notes.map(n=>'<div><time>'+esc(n.at)+'</time><b>'+esc(n.title)+'</b><p>'+esc(n.detail)+'</p></div>').join(""):'<p>Your campaign notes will appear here as you explore.</p>')+'</div><div class="rpg-note-compose"><input id="rpg-note-input" maxlength="180" placeholder="Write a research question or field note"><button data-action="note">Record note</button></div></article><article class="rpg-panel"><div class="rpg-subhead"><b>INVENTORY</b><small>'+save.inventory.length+' items</small></div><div class="rpg-inventory">'+save.inventory.map(item=>'<button data-item="'+esc(item)+'" class="'+(save.equipped===item?'equipped':'')+'"><span>▣</span><b>'+esc(item)+'</b><small>'+(save.equipped===item?'EQUIPPED':'FIELD ITEM')+'</small></button>').join("")+'</div><div class="rpg-note">Equipment is cosmetic in this demo. It never changes permissions or security clearance.</div></article></div>';
  }
  function renderCouncil(){
    const policies=[["Least privilege","Agents receive only task-scoped permissions.","ACTIVE"],["Human authorization","Reserved actions require owner approval.","REQUIRED"],["Financial separation","Research may produce signals; no live execution.","LOCKED"],["Model independence","Institutional memory belongs to WI, not a model.","DESIGN RULE"],["Succession controls","Leadership does not transfer permissions automatically.","REQUIRED"]];
    return '<div class="rpg-section-intro"><div><h3>Institutional council</h3><p>Governance charter and review queue. This is a fictional policy simulator, not an authorization service.</p></div><span class="rpg-rank">GOVERNANCE</span></div><div class="rpg-policy-grid">'+policies.map(p=>'<article><small>CHARTER</small><h4>'+esc(p[0])+'</h4><p>'+esc(p[1])+'</p><b>'+esc(p[2])+'</b></article>').join("")+'</div><div class="rpg-panel rpg-approval"><div class="rpg-subhead"><b>PROPOSAL REGISTER</b><small>'+save.approvals.length+' proposals</small></div><p>Proposals are drafts only. They cannot change real permissions, Whetzy data, accounts or external services.</p><button class="rpg-primary" data-action="proposal">Create governance proposal</button>'+(save.approvals.length?save.approvals.map((p,i)=>'<div class="rpg-proposal"><b>'+esc(p.title)+'</b><small>'+esc(p.status)+' · '+esc(p.at)+'</small></div>').join(""):'')+'</div>';
  }
  function render(){
    hud();tabs();
    const view=save.tab==="characters"?renderCharacters():save.tab==="quests"?renderQuests():save.tab==="academy"?renderAcademy():save.tab==="guild"?renderGuild():save.tab==="codex"?renderCodex():renderCouncil();
    $("rpg-view").innerHTML=view;
  }
  function onClick(e){
    const t=e.target.closest("button");if(!t)return;
    if(t.dataset.rpgTab){save.tab=t.dataset.rpgTab;persist();render();return;}
    if(t.dataset.character){save.selected=t.dataset.character;persist();render();return;}
    if(t.dataset.quest){
      const q=quests.find(x=>x.id===t.dataset.quest);if(!q||save.completed.includes(q.id))return;
      if(!save.accepted.includes(q.id)){save.accepted.push(q.id);log("Quest accepted",q.name);render();return;}
      if(!confirm("Mark this fictional campaign quest as completed? A local journal entry and XP reward will be recorded."))return;
      save.completed.push(q.id);save.coins+=Math.max(10,Math.floor(q.xp/5));gain(q.xp,"Completed quest: "+q.name);save.inventory.push(q.reward);persist();render();return;
    }
    if(t.dataset.skill){
      const s=skillDefs.find(x=>x.id===t.dataset.skill);if(!s||save.coins<s.cost)return;
      save.coins-=s.cost;save.skills[s.id]=(save.skills[s.id]||0)+1;gain(15,"Academy training: "+s.name+" level "+save.skills[s.id]);persist();render();return;
    }
    if(t.dataset.mentor){save.mentor=t.dataset.mentor;const m=roster.find(x=>x.id===save.mentor);log("Mentorship request recorded","Requested "+m.name+" as a learning mentor.");gain(10,"Mentorship proposal submitted");render();return;}
    if(t.dataset.item){save.equipped=t.dataset.item;log("Equipment changed","Equipped "+save.equipped);render();return;}
    if(t.dataset.action==="dialogue"){
      const a=agent();const lines=["What should our institution optimize for?","Evidence before confidence. Every claim should carry provenance.","How do we grow without losing control?","By learning continuously, separating authority from expertise and reviewing outcomes."];
      const next=(save.dialogue[a.id]?2:0);save.dialogue[a.id]=lines[next]+" "+lines[next+1];log("Conversation","Spoke with "+a.name+": "+save.dialogue[a.id]);render();return;
    }
    if(t.dataset.action==="visit"){const a=agent();log("Office visited","Visited "+a.name+"'s department: "+a.dept+".");gain(5,"Exploration: "+a.dept);save.visited.push(a.dept);render();return;}
    if(t.dataset.action==="note"){const input=$("rpg-note-input");const v=input?.value.trim();if(!v)return;log("Field note",v);gain(3,"Recorded a field note");render();return;}
    if(t.dataset.action==="proposal"){
      const title=prompt("Name this governance proposal (draft only):");if(!title?.trim())return;
      save.approvals.unshift({title:title.trim().slice(0,100),status:"DRAFT · NOT AUTHORIZED",at:new Date().toLocaleString()});log("Governance proposal created",title.trim());render();return;
    }
  }
  document.addEventListener("DOMContentLoaded",mount);
  if(document.readyState!=="loading")mount();
})();