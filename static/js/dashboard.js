let META=null, chartOptions={}, activeCharts=["line","pie","bar","count","histogram","scatter","heatmap","area","box","violin"];
const $=s=>document.querySelector(s);
const label=c=>(META.names&&META.names[c])||c.replaceAll("_"," ").replace(/\b\w/g,x=>x.toUpperCase());
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function selectHTML(id,items,value){return `<select id="${id}" class="filter-select">${items.map(x=>`<option value="${esc(x)}" ${x===value?"selected":""}>${esc(label(x))}</option>`).join("")}</select>`}
function buildFilters(){
 const host=$("#category-filters");
 host.innerHTML=(META.dropdowns||[]).map(c=>`<label class="field-label" for="filter-${c}">${esc(label(c))}</label>${selectHTML("filter-"+c,["All",...META.categories[c]],"All")}`).join("");
 if(META.date){$("#date-filter").innerHTML=`<label class="field-label">Arrival date</label><div class="date-row"><input class="date-input" id="date-from" type="date" value="${META.date[0]}" min="${META.date[0]}" max="${META.date[1]}"><input class="date-input" id="date-to" type="date" value="${META.date[1]}" min="${META.date[0]}" max="${META.date[1]}"></div>`}
 const r=META.default_range;if(r){const [min,max]=META.numbers[r];$("#range-filter").innerHTML=`<label class="field-label" for="range-col">Numeric range</label>${selectHTML("range-col",Object.keys(META.numbers),r)}<div class="range-values"><span id="range-min">${min.toLocaleString()}</span><span id="range-max">${max.toLocaleString()}</span></div><input class="range-input" id="range-min-input" type="range" min="${min}" max="${max}" value="${min}" step="${(max-min)/100||1}"><input class="range-input" id="range-max-input" type="range" min="${min}" max="${max}" value="${max}" step="${(max-min)/100||1}">`}
 const m=META.default_multi;if(m){$("#multi-filter").innerHTML=`<label class="field-label">Compare ${esc(label(m))}</label><div class="multi-box" id="multi-options">${META.categories[m].map(v=>`<label class="multi-option"><input type="checkbox" value="${esc(v)}"> ${esc(v)}</label>`).join("")}</div>`;$("#multi-filter").dataset.column=m}
}
function currentFilters(){
 const categories={};(META.dropdowns||[]).forEach(c=>{const v=$("#filter-"+c)?.value;if(v&&v!=="All")categories[c]=[v]});
 const from=$("#date-from")?.value,to=$("#date-to")?.value;
 const col=$("#range-col")?.value,min=Number($("#range-min-input")?.value),max=Number($("#range-max-input")?.value);
 const multiCol=$("#multi-filter").dataset.column, selected=[...document.querySelectorAll("#multi-options input:checked")].map(x=>x.value);
 return {search:$("#search").value,categories,date_from:from,date_to:to,range:col?{column:col,min,max}:{},multi:multiCol&&selected.length?{[multiCol]:selected}:{}};
}
function buildCharts(){
 const host=$("#charts");host.innerHTML="";
 META.charts.forEach((ch,i)=>{
  chartOptions[ch.id]={...ch.chosen};
  const card=document.createElement("article");card.className="chart-card"+(["line","heatmap"].includes(ch.id)?" wide":"");card.id="card-"+ch.id;
  const controls=Object.entries(ch.options).map(([key,kind])=>{
   const opts=kind==="number"?Object.keys(META.numbers):Object.keys(META.categories);
   const chosen=chartOptions[ch.id][key];
   return `<select data-chart="${ch.id}" data-key="${key}" aria-label="${key} for ${ch.id}">${kind.endsWith("?")?`<option value="">No grouping</option>`:""}${opts.map(x=>`<option value="${x}" ${x===chosen?"selected":""}>${esc(label(x))}</option>`).join("")}</select>`;
  }).join("");
  card.innerHTML=`<div class="chart-head"><div><div class="chart-title">${esc(ch.section)} · ${esc(ch.id[0].toUpperCase()+ch.id.slice(1))}</div><div class="chart-subtitle">Interactive view · Adjust fields to explore</div></div><div class="chart-controls">${controls}</div></div><div class="chart-body"><div class="chart-message">Loading visualization…</div></div><div class="chart-foot"><span>HOTEL BOOKING DATA</span><span>LIVE FILTER VIEW ↗</span></div>`;
  host.appendChild(card);
 });
 host.addEventListener("change",e=>{if(e.target.matches("select[data-chart]")){const {chart,key}=e.target.dataset;chartOptions[chart][key]=e.target.value||null;refresh()}});
}
let timer=null;function schedule(){clearTimeout(timer);timer=setTimeout(refresh,250)}
async function refresh(){
 if(!META)return;
 $("#result-count").textContent="Updating insights…";
 const payload={filters:currentFilters(),options:chartOptions,charts:activeCharts};
 try{
  const res=await fetch("/api/dashboard",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  const data=await res.json();if(!res.ok)throw Error(data.error||"Unable to load dashboard");
  $("#kpis").innerHTML=data.kpis.map((k,i)=>`<div class="kpi-card"><div class="kpi-top"><span>${esc(k.label)}</span><span class="kpi-icon">${esc(k.icon)}</span></div><div class="kpi-value">${esc(k.value)}</div><div class="kpi-hint">${esc(k.hint)}</div></div>`).join("");
  $("#result-count").textContent=`${Number(data.filtered_rows).toLocaleString()} records · Updated just now`;
  Object.entries(data.charts).forEach(([id,result])=>{const body=$("#card-"+id+" .chart-body");if(!body)return;body.innerHTML=result.image?`<img class="chart-image" alt="${esc(id)} chart" src="data:image/png;base64,${result.image}">`:`<div class="chart-message">${esc(result.message||"Chart unavailable")}</div>`});
 }catch(err){showNotice(err.message)}
}
function showNotice(msg){const n=$("#notice");n.textContent=msg;n.classList.remove("hidden")}
function initEvents(){
 $("#search").addEventListener("input",schedule);
 $("#filters").addEventListener("change",e=>{if(e.target.id==="range-col"){const [min,max]=META.numbers[e.target.value];$("#range-min-input").min=min;$("#range-min-input").max=max;$("#range-min-input").value=min;$("#range-max-input").min=min;$("#range-max-input").max=max;$("#range-max-input").value=max;$("#range-min").textContent=min.toLocaleString();$("#range-max").textContent=max.toLocaleString()}else if(e.target.id==="range-min-input"||e.target.id==="range-max-input"){let a=$("#range-min-input"),b=$("#range-max-input");if(+a.value>+b.value){if(e.target===a)b.value=a.value;else a.value=b.value}$("#range-min").textContent=(+a.value).toLocaleString();$("#range-max").textContent=(+b.value).toLocaleString()}schedule()});
 $("#reset").addEventListener("click",()=>{document.querySelectorAll("#filters select").forEach(s=>s.selectedIndex=0);if($("#date-from"))$("#date-from").value=META.date[0];if($("#date-to"))$("#date-to").value=META.date[1];if($("#range-min-input")){$("#range-min-input").value=$("#range-min-input").min;$("#range-max-input").value=$("#range-max-input").max}document.querySelectorAll("#multi-options input").forEach(x=>x.checked=false);$("#search").value="";refresh()});
 $("#refresh").addEventListener("click",refresh);$("#menuBtn").addEventListener("click",()=>$("#sidebar").classList.toggle("open"));
}
async function start(){
 $("#today").textContent=new Intl.DateTimeFormat("en",{month:"short",day:"numeric",year:"numeric"}).format(new Date());
 try{const r=await fetch("/api/meta");const m=await r.json();if(!r.ok)throw Error(m.error);META=m;buildFilters();buildCharts();initEvents();await refresh()}
 catch(e){showNotice("Dashboard setup needs attention: "+e.message+" Add the hotel booking CSV to the data folder, then restart the app.");$("#kpis").innerHTML="";$("#charts").innerHTML=`<div class="chart-card wide"><div class="chart-message">Dataset not found. See README.md for setup instructions.</div></div>`;$("#result-count").textContent="Waiting for dataset"}
}
start();
