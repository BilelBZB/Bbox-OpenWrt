// Deterministic replay appended to the exact runtime decision functions.
// All times synthetic, in monotonic microseconds.
function check(value,msg) { if (!value) die(msg); }
function inject(group,reason,code,at) {
    check(observe({group:group,reason:reason,code:code},at),'invalid input');
    let f=waiting[group+':'+reason] ?? urgent[length(urgent)-1];
    check(f.code==code && f.reason==reason,'lost original error');
    return f.action;
}
for (let g in ['dhcp','dns','wifi','wan']) {
    let symptom={dhcp:'timeout',dns:'timeout',wifi:'lost',wan:'down'}[g];
    let sequence=[];
    for (let t in [0,1,2,3,4,6,9,15])
        push(sequence,inject(g,symptom,-110,t*1000000));
    check(join(',',sequence)=='observe,observe,observe,would-recheck,would-recheck,would-recheck,circuit-open,circuit-open','retry bound');
    check(inject(g,'ok',0,16000000)=='healthy','recovery');
    check(inject(g,symptom,-5,17000000)=='observe','hysteresis reset');
}
for (let reason in ['nxdomain','refused','servfail','unknown'])
    check(inject('dns',reason,-3,18000000)=='observe','resolver must not change');
check(!observe({group:'wan',reason:'ok',code:9},19000000),'false success');
flush();
check(length(keys(waiting))==0,'pending');
print('PASS_RECOVERY\n');
// A/B experiment only. Never feed an action back into the real network.
let train=[1,2,3,9,15,2,1,1];
let holdout=[3,3,4,18,1,2,7,30,2,1,3,12];
for (let corpus in [train,holdout]) {
    let threshold=3;
    for (let duration in corpus) {
        let base=duration>3 ? 3 : 0;
        let shadow=duration>threshold ? threshold : 0;
        print('PAIR ',duration,' ',base,' ',shadow,' ',threshold,'\n');
        // One-second change, bounded to [3,5], reset per corpus.
        if (duration<=3) { if (threshold<5) threshold++; }
        else if (threshold>3) threshold--;
    }
    print('END_PAIRS\n');
}
