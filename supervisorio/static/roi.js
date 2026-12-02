"use strict";
(()=>{
 const $=id=>document.getElementById(id), main=$('conteudo'), canvas=$('roi-canvas'), ctx=canvas.getContext('2d');
 const img=new Image(), inputs=['rx','ry','rw','rh'].map($); let rect=null, start=null, meta=null, captured=false, changed=false;
 const msg=t=>$('roi-msg').textContent=t;
 function estadoROI(texto, classe) {
  const estado=$('roi-state');
  if(estado.textContent!==texto)estado.textContent=texto;
  estado.className='status '+classe;
 }
 const clamp=v=>Math.max(0,Math.min(1,v));
 const valid=r=>r&&r.every(Number.isFinite)&&r[0]>=0&&r[1]>=0&&r[2]>=.08&&r[3]>=.08&&r[0]+r[2]<=1.00000001&&r[1]+r[3]<=1.00000001;
 function buttons(){ $('roi-save').disabled=!(meta?.editar&&captured&&valid(rect)); }
 function render(sync=true){
  if(captured){ctx.drawImage(img,0,0,canvas.width,canvas.height);if(valid(rect)){const [x,y,w,h]=rect.map((v,i)=>v*(i%2?canvas.height:canvas.width));ctx.strokeStyle='#35ed9a';ctx.lineWidth=3;ctx.strokeRect(x,y,w,h);ctx.fillStyle='rgba(0,0,0,.28)';ctx.fillRect(0,0,canvas.width,y);ctx.fillRect(0,y,x,h);ctx.fillRect(x+w,y,canvas.width-x-w,h);ctx.fillRect(0,y+h,canvas.width,canvas.height-y-h);}}
  if(sync)inputs.forEach((e,i)=>e.value=rect?Number((rect[i]*100).toFixed(3)):'');buttons();
 }
 async function status() {
  try {
   const resposta=await fetch('/api/roi',{cache:'no-store',signal:AbortSignal.timeout(5000)});
   if(!resposta.ok)throw Error('HTTP '+resposta.status);
   meta=await resposta.json();
   estadoROI(meta.editar?'Calibração liberada (modo manual, Serial desligada).':
    'Calibração bloqueada. Inicie a IA em modo manual, com a Serial desligada, e aguarde a imagem.',
    meta.editar?'online':'offline');
   const aplicada=meta.aplicada?'ROI ativa. Dentro: '+(meta.dentro??'—')+' · Fora: '+(meta.fora??'—')+' · Borda: '+(meta.borda??'—'):
    'Nenhuma ROI ativa nesta sessão.';
   const pendente=meta.salva&&JSON.stringify(meta.salva)!==JSON.stringify(meta.aplicada);
   $('roi-applied').textContent=aplicada+(pendente?' Área salva. Reinicie a IA para aplicar.':'')+
    (meta.erro?' Erro: '+meta.erro:'');
   if(!changed&&meta.salva){rect=['x','y','w','h'].map(k=>meta.salva[k]);render();}
  }catch(e){
   meta=null;
   estadoROI('Estado da calibração indisponível.', 'falha');
   $('roi-applied').textContent='Sem confirmação da ROI aplicada.';
  }finally{
   buttons();
  }
 }
 async function consultarPeriodicamente() {
  await status();
  setTimeout(consultarPeriodicamente,1500);
 }
 $('roi-capture').onclick=()=>{img.onload=()=>{captured=true;canvas.hidden=false;canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;render();msg('Imagem congelada. Desenhe a área desejada.');};img.onerror=()=>{captured=false;canvas.hidden=true;buttons();msg('Imagem indisponível. Inicie a inferência.');};img.src='/api/video/frame?t='+Date.now();};
 function point(e){let b=canvas.getBoundingClientRect();return [clamp((e.clientX-b.left)/b.width),clamp((e.clientY-b.top)/b.height)];}
 function drag(e){let p=point(e);rect=[Math.min(start[0],p[0]),Math.min(start[1],p[1]),Math.abs(p[0]-start[0]),Math.abs(p[1]-start[1])];changed=true;render();}
 canvas.onpointerdown=e=>{if(!captured)return;start=point(e);canvas.setPointerCapture(e.pointerId);};canvas.onpointermove=e=>{if(start)drag(e);};canvas.onpointerup=e=>{if(start)drag(e);start=null;};canvas.onpointercancel=()=>{start=null;};
 inputs.forEach(e=>e.oninput=()=>{rect=inputs.map(i=>i.value===''?NaN:Number(i.value)/100);changed=true;render(false);});
 $('roi-reset').onclick=()=>{rect=null;changed=true;render();msg('Seleção limpa (configuração salva não foi alterada).');};
 $('roi-save').onclick=async()=>{if(!meta?.editar||!captured||!valid(rect))return;try{const [x,y,w,h]=rect;const r=await fetch('/api/roi',{method:'POST',headers:{'Content-Type':'application/json','X-ROI-Token':main.dataset.token},body:JSON.stringify({x,y,w,h,aspecto:canvas.width/canvas.height})});const d=await r.json();if(!r.ok)throw Error(d.erro||'HTTP '+r.status);changed=false;msg(d.mensagem);await status();}catch(e){msg('Falha ao salvar: '+e.message);}};
 consultarPeriodicamente();
})();
