'use strict';
let b=require('ubus').connect();
function us(){let t=clock(true);return t[0]*1000000+int(t[1]/1000);}
function state(){return b.call('mana.events','status',{});}
let v=state(), ref=sprintf('%J',v);
for(let i=0;i<110;i++){
    let t=us(), r=state(), d=us()-t;
    if(sprintf('%J',r)!=ref)die('unstable');
    if(i>=10)print('READ ',d,'\n');
}
if(!b.event('mana.observation',{group:'dns',reason:'invalid',code:0}))die('send');
sleep(100);
if(state().rejected!=v.rejected+1)die('stale rejection');
print('CACHE_CHECKED\n');
