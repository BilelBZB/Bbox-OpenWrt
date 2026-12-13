'use strict';
let b=require('ubus').connect();
function us() {let t=clock(true);return t[0]*1000000+int(t[1]/1000);}
function state(){return b.call('mana.events','status',{});}
function emit(x){if (!b.event('mana.observation',x)) die('send failed');}
function check(v,label){if (!v) die(label);}
let base=state();
check(base && base.schema==1,'no collector');
for(let x in [{},{group:'dns',code:0,reason:'other'},{group:'wifi',code:999999,reason:'ok'},{group:'wan',code:1,reason:'down',extra:'redacted'},{group:'service',code:'1',reason:'failed'}]) emit(x);
sleep(150);
check(state().rejected==base.rejected+5,'bad input');
for (let s in ['refused','servfail','timeout','nxdomain','unknown'])
    emit({group:'dns',reason:s,code:-2});
sleep(150);
let results=state();
for (let s in ['refused','servfail','timeout','nxdomain','unknown'])
    check(results.counts['dns:'+s]==1,'diagnostic');
let rate=int(ARGV[0] ?? '1000');
check(rate>=10 && rate<=10000,'rate');
for (let r=0;r<6;r++) {
    let a=state(), start=us(), sent={};
    for (let i=0;i<1000;i++) {
        if (i%10==0) {
            let slack=int((start+i*1000000/rate-us())/1000);
            if (slack>0) sleep(slack);
        }
        emit({group:'dhcp',reason:'timeout',code:110});
        if (i%100==99) {
            sent[i]=us();
            emit({group:'dhcp',reason:'conflict',code:i});
        }
    }
    let duration=us()-start;
    sleep(200);
    let z=state(), times=[], initial_pending=z.pending;
    // The emit timestamp is not the last receive timestamp. Keep the 200 ms
    // sample and measure the remaining drain time on a bounded deadline.
    let deadline=us()+1000000;
    while ((z.pending || z.received-a.received<1010) && us()<deadline) {
        sleep(25);
        z=state();
    }
    let settle=us()-start-duration;
    check(z.received==z.emitted+z.merged,'unaccounted input');
    for (let f in z.urgent)
        if (f.group=='dhcp' && f.seq>a.received) push(times,f.at-sent[f.code]);
    let received=z.received-a.received, merged=z.merged-a.merged, critical=z.critical-a.critical;
    print('STORM ',sprintf('%J',{round:r,duration_us:duration,settle_us:settle,first_pending:initial_pending,received:received,merged:merged,critical:critical,latency_us:times,ring:length(z.history),priority:length(z.urgent),pending:z.pending}),'\n');
    check(length(times)==10 && critical==10 && received==1010 && merged>0,'missing events');
    check(length(z.history)<=32 && length(z.urgent)<=16 && z.pending==0,'bound');
}
print('PASS storm\n');
