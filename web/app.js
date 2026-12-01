const $=s=>document.querySelector(s);
const money=n=>n==null?"—":new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:2}).format(n);
const esc=value=>String(value??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
async function api(path,options={}){const r=await fetch(path,{headers:{"Content-Type":"application/json"},...options});const body=await r.json().catch(()=>({detail:r.statusText}));if(!r.ok)throw new Error(body.detail||"Request failed");return body}
function message(s){$("#form-message").textContent=s}
async function loadDomains(){
 const rows=await api("/domains");$("#domain-count").textContent=rows.length;
 const evaluated=await Promise.all(rows.map(async d=>{try{return [d.name,await api("/domains/"+encodeURIComponent(d.name)+"/valuation")]}catch{return [d.name,null]}}));
 const values=new Map(evaluated);
 $("#domain-rows").innerHTML=rows.length?rows.map(d=>{const v=values.get(d.name);const band=v?money(v.low_usd)+" – "+money(v.high_usd):"Unavailable";return '<tr><td><span class="domain-link">'+esc(d.name)+'</span></td><td>'+money(d.asking_price_usd)+'</td><td>'+band+'</td><td><span class="tag low">VERY LOW</span></td><td><a class="read-btn" href="/docs">Research ↗</a></td></tr>'}).join(""):'<tr><td colspan="5" class="empty">No domains yet. Add the first domain above.</td></tr>';
 $("#agent-domain").innerHTML='<option value="">Select a domain</option>'+rows.map(d=>'<option value="'+esc(d.name)+'">'+esc(d.name)+'</option>').join("");
 $("#watch-domain").innerHTML='<option value="">Select a domain</option>'+rows.map(d=>'<option value="'+esc(d.name)+'">'+esc(d.name)+'</option>').join("");
}
async function loadWatchlist(){const rows=await api("/watchlist");$("#watch-items").innerHTML=rows.length?rows.map(x=>'<div class="list-item"><div><strong>'+esc(x.domain)+'</strong><small>Buy target: '+money(x.target_buy_price_usd)+' · Sell target: '+money(x.target_sell_price_usd)+'</small></div><span class="tag">'+(x.active?"ACTIVE":"PAUSED")+'</span></div>').join(""):'<p class="empty">No watch rules configured.</p>'}
async function loadNotifications(){const rows=await api("/notifications");const unread=rows.filter(x=>!x.is_read);$("#unread-count").textContent=unread.length;$("#alert-count").textContent=unread.length;$("#notification-items").innerHTML=rows.length?rows.map(x=>'<div class="list-item"><div><strong>'+esc(x.title)+'</strong><small>'+esc(x.body)+'</small></div>'+(x.is_read?'<span class="tag">READ</span>':'<button class="read-btn" data-read="'+Number(x.id)+'">Mark read</button>')+'</div>').join(""):'<p class="empty">No alerts yet. Price triggers appear here after evaluation.</p>'}
async function loadConnectors(){
 const data=await api("/connectors");const items=data.connectors;
 const names={demo:"Synthetic fixtures",godaddy_auctions:"GoDaddy Auctions",afternic:"Afternic",sedo:"Sedo",atom:"Atom"};
 $("#connector-items").innerHTML=items.map(x=>'<div class="connector-row"><div><strong>'+esc(names[x.name]||x.name)+'</strong><small>'+esc(x.mode)+'</small></div><span class="tag '+(x.configured?"":"low")+'">'+(x.configured?"CONFIGURED":"NOT CONNECTED")+'</span></div>').join("");
 $("#godaddy-form").hidden=!items.some(x=>x.name==="godaddy_auctions"&&x.configured);
 $("#afternic-form").hidden=!items.some(x=>x.name==="afternic"&&x.configured);
 $("#sedo-form").hidden=!items.some(x=>x.name==="sedo"&&x.configured);
}
async function refresh(){try{await Promise.all([loadDomains(),loadWatchlist(),loadNotifications(),loadConnectors()])}catch(e){message(e.message)}}
$("#domain-form").addEventListener("submit",async e=>{e.preventDefault();try{const p=$("#asking-price").value;await api("/domains",{method:"POST",body:JSON.stringify({name:$("#domain-name").value,asking_price_usd:p===""?null:Number(p)})});message("Domain added to portfolio.");e.target.reset();await refresh()}catch(err){message(err.message)}});
$("#watch-form").addEventListener("submit",async e=>{e.preventDefault();try{const p=$("#target-buy").value;await api("/watchlist",{method:"POST",body:JSON.stringify({domain:$("#watch-domain").value,target_buy_price_usd:p===""?null:Number(p)})});e.target.reset();message("Watch rule saved.");await loadWatchlist()}catch(err){message(err.message)}});
$("#refresh").addEventListener("click",async()=>{try{await api("/alerts/evaluate");await refresh();message("Portfolio and alert checks refreshed.")}catch(e){message(e.message)}});
let browserAlertTimer=null;
async function pollBrowserAlerts(){try{const rows=await api("/notifications");const fresh=rows.filter(x=>!x.is_read&&Number(x.id)>window.sentinelLastNotificationId);for(const item of fresh){new Notification(item.title,{body:item.body,tag:"sentinel-"+item.id});}if(rows.length){window.sentinelLastNotificationId=Math.max(window.sentinelLastNotificationId,...rows.map(x=>Number(x.id)));}}catch{}}
$("#enable-notifications").addEventListener("click",async()=>{if(!("Notification" in window)){message("This browser does not support notifications.");return;}const permission=await Notification.requestPermission();if(permission==="granted"){const rows=await api("/notifications");window.sentinelLastNotificationId=rows.reduce((m,x)=>Math.max(m,Number(x.id)),0);if(browserAlertTimer)clearInterval(browserAlertTimer);browserAlertTimer=setInterval(pollBrowserAlerts,60000);message("Browser alerts enabled while this app is open. Background push is not configured.");$("#enable-notifications").textContent="Device alerts enabled";}else{message("Notification permission was not granted. In-app alerts remain available.");}});
$("#notification-items").addEventListener("click",async e=>{const b=e.target.closest("[data-read]");if(!b)return;try{await api("/notifications/"+Number(b.dataset.read)+"/read",{method:"POST"});await loadNotifications()}catch(err){message(err.message)}});
if("serviceWorker" in navigator){navigator.serviceWorker.register("/service-worker.js").catch(()=>{});}
refresh();

$("#refresh-connectors").addEventListener("click",async()=>{try{await loadConnectors();message("Marketplace connection states refreshed.")}catch(e){message(e.message)}});
$("#godaddy-form").addEventListener("submit",async e=>{e.preventDefault();try{const domains=$("#godaddy-domains").value.split(",").map(x=>x.trim()).filter(Boolean);const r=await api("/connectors/godaddy/availability",{method:"POST",body:JSON.stringify({domains})});message("GoDaddy read-only check completed: "+r.results_saved+" records saved.");await refresh()}catch(err){message(err.message)}});
$("#afternic-form").addEventListener("submit",async e=>{e.preventDefault();try{const limit=Number($("#afternic-limit").value);const r=await api("/connectors/afternic/portfolio-sync?limit="+limit,{method:"POST"});message("Afternic read-only sync completed: "+r.results_saved+" records saved.");await refresh()}catch(err){message(err.message)}});
$("#sedo-form").addEventListener("submit",async e=>{e.preventDefault();try{const q=$("#sedo-query").value;const r=await api("/connectors/sedo/search?q="+encodeURIComponent(q),{method:"POST"});message("Sedo search completed: "+r.results_saved+" records saved.");await refresh()}catch(err){message(err.message)}});

async function runAgentReport(kind){
 const domain=$("#agent-domain").value;
 if(!domain){message("Select a domain first.");return;}
 const box=$("#agent-report");box.innerHTML='<p class="empty">Analyzing stored evidence…</p>';
 try{
  const report=await api("/agent/"+kind+"/"+encodeURIComponent(domain));
  if(kind==="analyze"){
   const e=report.evidence,v=report.valuation,s=report.strategy;
   box.innerHTML='<div class="agent-summary"><div><small>VERIFIED SALES</small><strong>'+e.completed_sales_usd+'</strong></div><div><small>ESTIMATED VALUE</small><strong>'+money(v.estimated_value_usd)+'</strong></div><div><small>CONFIDENCE</small><strong>'+esc(v.confidence.toUpperCase())+'</strong></div></div><p><b>Decision:</b> '+esc(report.decision)+' · '+esc(s.recommendation)+'</p><p><b>Buy target:</b> '+money(s.buy_target_usd)+' &nbsp; <b>Sell target:</b> '+money(s.sell_target_usd)+'</p><p><b>Evidence:</b> '+e.total_non_synthetic_records+' real records; '+e.asking_prices_usd+' asks; '+e.current_bids_usd+' bids; '+e.completed_sales_usd+' completed sales</p><ul>'+report.warnings.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul><p class="muted small">Baseline heuristic: '+money(v.baseline_heuristic_usd)+' · '+esc(v.basis)+' · no live action</p>';
  }else{
   box.innerHTML='<p><b>Trend status:</b> '+esc(report.status)+'</p><p><b>Direction:</b> '+esc(report.direction)+' · <b>Projected price:</b> '+money(report.forecast_usd)+' · <b>Confidence:</b> '+esc(report.confidence)+'</p><p class="muted small">'+esc((report.limitations||[]).join(" "))+'</p>';
  }
 }catch(err){box.innerHTML='<p class="empty">'+esc(err.message)+'</p>';}
}
$("#run-agent").addEventListener("click",()=>runAgentReport("analyze"));
$("#run-forecast").addEventListener("click",()=>runAgentReport("forecast"));

async function loadLocalModelStatus(){
 try{
  const status=await api("/agent/local-model/status");
  const button=$("#run-local-model");
  button.disabled=!status.enabled;
  button.textContent=status.enabled?"Ask local model · "+status.model:"Local model disabled · configure Ollama";
 }catch{ $("#run-local-model").disabled=true; }
}
$("#run-local-model").addEventListener("click",async()=>{
 const domain=$("#agent-domain").value;
 if(!domain){message("Select a domain first.");return;}
 const box=$("#agent-report");box.innerHTML='<p class="empty">Requesting local model commentary…</p>';
 try{
  const result=await api("/agent/local-model/analyze/"+encodeURIComponent(domain),{method:"POST"});
  const a=result.analysis;
  box.innerHTML='<p><b>Local model:</b> '+esc(result.model)+' · ADVISORY ONLY</p><p>'+esc(a.summary)+'</p><p><b>Risks</b></p><ul>'+a.risks.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul><p><b>Missing evidence</b></p><ul>'+a.missing_evidence.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul><p><b>Manual checks</b></p><ul>'+a.manual_checks.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul><p><b>Recommendation:</b> '+esc(a.recommendation)+' · Human review required.</p>';
 }catch(err){box.innerHTML='<p class="empty">'+esc(err.message)+'</p>';}
});
loadLocalModelStatus();
