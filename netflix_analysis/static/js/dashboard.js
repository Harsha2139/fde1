/* dashboard.js - page logic: API calls, KPIs, insights, explorer, data management */
const $=id=>document.getElementById(id),fmt=n=>Number(n).toLocaleString(),
 esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(url,opt){let r;try{r=await fetch(url,opt)}catch(e){showErr('Cannot reach the server. Is app.py running?');throw e}
 const j=await r.json().catch(()=>({error:'Unexpected server response'}));if(!r.ok||j.error){showErr(j.error||'Request failed');throw new Error(j.error)}$('err').style.display='none';return j}
function showErr(m){const e=$('err');e.style.display='block';e.innerHTML='<i class="fa-solid fa-triangle-exclamation"></i> '+esc(m)+' <a href="/dataset" style="color:#ff6b73;text-decoration:underline">Go to Data Management</a>'}
const fill=(id,label,vals)=>{$(id).innerHTML=`<option value="">${label}</option>`+vals.map(v=>`<option>${esc(v)}</option>`).join('')};
const insightHTML=a=>a.map(i=>`<div class="insight"><i class="fa-solid ${i.icon}"></i><h4>${i.title}</h4><p>${i.text}</p></div>`).join('');
$('burger').onclick=()=>$('sidebar').classList.toggle('open');
const PAGES={
 async index(){const d=await api('/api/overview');
  const k=[['Total Titles',d.total,'fa-clapperboard','/dataset'],['Movies',d.movies,'fa-film','/content-type'],['TV Shows',d.tv,'fa-tv','/content-type'],['Countries',d.countries,'fa-earth-americas','/countries'],['Genres',d.genres,'fa-masks-theater','/genres'],['Average Release Year',d.avg_year??'-','fa-calendar-days','/release-year']];
  $('kpis').innerHTML=k.map(([l,v,i,h])=>`<a class="kpi" href="${h}"><i class="fa-solid ${i}"></i><div class="l">${l}</div><div class="v" data-v="${Number.isInteger(v)?v:''}">${Number.isInteger(v)?0:v}</div><div class="s">${d.min_year?`Data range ${d.min_year}-${d.max_year}`:''}</div></a>`).join('');
  document.querySelectorAll('.v[data-v]').forEach(el=>{if(el.dataset.v==='')return;const t=+el.dataset.v,s=performance.now();(function f(n){const p=Math.min(1,(n-s)/900);el.textContent=fmt(Math.round(t*(1-Math.pow(1-p,3))));if(p<1)requestAnimationFrame(f)})(s)});
  CH.dashboard(d);$('ins').innerHTML=insightHTML(await api('/api/insights'))},
 async content_type(){CH.type(await api('/api/type'))},
 async genres(){const d=await api('/api/genres');fill('g_sel','Filter by genre: all genres',d.all);CH.genres(d);$('g_sel').onchange=async e=>CH.genres(await api('/api/genres?genre='+encodeURIComponent(e.target.value)))},
 async release_year(){CH.years(await api('/api/years'))},
 async countries(){const d=await api('/api/countries');CH.countries(d);fill('cc_a','Country A',d.names);fill('cc_b','Country B',d.names);$('cc_a').value=d.names.includes('United States')?'United States':'';$('cc_b').value=d.names.includes('India')?'India':'';
  const go=async()=>{if(!$('cc_a').value||!$('cc_b').value)return;const r=await api(`/api/compare?a=${encodeURIComponent($('cc_a').value)}&b=${encodeURIComponent($('cc_b').value)}`);
   $('cc_out').innerHTML=r.map(c=>`<div class="insight"><h4>${esc(c.country)}</h4><p><b>${fmt(c.total)}</b> titles &middot; ${fmt(c.movies)} movies &middot; ${fmt(c.tv)} TV shows<br>Average release year: <b>${c.avg_year??'-'}</b><br>Top genres: ${c.genres.map(g=>`${esc(g[0])} (${fmt(g[1])})`).join(', ')}</p></div>`).join('')};
  $('cc_go').onclick=go;go()},
 async ratings(){CH.ratings(await api('/api/ratings'))},
 async insights(){$('ins').innerHTML=insightHTML(await api('/api/insights'))},
 async explorer(){const o=await api('/api/options');fill('f_type','All types',o.types);fill('f_country','All countries',o.countries);fill('f_genre','All genres',o.genres);fill('f_rating','All ratings',o.ratings);
  $('f_from').placeholder='From '+o.year_min;$('f_to').placeholder='To '+o.year_max;
  const S={page:1,sort:'title',dir:'asc'};let t;
  const run=async()=>{const p=new URLSearchParams({q:$('f_q').value,type:$('f_type').value,country:$('f_country').value,genre:$('f_genre').value,rating:$('f_rating').value,year_from:$('f_from').value,year_to:$('f_to').value,sort:S.sort,dir:S.dir,page:S.page,size:$('f_size').value});
   const d=await api('/api/explorer?'+p);S.page=d.page;$('f_count').innerHTML=`<b>${fmt(d.total)}</b> titles match your filters`;
   $('f_body').innerHTML=d.rows.length?d.rows.map(r=>`<tr><td><b>${esc(r.title)}</b><div style="color:var(--mut);font-size:11px;margin-top:3px">${esc(r.genres)}</div></td><td><span class="tag ${r.type==='Movie'?'':'tv'}">${esc(r.type)}</span></td><td>${esc(r.director)}</td><td>${esc(r.country)}</td><td>${r.year??'-'}</td><td>${esc(r.rating)}</td><td>${esc(r.duration)}</td></tr>`).join(''):'<tr><td colspan="7" class="empty">No titles match. Try resetting the filters.</td></tr>';
   $('f_info').textContent=d.total?`Showing ${(d.page-1)*d.size+1}-${Math.min(d.page*d.size,d.total)} of ${fmt(d.total)}`:'No results';$('f_pg').textContent=`Page ${d.page} / ${d.pages}`;$('f_prev').disabled=d.page<=1;$('f_next').disabled=d.page>=d.pages;S.max=d.pages};
  const reset=()=>{S.page=1;run()};
  $('f_q').oninput=()=>{clearTimeout(t);t=setTimeout(reset,250)};['f_type','f_country','f_genre','f_rating','f_size'].forEach(i=>$(i).onchange=reset);['f_from','f_to'].forEach(i=>$(i).oninput=()=>{clearTimeout(t);t=setTimeout(reset,350)});
  $('f_prev').onclick=()=>{S.page--;run()};$('f_next').onclick=()=>{S.page++;run()};
  $('f_reset').onclick=()=>{['f_q','f_type','f_country','f_genre','f_rating','f_from','f_to'].forEach(i=>$(i).value='');S.sort='title';S.dir='asc';reset()};
  document.querySelectorAll('th.sort').forEach(th=>th.onclick=()=>{S.dir=S.sort===th.dataset.k&&S.dir==='asc'?'desc':'asc';S.sort=th.dataset.k;document.querySelectorAll('th.sort').forEach(x=>x.textContent=x.textContent.replace(/ [▲▼]$/,''));th.textContent+=S.dir==='asc'?' ▲':' ▼';reset()});run()},
 async dataset(msg){let d;try{d=await api('/api/dataset')}catch(e){$('d_file').textContent='No dataset loaded';return}
  if(msg)$('d_msg').innerHTML=`<div class="msg">${msg}</div>`;$('d_dedupe').checked=d.dedupe;
  $('d_file').textContent=`File: ${d.name} · ${fmt(d.rows)} rows · ${d.columns.length} columns`;
  $('d_cols').innerHTML=d.required.map(c=>`<div style="display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--line);font-size:13px"><span>${c}</span>${d.missing_columns.includes(c)?'<span class="bad"><i class="fa-solid fa-circle-xmark"></i> missing</span>':'<span class="ok"><i class="fa-solid fa-circle-check"></i> found</span>'}</div>`).join('');
  $('d_miss').innerHTML=d.missing.map(m=>`<div class="row"><div><span>${esc(m.column)}</span><b class="${m.missing?'warn':'ok'}">${fmt(m.missing)} (${m.pct}%)</b></div><div class="bar"><i style="width:${m.pct}%"></i></div></div>`).join('');
  $('d_sum').innerHTML=[['Rows in file',d.rows],['Duplicate rows (title + type + year)',d.duplicates],['Rows used for analysis',d.analysed],['Unknown / invalid ratings',d.unknown_ratings]].map(([l,v])=>`<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid var(--line);font-size:13px"><span>${l}</span><b>${fmt(v)}</b></div>`).join('')+'<p class="sub" style="margin-top:12px">Missing director, cast, country and rating become "Unknown" in the cleaned CSV.</p>';
  $('d_prev').innerHTML='<thead><tr>'+d.columns.map(c=>`<th>${esc(c)}</th>`).join('')+'</tr></thead><tbody>'+d.preview.map(r=>'<tr>'+d.columns.map(c=>`<td>${esc(r[c])}</td>`).join('')+'</tr>').join('')+'</tbody>'}
};
async function post(url,body){return api(url,{method:'POST',headers:body instanceof FormData?{}:{'Content-Type':'application/json'},body:body instanceof FormData?body:JSON.stringify(body||{})})}
function initDataset(){const f=$('file'),dr=$('drop');
 const up=async file=>{if(!file)return;const fd=new FormData();fd.append('file',file);try{const r=await post('/api/upload',fd);await PAGES.dataset(r.warnings.length?`<span class="warn">Loaded with warnings. Missing columns: ${r.warnings.join(', ')}</span>`:'<span class="ok">Uploaded and validated successfully.</span>')}catch(e){}};
 f.onchange=()=>up(f.files[0]);['dragover','dragenter'].forEach(e=>dr.addEventListener(e,x=>{x.preventDefault();dr.classList.add('over')}));['dragleave','drop'].forEach(e=>dr.addEventListener(e,x=>{x.preventDefault();dr.classList.remove('over')}));dr.addEventListener('drop',e=>up(e.dataTransfer.files[0]));
 $('d_dedupe').onchange=async e=>{await post('/api/settings',{dedupe:e.target.checked});PAGES.dataset('Duplicates '+(e.target.checked?'removed from':'included in')+' analysis.')};
 $('d_reset').onclick=async()=>{await post('/api/reset');PAGES.dataset('Default dataset restored.')}}
const pg=document.body.dataset.page;if(pg==='dataset')initDataset();PAGES[pg]().catch(()=>{});
