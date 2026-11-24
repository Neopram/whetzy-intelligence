(function(){
 "use strict";
 const project=(x,y,z=0,yaw=0)=>{const a=yaw*Math.PI/180,c=Math.cos(a),s=Math.sin(a),dx=x-500,dy=y-305,rx=500+dx*c-dy*s,ry=305+dx*s+dy*c;return {x:500+(rx-ry)*.48,y:58+(rx+ry)*.255-z};};
 const pts=a=>a.map(p=>point.x.toFixed(1)+","+point.y.toFixed(1)).join(" ");
 const poly=(a,cls)=>'<polygon class="'+cls+'" points="'+pts(a)+'"/>';
 const corners=(r,z=0,yaw=0)=>[project(r.x,r.y,z,yaw),project(r.x+r.w,r.y,z,yaw),project(r.x+r.w,r.y+r.h,z,yaw),project(r.x,r.y+r.h,z,yaw)];
 function room3d(room,agents,state,esc,shortId){
  const p=(x,y,z=0)=>project(x,y,z,state.cameraYaw||0);
  const base=corners(room,0,state.cameraYaw||0),top=corners(room,34,state.cameraYaw||0),walls=[];
  for(let i=0;i<4;i++){const j=(i+1)%4;walls.push(poly([base[i],base[j],top[j],top[i]],"iso-room-wall"+(i===0||i===3?" side":"")))}
  const center=p(room.x+room.w/2,room.y+room.h/2,35);
  const title='<text class="iso-room-title" x="'+center.x+'" y="'+(center.y-7)+'" text-anchor="middle">'+esc(room.name)+'</text><text class="iso-room-sub" x="'+center.x+'" y="'+(center.y+7)+'" text-anchor="middle">'+esc(room.sub)+'</text><text class="iso-room-count" x="'+center.x+'" y="'+(center.y+20)+'" text-anchor="middle">'+agents.length+' REGISTERED PROFILES</text>';
  const desks=agents.slice(0,8).map((a,i)=>{
   const col=i%3,row=Math.floor(i/3),point=p(room.x+room.w*.24+col*room.w*.24,room.y+room.h*.58+row*23,38);
   const live=!!(state.presence[a.id]&&Date.now()-Date.parse(state.presence[a.id].time||"")<((state.layout?.presence_stale_after_seconds||90)*1000)&&!state.connectionStale);
   const id=esc(a.id),name=esc(shortId(a.name)),offline=live?"":" iso-avatar-offline";
   return '<g data-kind="desk" data-id="'+id+'" tabindex="0" role="button" aria-label="Inspect workstation for '+esc(a.name)+'"><path class="iso-desk-side" d="M '+(point.x-15)+' '+(point.y+4)+' l 27 -7 v 5 l -27 7 z"/><path class="iso-desk-top" d="M '+(point.x-15)+' '+(point.y-1)+' l 27 -7 v 5 l -27 7 z"/><path class="iso-monitor" d="M '+(point.x-4)+' '+(point.y-7)+' l 9 -2 v -8 l -9 2 z"/><circle class="iso-monitor-glow" cx="'+(point.x+.5)+'" cy="'+(point.y-11)+'" r="1.5"/><g class="iso-agent-object" data-kind="agent" data-id="'+id+'" tabindex="0" role="button" aria-label="Inspect agent '+esc(a.name)+'"><ellipse cx="'+(point.x-18)+'" cy="'+(point.y+1)+'" rx="7" ry="3" fill="#07111d" opacity=".6"/><path class="iso-avatar-body'+offline+'" d="M '+(point.x-18)+' '+(point.y-1)+' q -7 5 -4 10 l 9 0 q 3 -6 -5 -10"/><circle class="iso-avatar-head'+offline+'" cx="'+(point.x-18)+'" cy="'+(point.y-5)+'" r="4.3"/><text x="'+(point.x-18)+'" y="'+(point.y-3.5)+'" text-anchor="middle" font-size="4" fill="#0b1a2a" font-weight="800">'+name+'</text></g></g>';
  }).join("");
  return '<g class="iso-room-object" data-kind="room" data-id="'+esc(room.id)+'" tabindex="0" role="button" aria-label="Inspect '+esc(room.name)+'">'+walls.join("")+poly(top,"iso-room-top "+esc(room.kind))+poly([p(room.x+room.w*.18,room.y+room.h*.18,34),p(room.x+room.w*.42,room.y+room.h*.18,34),p(room.x+room.w*.42,room.y+room.h*.22,34),p(room.x+room.w*.18,room.y+room.h*.22,34)],"iso-room-glass")+title+desks+"</g>";
 }
 function render({rooms,grouped,state,esc,shortId}){
  const floor=[project(0,0,0,state.cameraYaw||0),project(1000,0,0,state.cameraYaw||0),project(1000,610,0,state.cameraYaw||0),project(0,610,0,state.cameraYaw||0)],grid=[];
  for(let x=0;x<=1000;x+=100)grid.push('<path d="M '+pts([project(x,0,1,state.cameraYaw||0),project(x,610,1,state.cameraYaw||0)])+'"/>');
  for(let y=0;y<=610;y+=100)grid.push('<path d="M '+pts([project(0,y,1,state.cameraYaw||0),project(1000,y,1,state.cameraYaw||0)])+'"/>');
  const corridor=poly([project(0,185,2,state.cameraYaw||0),project(1000,185,2,state.cameraYaw||0),project(1000,205,2,state.cameraYaw||0),project(0,205,2,state.cameraYaw||0)],"iso-corridor")+poly([project(0,370,2,state.cameraYaw||0),project(1000,370,2,state.cameraYaw||0),project(1000,390,2,state.cameraYaw||0),project(0,390,2,state.cameraYaw||0)],"iso-corridor");
  return '<defs><linearGradient id="isoFloor" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#1b3049"/><stop offset="1" stop-color="#0c1726"/></linearGradient><filter id="isoShadow" x="-30%" y="-30%" width="160%" height="180%"><feGaussianBlur stdDeviation="9"/></filter></defs><path d="M '+pts(floor)+' Z" fill="#050b13" opacity=".55" transform="translate(0 12)" filter="url(#isoShadow)"/><polygon class="iso-ground" points="'+pts(floor)+'" fill="url(#isoFloor)"/><g class="iso-grid">'+grid.join("")+'</g>'+corridor+rooms.map(r=>room3d(r,grouped.get(r.id)||[],state,esc,shortId)).join("")+'<text class="iso-building-label" x="500" y="535" text-anchor="middle">'+esc(state.floor.toUpperCase())+' · ISOMETRIC HEADQUARTERS</text>';
 }
 window.WIOffice3D={render};
})();