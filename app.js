(() => {
  'use strict';
  const $=id=>document.getElementById(id), core=globalThis.CareMatch, model=globalThis.CareMatchModel;
  const starter=[
    {id:1,name:'Miso',species:'Cat',age:0,care:0,route:0,priority:2,goal:260,raised:70,matched:0,tint:'',need:'Foster food and litter',shelter:'Rainleaf Rescue',icon:'cat'},
    {id:2,name:'Pandan',species:'Dog',age:3,care:1,route:1,priority:2,goal:520,raised:120,matched:0,tint:'clay',need:'Veterinary transport and recovery care',shelter:'Good Trail Animal Aid',icon:'dog'},
    {id:3,name:'Boba',species:'Cat',age:2,care:1,route:1,priority:2,goal:360,raised:85,matched:0,tint:'sky',need:'Medication and follow-up care',shelter:'Rainleaf Rescue',icon:'cat'},
  ];
  let state,filt='All',current,returnFocus,toastTimer;
  const reset=()=>({pool:core.START,campaigns:starter.map(p=>({...p}))});
  const rm=(v,dec=0)=>`RM ${v.toLocaleString('en-MY',{maximumFractionDigits:dec,minimumFractionDigits:dec})}`;
  const pct=v=>`${(v*100).toFixed(1)}%`;
  const rows=(pairs)=>`<div class="metric-rows">${pairs.map(([k,v])=>`<div><span>${k}</span><strong>${v}</strong></div>`).join('')}</div>`;
  const art = {
    cat:'<path d="M36 91Q24 80 25 60L32 24Q47 22 67 48Q92 39 115 47Q132 23 147 20L155 61Q156 83 137 94Q122 107 98 105Q55 110 36 91Z" fill="currentColor" stroke="#39352c" stroke-width="3"/><path d="M36 33l16 17-18 9zM145 30l-16 19 20 9z" fill="#f4bb93"/><path d="M53 71q6-8 12 0m47 0q6-8 12 0m-43 9q7-4 14 0l-7 5zm7 5q-5 8-11 6m11-6q6 8 11 6m-45-9-29-5m28 13-31 2m103-10 30-5m-29 13 32 2" fill="none" stroke="#39352c" stroke-width="2" stroke-linecap="round"/>',
    dog:'<path d="M46 100Q32 76 41 51 54 28 91 28q37 1 52 25 12 24-4 44-15 13-47 12-32 1-46-9Z" fill="#e4b480" stroke="#39352c" stroke-width="3"/><path d="M61 33Q25 35 25 67q0 19 13 18 11-1 14-21m64-30q36 1 42 27 4 16-8 22-12 5-20-17" fill="currentColor" stroke="#39352c" stroke-width="3"/><path d="M64 67h1m50 0h1m-31 12q7-5 14 0l-7 6zm7 6q-6 9-12 5m12-5q6 9 12 5" fill="none" stroke="#39352c" stroke-width="3" stroke-linecap="round"/>'
  };
  function draw(){
    $('pool-amount').textContent=rm(state.pool);
    $('pool-meter').value=core.START-state.pool;
    const list=core.order(state.campaigns.filter(p=>filt==='All'||p.species===filt),$('rank-toggle').checked,model);
    $('campaign-list').innerHTML=list.map(p=>`<article class="card" data-id="${p.id}"><div class="card-art ${p.tint}" aria-hidden="true"><svg viewBox="0 0 180 110"><path d="M8 87l7-7m-5 13-8 2m161-37 5-10m0 17 9-1" stroke="#a84236" fill="none" stroke-width="2" stroke-linecap="round"/>${art[p.icon]}</svg></div><div class="card-body"><p class="tag">${p.species} · ${p.shelter}</p><h3>${p.name}</h3><p>${p.need}</p><progress max="${p.goal}" value="${p.raised}" aria-label="${p.name}'s campaign progress"></progress><div class="card-sum"><strong>${rm(p.raised)} illustrated</strong><span>Goal ${rm(p.goal)}</span></div><button type="button" class="primary give" aria-label="Try a gift for ${p.name}" data-id="${p.id}" ${p.raised>=p.goal?'disabled':''}>${p.raised>=p.goal?'Demo goal met':'Try a gift'}</button></div></article>`).join('');
  }
  function showQuote(){
    const campaign=state.campaigns.find(x=>x.id===current);
    const amount=$('gift-amount').valueAsNumber;
    const q=core.quote(amount,state,campaign);
    $('confirm').disabled=!q;
    $('quote').innerHTML=q ? rows([['Your simulated gift',rm(q.gift)],['Sponsor match',rm(q.match)],['To shelter',rm(q.total)]])+(q.gift<amount?'<p class="small">Gift reduced to the amount left before the campaign goal.</p>':'') : '<p>Enter a whole amount from RM 1 to RM 500, or pick another campaign if this one is full.</p>';
  }
  function scenario(){
    const rate=Number($('rate').value), e=core.scenario(rate);
    $('rate-value').textContent=`${rate}%`;
    $('scenario').innerHTML=rows([['Assumed gifts',e.gifts],['Donor gifts at RM 25 each',rm(e.receipts)],['Capped sponsor match',rm(e.match)],['Reaches shelters',rm(e.shelters)],['Fees paid by sponsor',rm(e.fees/100,2)],['Hosting + inference (static demo)',rm(e.service+e.sandbox)],['Assumed staff review',rm(e.humanReview/100)],['All-in sponsor cost',rm(e.sponsor,2)]])+'<p class="small" style="margin-top:8px">Fees assume 3% plus RM 1 per successful gift. Excludes refunds, fees on sponsor transfers and setup. Free hosting assumes current free-tier limits.</p>';
  }
  function evidence(){
    const r=model.metrics, l=r.test_metrics.logistic, a=r.test_metrics.species_age;
    $('metrics').innerHTML='<h3>Long-stay ranking on unseen records</h3><p class="small">Austin Animal Center cats and dogs with confirmed exits. Test: Jan 2024 to Apr 2025 intake, separated by time and animal ID.</p>'+ rows([['Held-out stays',r.test.toLocaleString('en-MY')],['Long stays across all test records',pct(l.prevalence)],['Long stays in top fifth · model',pct(l.top20_rate)],['Long stays in top fifth · age + species',pct(a.top20_rate)],['AUROC · model / age + species',`${l.auroc.toFixed(3)} / ${a.auroc.toFixed(3)}`],['AUROC · cats / dogs',`${r.groups.cats.auroc.toFixed(3)} / ${r.groups.dogs.auroc.toFixed(3)}`],['Brier · model / age + species',`${l.brier.toFixed(4)} / ${a.brier.toFixed(4)}`]])+'<p class="small" style="margin-top:9px">The model ranks a little better overall but is worse on probability error than the simple baseline in the test point estimate. The dog signal does not reorder campaigns. Austin results have not been validated in Malaysia.</p><div class="sources"><a href="https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm">City intake archive</a> · <a href="https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes-10-01-2013-to-05-05-/9t4d-g238">City outcome archive</a></div>';
  }
  state=reset(); draw(); evidence(); scenario();
  $('filters').addEventListener('click',e=>{
    const b=e.target.closest('button[data-filter]'); if(!b) return;
    filt=b.dataset.filter;
    for(const x of $('filters').querySelectorAll('button')) x.setAttribute('aria-pressed',String(x===b));
    draw();
  });
  $('rank-toggle').addEventListener('change',draw);
  $('campaign-list').addEventListener('click',e=>{
    const b=e.target.closest('.give'); if(!b) return;
    current=Number(b.dataset.id); returnFocus=b;
    const p=state.campaigns.find(x=>x.id===current);
    $('gift-title').textContent=`Help ${p.name}`;
    $('gift-target').textContent=`${p.shelter} · ${p.need}`;
    $('gift-amount').value=25;
    $('gift-dialog').showModal(); showQuote(); $('gift-amount').focus();
  });
  $('close').addEventListener('click',()=>$('gift-dialog').close());
  $('gift-dialog').addEventListener('close',()=>{ if(returnFocus?.isConnected) returnFocus.focus(); else $('filters').querySelector('[aria-pressed=true]').focus({preventScroll:true}); });
  $('gift-amount').addEventListener('input',showQuote);
  $('gift-form').addEventListener('submit',e=>{
    e.preventDefault(); if(!$('gift-dialog').open) return;
    const q=core.commit(state,current,$('gift-amount').valueAsNumber);
    if(!q){showQuote();return;}
    $('gift-dialog').close(); draw();
    const toast=$('toast'); clearTimeout(toastTimer); toast.hidden=false;
    toast.textContent=`Demo recorded: ${rm(q.gift)} gift + ${rm(q.match)} sponsor match. No money moved.`;
    toastTimer=setTimeout(()=>{toast.hidden=true;},5000);
  });
  $('lab-form').addEventListener('submit',e=>{
    e.preventDefault();
    const p={species:$('lab-species').value,age:Number($('lab-age').value),care:Number($('lab-care').value),route:Number($('lab-route').value)};
    try{
      const s=core.score(p,model);
      const label=s>=.32?'Higher historical rank':s>=.21?'Middle historical rank':'Lower historical rank';
      $('lab-result').innerHTML='<p class="eyebrow">HISTORICAL STAY SIGNAL</p>'+ (p.species==='Dog'?'<strong class="number">Use manual review</strong><p>Dog-only validation was weak. The demo ignores dog model scores for ordering. Shelter staff assess need.</p>':`<strong class="number">${label}</strong><p>This category is based on the model score, not a calibrated probability. Needs and match eligibility are set by shelters, not the model.</p>`);
    }catch{$('lab-result').textContent='No score is available for these inputs. This does not affect eligibility.';}
  });
  $('rate').addEventListener('input',scenario);
  $('reset').addEventListener('click',()=>{ state=reset();draw(); const t=$('toast');clearTimeout(toastTimer);t.hidden=false;t.textContent='Simulation reset. No money moved.';toastTimer=setTimeout(()=>{t.hidden=true;},3500);});
})();
