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
 $("#watch-domain").innerHTML='<option value="">Select a domain</option>'+rows.map(d=>'<option value="'+esc(d.name)+'">'+esc(d.name)+'</option>').join("");
}
async function loadWatchlist(){const rows=await api("/watchlist");$("#watch-items").innerHTML=rows.length?rows.map(x=>'<div class="list-item"><div><strong>'+esc(x.domain)+'</strong><small>Buy target: '+money(x.target_buy_price_usd)+' · Sell target: '+money(x.target_sell_price_usd)+'</small></div><span class="tag">'+(x.active?"ACTIVE":"PAUSED")+'</span></div>').join(""):'<p class="empty">No watch rules configured.</p>'}
async function loadNotifications(){const rows=await api("/notifications");const unread=rows.filter(x=>!x.is_read);$("#unread-count").textContent=unread.length;$("#alert-count").textContent=unread.length;$("#notification-items").innerHTML=rows.length?rows.map(x=>'<div class="list-item"><div><strong>'+esc(x.title)+'</strong><small>'+esc(x.body)+'</small></div>'+(x.is_read?'<span class="tag">READ</span>':'<button class="read-btn" data-read="'+Number(x.id)+'">Mark read</button>')+'</div>').join(""):'<p class="empty">No alerts yet. Price triggers appear here after evaluation.</p>'}
async function refresh(){try{await Promise.all([loadDomains(),loadWatchlist(),loadNotifications()])}catch(e){message(e.message)}}
$("#domain-form").addEventListener("submit",async e=>{e.preventDefault();try{const p=$("#asking-price").value;await api("/domains",{method:"POST",body:JSON.stringify({name:$("#domain-name").value,asking_price_usd:p===""?null:Number(p)})});message("Domain added to portfolio.");e.target.reset();await refresh()}catch(err){message(err.message)}});
$("#watch-form").addEventListener("submit",async e=>{e.preventDefault();try{const p=$("#target-buy").value;await api("/watchlist",{method:"POST",body:JSON.stringify({domain:$("#watch-domain").value,target_buy_price_usd:p===""?null:Number(p)})});e.target.reset();message("Watch rule saved.");await loadWatchlist()}catch(err){message(err.message)}});
$("#refresh").addEventListener("click",async()=>{try{await api("/alerts/evaluate");await refresh();message("Portfolio and alert checks refreshed.")}catch(e){message(e.message)}});
$("#enable-notifications").addEventListener("click",async()=>{if(!("Notification" in window)){message("This browser does not support notifications.");return;}const permission=await Notification.requestPermission();if(permission==="granted"){message("Browser notifications enabled while this app is open.");$("#enable-notifications").textContent="Device alerts enabled";}else{message("Notification permission was not granted. In-app alerts remain available.");}});
$("#notification-items").addEventListener("click",async e=>{const b=e.target.closest("[data-read]");if(!b)return;try{await api("/notifications/"+Number(b.dataset.read)+"/read",{method:"POST"});await loadNotifications()}catch(err){message(err.message)}});
if("serviceWorker" in navigator){navigator.serviceWorker.register("/service-worker.js").catch(()=>{});}
refresh();
