const assert=require('node:assert/strict');
const c=require('./core.js'); require('./model.js'); const m=globalThis.CareMatchModel;
const a = {species:'Cat', age:2, care:1, route:1};
assert.equal(c.features(a).length,18);
assert.ok(c.score(a,m)>0 && c.score(a,m)<1);
assert.throws(()=>c.score({...a,care:-1}, m));
assert.deepEqual(c.quote(100,{pool:80},{goal:150,raised:40,matched:0}), {gift:100,match:10,total:110});
assert.deepEqual(c.quote(100,{pool:80},{goal:150,raised:90,matched:0}), {gift:60,match:0,total:60});
assert.equal(c.quote(0,{pool:600},{goal:100,raised:0,matched:0}),null);
assert.equal(c.quote(Infinity,{pool:600},{goal:100,raised:0,matched:0}),null);
assert.equal(c.quote(15,{pool:600},{goal:100,raised:100,matched:99}),null);
assert.deepEqual(c.quote(40,{pool:10},{goal:500,raised:10,matched:149}), {gift:40,match:1,total:41});
assert.equal(c.scenario(3).shelters,1350);
for(let pool=0;pool<=600;pool+=7){
  const state={pool,campaigns:[{id:1,goal:847,raised:48,matched:0}]};
  for(let n=1;n<=501;n++){
    const before=state.pool, q=c.commit(state,1,n); const p=state.campaigns[0];
    assert.ok(state.pool>=0 && p.raised<=p.goal && p.matched<=150);
    if(q){assert.ok(q.match<=Math.min(before,q.gift,50));assert.equal(q.gift+q.match,q.total);}
  }
}
const p={...a,id:1,priority:2,raised:0,goal:30};
const q={...p,id:2,priority:3};
const s={...p,id:3,priority:2,species:'Dog'};
assert.deepEqual(c.order([s,q,p],true,m).map(x=>x.id),[2,1,3]);
console.log('Core tests passed: valid and malformed inputs, 43,086 allocation checks, caps and ordering.');
