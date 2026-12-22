(function(root){
  'use strict';
  const CAP=50, START=600, CAMPAIGN_CAP=150;
  function validateProfile(p){
    return p && ['Cat','Dog'].includes(p.species) && Number.isInteger(p.age) && p.age>=0 && p.age<=4 && Number.isInteger(p.care) && p.care>=0 && p.care<=2 && Number.isInteger(p.route) && p.route>=0 && p.route<=2;
  }
  function features(p){
    if(!validateProfile(p)) throw new TypeError('Unknown intake category');
    const cat=+(p.species==='Cat');
    const inner=[...[0,1,3,4].map(i=>+(p.age===i)),+(p.care===1),+(p.care===2),+(p.route===1),+(p.route===2)];
    return [1,cat,...inner,...inner.map(x=>x*cat)];
  }
  function score(p,m){
    const f=features(p);
    if(m.mode==='species_age') return m.baseline_rates[f[1]][p.age];
    if(!Array.isArray(m.weights)||m.weights.length!==f.length || !m.weights.every(Number.isFinite)) throw new TypeError('Model unavailable');
    return 1/(1+Math.exp(-f.reduce((sum,x,i)=>sum+x*m.weights[i],0)));
  }
  function quote(amount,state,campaign){
    if(!Number.isSafeInteger(amount)||amount<1||amount>500) return null;
    const room=campaign.goal-campaign.raised;
    if(room<1) return null;
    const gift=Math.min(amount,room);
    const match=Math.max(0,Math.min(gift,CAP,state.pool,CAMPAIGN_CAP-campaign.matched,room-gift));
    return {gift,match,total:gift+match};
  }
  function commit(state,id,amount){
    const campaign=state.campaigns.find(x=>x.id===id);
    if(!campaign) return null;
    const q=quote(amount,state,campaign);
    if(!q) return null;
    state.pool-=q.match;
    campaign.raised+=q.total;
    campaign.matched+=q.match;
    return q;
  }
  function order(list,ranked,m){
    const safeScore=p=>{try{return score(p,m);}catch{return -1;}};
    // Do not use absolute probabilities, compare dog/cat scores, or use the
    // weak dog signal to reorder. Neither visibility nor funds are denied.
    const ordered=[...list].sort((a,b)=>(a.raised>=a.goal)-(b.raised>=b.goal) || b.priority-a.priority || a.id-b.id);
    if(!ranked) return ordered;
    const slots=ordered.reduce((result,p,i)=>{
      if(p.species==='Cat' && p.raised<p.goal) (result[p.priority]??=[]).push(i);
      return result;
    },{});
    for(const indices of Object.values(slots)){
      const matches=indices.map(i=>ordered[i]).sort((a,b)=>safeScore(b)-safeScore(a) || a.id-b.id);
      indices.forEach((i,j)=>ordered[i]=matches[j]);
    }
    return ordered;
  }
  function scenario(percent){
    if(!Number.isInteger(percent)||percent<1||percent>10) throw new RangeError('Giving rate out of range');
    const gifts=percent*10, meanGift=25, receipts=gifts*meanGift, match=Math.min(START, receipts);
    // Illustrative fee in sen throughout, 3% + RM 1 per gift.
    const fees=gifts*175;
    const service=0, sandbox=0, humanReview=10000;
    return {gifts,receipts,match,fees,service,sandbox,humanReview,shelters:receipts+match,sponsor:match+(fees+humanReview)/100};
  }
  root.CareMatch={CAP, START, CAMPAIGN_CAP,features,score,quote,commit,order,scenario};
  if(typeof module!=='undefined') module.exports=root.CareMatch;
})(globalThis);
