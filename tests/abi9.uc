'use strict';
let m=require('mana_abi9');
function us(){let t=clock(true);return t[0]*1000000+int(t[1]/1000);}
let x={group:'dhcp',reason:'timeout',code:110};
for(let rep=0;rep<13;rep++){
    let row={};
    for(let k in (rep%2?['empty','locked','parsed','observe']:['observe','parsed','locked','empty'])){
        let f=m[k], start=us(), r;
        for(let i=0;i<2000;i++) r=f(x,100);
        row[k]=us()-start;
        if(!r)die('ffi');
    }
    print('MICRO ',sprintf('%J',row),'\n');
}
m.flush();
for(let i=0;i<48;i++){
    m.observe({group:'dhcp',reason:i<32?'timeout':'conflict',code:i},100+i);
    m.flush();
}
m.counters();
let rendered=null;
for(let i=0;i<100;i++)rendered=m.status();
print('FULL ',sprintf('%J',m.counters()),'\n');
rendered=null;
for(let i=0;i<100;i++)if(rendered==null)rendered=m.status();
print('MEMO ',sprintf('%J',m.counters()),'\n');
if(length(rendered.history)!=32 || length(rendered.urgent)!=16)die('shape');
print('MICRO_OK\n');
