/* charts.js - Chart.js helpers and chart renderers (data comes from the Flask API) */
const RED='#e50914',WHITE='#f5f5f1',PAL=['#e50914','#ff5a5f','#b20710','#f5f5f1','#8c8c8c','#ff8a65','#564d4d','#db0a40','#ffb74d','#6d6d6d','#c62828'];
Chart.defaults.color='#b3b3b3';Chart.defaults.borderColor='rgba(255,255,255,.07)';Chart.defaults.font.family="'Segoe UI',system-ui,sans-serif";
Chart.defaults.maintainAspectRatio=false;Chart.defaults.animation.duration=900;
const L=p=>p.map(x=>x[0]),V=p=>p.map(x=>x[1]);
const CH={inst:{},
 mk(id,cfg){if(this.inst[id])this.inst[id].destroy();const el=document.getElementById(id);if(el)this.inst[id]=new Chart(el,cfg)},
 pie(id,labels,data,type='doughnut',colors){this.mk(id,{type,data:{labels,datasets:[{data,backgroundColor:colors||PAL,borderColor:'#181818',borderWidth:2}]},options:{plugins:{legend:{position:'bottom',labels:{boxWidth:12}},tooltip:{callbacks:{label:c=>` ${c.label}: ${c.parsed.toLocaleString()} (${(c.parsed/c.dataset.data.reduce((a,b)=>a+b,0)*100).toFixed(1)}%)`}}}}})},
 bar(id,labels,sets,o={}){this.mk(id,{type:'bar',data:{labels,datasets:sets.map((s,i)=>({backgroundColor:sets.length>1?[RED,WHITE][i]:RED,borderRadius:4,...s}))},options:{indexAxis:o.h?'y':'x',plugins:{legend:{display:sets.length>1}},scales:{x:{stacked:!!o.stack,grid:{display:!o.h}},y:{stacked:!!o.stack,beginAtZero:true}}}})},
 line(id,labels,sets){this.mk(id,{type:'line',data:{labels,datasets:sets.map(s=>({borderColor:s.color||RED,backgroundColor:(s.color||RED)+'33',fill:true,tension:.35,pointRadius:2,borderWidth:2.5,...s}))},options:{interaction:{mode:'index',intersect:false},plugins:{legend:{display:sets.length>1}},scales:{y:{beginAtZero:true}}}})},
 dashboard(d){this.pie('d_type',L(d.types),V(d.types),'doughnut',[RED,WHITE]);this.line('d_year',d.years,[{label:'Titles',data:d.year_totals}]);
  this.bar('d_genre',L(d.top_genres),[{label:'Titles',data:V(d.top_genres)}],{h:true});this.bar('d_country',L(d.top_countries),[{label:'Titles',data:V(d.top_countries),backgroundColor:WHITE}],{h:true})},
 type(d){this.pie('t_pie',L(d.types),V(d.types),'pie',[RED,WHITE]);this.bar('t_bar',L(d.types),[{label:'Titles',data:V(d.types),backgroundColor:[RED,WHITE]}]);
  const tot=V(d.types).reduce((a,b)=>a+b,0)||1;document.getElementById('t_pct').innerHTML=d.types.map(([n,v],i)=>`<div class="row"><div><span>${n}</span><b>${v.toLocaleString()} &middot; ${d.pct[i][1]}%</b></div><div class="bar"><i style="width:${v/tot*100}%"></i></div></div>`).join('');
  const y=d.by_year;this.line('t_year',y.years,[{label:'Movies',data:y.movies},{label:'TV Shows',data:y.tv,color:WHITE}])},
 genres(d){this.bar('g_top',L(d.top),[{label:'Titles',data:V(d.top)}],{h:true});this.pie('g_dist',L(d.dist),V(d.dist));
  this.bar('g_movie',L(d.movie),[{label:'Movie titles',data:V(d.movie)}],{h:true});this.bar('g_tv',L(d.tv),[{label:'TV titles',data:V(d.tv),backgroundColor:WHITE}],{h:true});
  const s=d.selected,box=document.getElementById('g_sel_box'),info=document.getElementById('g_info');box.style.display=s?'grid':'none';info.style.display=s?'inline-block':'none';
  if(s){info.innerHTML=`<b>${s.genre}</b>: ${s.total.toLocaleString()} titles &middot; top countries: ${s.top_countries.map(x=>x[0]).join(', ')}`;this.line('g_s_year',s.by_year.years,[{label:'Movies',data:s.by_year.movies},{label:'TV Shows',data:s.by_year.tv,color:WHITE}]);this.pie('g_s_type',L(s.types),V(s.types),'pie',[RED,WHITE])}},
 years(d){const Y=d.years;this.bar('y_all',Y,[{label:'Movies',data:d.movies},{label:'TV Shows',data:d.tv,backgroundColor:WHITE}],{stack:true});let c=0;
  this.line('y_cum',Y,[{label:'Cumulative titles',data:d.total.map(v=>c+=v)}]);this.line('y_movie',Y,[{label:'Movies',data:d.movies}]);this.line('y_tv',Y,[{label:'TV Shows',data:d.tv,color:WHITE}]);
  this.bar('y_added',L(d.added).map(Number),[{label:'Titles added',data:V(d.added)}]);
  document.getElementById('peak').innerHTML=d.peak.map(([y,c],i)=>`<div class="kpi"><i class="fa-solid fa-trophy"></i><div class="l">#${i+1} busiest year</div><div class="v">${y}</div><div class="s">${c.toLocaleString()} titles released</div></div>`).join('')},
 NAMEFIX:{'United States':'United States of America','Czech Republic':'Czechia','Bosnia and Herzegovina':'Bosnia and Herz.','Dominican Republic':'Dominican Rep.','Democratic Republic of the Congo':'Dem. Rep. Congo','Ivory Coast':"Côte d'Ivoire",'Eswatini':'eSwatini','North Macedonia':'Macedonia','Central African Republic':'Central African Rep.','Equatorial Guinea':'Eq. Guinea','South Sudan':'S. Sudan','Solomon Islands':'Solomon Is.'},
 async countries(d){this.bar('c_top',d.labels,[{label:'Titles',data:V(d.top)}],{h:true});this.pie('c_dist',d.labels,V(d.top));
  this.bar('c_movie',d.labels,[{label:'Movies',data:d.movies}],{h:true});this.bar('c_tv',d.labels,[{label:'TV Shows',data:d.tv,backgroundColor:WHITE}],{h:true});
  try{const topo=await (await fetch('/static/vendor/world-110m.json')).json();const f=ChartGeo.topojson.feature(topo,topo.objects.countries).features.filter(x=>x.properties.name!=='Antarctica');
   const names=new Set(f.map(x=>x.properties.name)),val=new Map();let un=0;d.map.forEach(([k,v])=>{const n=this.NAMEFIX[k]||k;names.has(n)?val.set(n,v):un+=v});
   this.mk('c_map',{type:'choropleth',data:{labels:f.map(x=>x.properties.name),datasets:[{label:'Titles',outline:f,data:f.map(x=>({feature:x,value:val.get(x.properties.name)||0}))}]},options:{showOutline:false,plugins:{legend:{display:false}},scales:{projection:{axis:'x',projection:'equalEarth'},color:{axis:'x',quantize:6,interpolate:v=>`rgba(229,9,20,${.15+Math.sqrt(v)*.85})`,legend:{position:'bottom-right',align:'right'}}}}});
   document.getElementById('mapnote').textContent='Titles per country (darker = more).'+(un?` ${un.toLocaleString()} country credits have no polygon on the map (small states, historical names).`:'')}
  catch(e){document.getElementById('mapnote').textContent='Map unavailable: '+e.message}},
 ratings(d){this.bar('r_dist',d.labels,[{label:'Titles',data:V(d.dist)}]);this.bar('r_cmp',d.labels,[{label:'Movies',data:d.movies},{label:'TV Shows',data:d.tv}]);
  this.pie('r_movie',L(d.movie_top),V(d.movie_top));this.pie('r_tv',L(d.tv_top),V(d.tv_top))}
};
