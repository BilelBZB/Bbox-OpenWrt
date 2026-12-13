// SPDX-License-Identifier: GPL-2.0-only
// Read-only listener. Never forward the original message to storage or RPC.
'use strict';
let loop = require('uloop');
let ubus = require('ubus');
let fs = require('fs');
function us() { let t=clock(true); return t[0]*1000000+int(t[1]/1000); }
let groups = {
    dns: ['ok','timeout','refused','servfail','nxdomain','unknown'],
    dhcp: ['ok','nak','timeout','conflict','unknown'],
    wan: ['ok','down','unknown'],
    wifi: ['ok','lost','unknown'],
    service: ['ok','stop','failed','unknown']
};
let seq=0, critical=0, rejected=0, merged=0, emitted=0, overwritten=0;
let ring=[], urgent=[], waiting={}, incidents={}, counts={}, latency=[];
let timer, scheduled=false;
function logfact(f, high) {
    let list=high ? urgent : ring;
    let limit=high ? 16 : 32;
    if (length(list)==limit) { shift(list); overwritten++; }
    push(list,f);
    emitted++;
}
function flush() {
    scheduled=false;
    for (let k in waiting) logfact(waiting[k],false);
    waiting={};
}
function observe(x,now) {
    if (type(x)!='object' || length(keys(x))!=3 || type(x.group)!='string' ||
        type(x.reason)!='string' || length(x.group)>8 || length(x.reason)>12 ||
        !exists(groups,x.group) || index(groups[x.group],x.reason)<0 ||
        type(x.code)!='int' || x.code < -32768 || x.code>65535 ||
        (x.reason=='ok' && x.code!=0)) { rejected++; return false; }
    seq++;
    let g=x.group, reason=x.reason;
    let high=reason=='failed' || reason=='conflict' || reason=='down';
    let id=g+':'+reason;
    counts[id]=(counts[id] ?? 0)+1;
    let state=incidents[g];
    if (!state || reason=='ok') {
        state={id:seq,first:now,tries:0,next:now+3000000,open:false};
        incidents[g]=state;
    }
    // A diagnostic budget only. No command, DNS substitution, restart or UCI write.
    let action='observe';
    if (reason=='ok') action='healthy';
    else if (reason=='timeout' || reason=='lost' || reason=='down' || reason=='stop') {
        if (state.open) action='circuit-open';
        else if (now>=state.next) {
            action='would-recheck';
            state.next=now+[1000000,2000000,4000000][state.tries++];
            if (state.tries>=3) state.open=true;
        }
    }
    let prev=waiting[id];
    if (!high && prev && prev.code==x.code && prev.incident==state.id && prev.action==action) {
        prev.repeat++; prev.last=seq; prev.end=now; merged++; return true;
    }
    let f={seq:seq,last:seq,at:now,end:now,incident:state.id,group:g,reason:reason,code:x.code,action:action,repeat:1};
    if (high) {
        critical++;
        logfact(f,true);
    } else {
        if (prev) logfact(prev,false);
        waiting[id]=f;
        if (!scheduled) { scheduled=true; timer.set(50); }
    }
    return true;
}
function status() {
    return {schema:1,mode:'observe',received:seq,rejected:rejected,critical:critical,emitted:emitted,
        merged:merged,overwritten:overwritten,pending:length(keys(waiting)),counts:counts,urgent:urgent,
        history:ring,latency_us:latency};
}
loop.init();
let bus=ubus.connect();
if (!bus) die('ubus unavailable');
timer=loop.timer(-1,flush);
function handle(topic,msg) {
    if (topic=='network.interface') {
        if (msg.interface!='wan' || (msg.action!='ifup' && msg.action!='ifdown')) return;
        observe({group:'wan',reason:msg.action=='ifup'?'ok':'down',code:0},us());
    } else if (topic=='mana.observation') observe(msg,us());
    else if (msg.service=='dnsmasq' || msg.service=='odhcpd' || msg.service=='netifd') {
        let reason={'instance.start':'ok','instance.fail':'failed','instance.stop':'stop'}[topic];
        if (reason) observe({group:'service',reason:reason,code:0},us());
    }
}
for (let topic in ['network.interface','instance.start','instance.fail','instance.stop','mana.observation'])
    if (!bus.listener(topic,handle)) die('listener unavailable');
if (!bus.publish('mana.events',{status:{call:function(req) {return status();}}})) die('publish failed');
loop.run();
exit(1);
