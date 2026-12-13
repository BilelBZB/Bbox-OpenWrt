'use strict';
let b=require('ubus').connect();
function us(){let t=clock(true);return t[0]*1000000+int(t[1]/1000);}
function state(){return b.call('mana.events','status',{});}
let rpc=[],sent=[],ends=[],render=[];
if(state().received!=0) die('baseline');
for(let i=0;i<48;i++){
    let x={group:'dhcp',reason:i%2?'conflict':'timeout',code:i};
    push(sent,us());
    if(!b.event('mana.observation',x))die('event');
    if(i%4==3){
        sleep(100);
        let t=us(), v=state();
        push(ends,us());
        if(v.received!=i+1 || v.pending || v.critical!=(i+1)/2)die('counts');
    }
}
for(let i=0;i<55;i++){
    let t=us(),v=state(),d=us()-t;
    if(v.received!=48 || v.critical!=24 || length(v.history)!=24 || length(v.urgent)!=16)die('history');
    if(i>=5)push(rpc,d);
}
let marks=ARGV[0]=='marked'?b.call('lab.marks','get',{}).m:[];
print('DATA9 ',sprintf('%J',{sent:sent,ends:ends,rpc:rpc,marks:marks}),'\n');
