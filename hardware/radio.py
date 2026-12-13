"""Offline radio request assessment. Never writes UCI or activates a radio."""
import re
WIDTHS={'2g':(20,40),'5g':(20,40,80,160),'6g':(20,40,80,160,320)}
ROLES={'sta','ap','wds','mesh11s','easymesh','relay4'}
def assess(plan,proof):
    problems=set()
    def need(key):
        if proof.get(key) is not True: problems.add(key)
    allowed={'band','role','ssid','channel','width','security','pmf','start','stop','controller','features','wps','adoption'}
    if set(plan)-allowed:problems.add('unknown-fields')
    band,role=plan.get('band'),plan.get('role')
    if band not in WIDTHS or role not in ROLES:raise ValueError('band or role')
    ssid=plan.get('ssid')
    if not isinstance(ssid,str) or not ssid.isprintable() or not 1<=len(ssid.encode())<=32:problems.add('ssid')
    if plan.get('security')!='sae' or plan.get('pmf') is not True:problems.add('sae-pmf')
    if plan.get('wps',False) is not False or plan.get('adoption',False) is not False:problems.add('automatic-enrollment')
    if 'start' in plan or 'stop' in plan:
        if plan.get('start')==plan.get('stop') or not all(re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',str(plan.get(k))) for k in ('start','stop')):problems.add('schedule')
    w,c=plan.get('width'),plan.get('channel')
    if type(w)!=int or w not in WIDTHS[band]:problems.add('width')
    if type(c)!=int or c<1 or [band,c,w] not in proof.get('permitted_combinations',[]):problems.add('regulatory-channel')
    for k in ('board','driver','calibration','regdomain','dfs-compliance',band,role):need(k)
    if role in ('sta','relay4','wds'):need('station')
    if role=='wds':
        for k in ('local-four-address','ap-four-address','multiple-mac'):need(k)
    if role=='relay4':problems.add('ipv4-only-no-l2')
    if role=='easymesh':
        need('ieee1905');need('multi-ap')
        if not plan.get('controller') or plan['controller']!=proof.get('approved_controller'):problems.add('controller')
    if role=='mesh11s':need('mesh-peer')
    for f in plan.get('features',[]):
        if f not in ('mlo','simultaneous','11k','11v','11r'):problems.add('unknown-feature');continue
        need(f);need('peer-'+f)
        if f=='mlo':need('wifi7')
    if w==320:need('wifi7');need('peer-320')
    return {'blocked_by':sorted(problems),'activation_enabled':False,'flash_allowed':False}
