'use strict';
let bus = require('ubus').connect();
function us() { let t=clock(true); return t[0]*1000000+int(t[1]/1000); }
for (let i=0;i<11;i++) {
    let a=us();
    let result=bus.call('mana.network','status',{});
    let dt=us()-a;
    if (!result || !result.ok || result.pending) die('bad status');
    if (i) print('RPC ',dt,'\n');
}
