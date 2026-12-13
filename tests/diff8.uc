// SPDX-License-Identifier: GPL-2.0-only
// Appended to the exact R7 engine before it connects to ubus.
let rust=require('mana_rust');
loop.init();
timer=loop.timer(-1,flush);
let compared=0,barriers=0;
function equal(label,a,b){
    if (sprintf('%J',a)!=sprintf('%J',b)) die(sprintf('Mismatch %s at %d: %J vs %J',label,compared,a,b));
}
function compare(){
    let a=status(),b=rust.status();
    equal('keys',sort(keys(a)),sort(keys(b)));
    for(let k in keys(a)){
        if(k=='counts'){
            equal('ids',sort(keys(a.counts)),sort(keys(b.counts)));
            for(let id in keys(a.counts)) equal(id,a.counts[id],b.counts[id]);
        } else equal(k,a[k],b[k]);
    }
    barriers++;
}
function both(x,t){
    let before=scheduled;
    let accepted=observe(x,t);
    let result=rust.observe(x,t);
    compared++;
    equal('accepted',accepted,result>0);
    equal('arm',!before && scheduled,result==2);
    return accepted;
}
function drain_both(){flush();rust.flush();compare();}
@RECOVERY@
drain_both();
let now8=22000000;
for(let g in keys(groups)){
    for(let why in groups[g]){
        for(let code in [-32769,-32768,-1,0,1,65535,65536]){
            both({group:g,reason:why,code:code},now8++);
            compare();
        }
    }
}
drain_both();
let bad=[null,false,1,1.25,[],{},'x','', 'unknown-group', 'dns', 'ok', 'timeout', -999999,999999];
for(let item in bad){
    both(item,now8++);
    both({group:item,reason:'timeout',code:0},now8++);
    both({group:'dns',reason:item,code:0},now8++);
    both({group:'dns',reason:'timeout',code:item},now8++);
    both({group:'dns',reason:'timeout',code:0,other:item},now8++);
}
let big='0123456789';
for(let n=0;n<10;n++)big+=big;
both({group:'dns',reason:big,code:0},now8++);
both({group:big,reason:'ok',code:0},now8++);
drain_both();
// Independent deterministic corpus, including full queues, long repeated runs,
// priority floods, code changes, and virtual flush boundaries.
let seed=71, labels=keys(groups);
for(let i=0;i<20200;i++){
    seed=(seed*48271)%2147483647;
    let g=labels[seed%length(labels)], reasons=groups[g];
    let why=reasons[int(seed/11)%length(reasons)];
    let x={group:g,reason:why,code:why=='ok'?0:(seed%5)-2};
    if(i%101<40)x={group:'dhcp',reason:'timeout',code:110};
    if(i%101>89)x={group:'wan',reason:'down',code:-1};
    both(x,now8);
    now8+=1000;
    if(i%50==49)drain_both();
}
drain_both();
let summary=status();
if(summary.pending || summary.received!=summary.merged+summary.emitted ||
    length(summary.history)!=32 || length(summary.urgent)!=16 || !summary.overwritten)
    die('bounds or accounting');
print('DIFF ',sprintf('%J',{inputs:compared,barriers:barriers,accepted:summary.received,rejected:summary.rejected,
    priority:summary.critical,overwritten:summary.overwritten,merged:summary.merged}),'\n');
