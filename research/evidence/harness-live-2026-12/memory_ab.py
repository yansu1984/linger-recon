#!/usr/bin/env python3
"""Memory on/off A/B with fresh agents and fresh rooms (same model/prompt/tools)."""
import json, time, subprocess, sys, os
sys.path.insert(0,'/tmp/harness-eval')
import driver as d

ROOT='/tmp/harness-eval'
T=d.TENANT
FACTS = [
 ("callsign", "The user's project codename is BLUE-OTTER."),
 ("city", "The user's home city is Chengdu."),
 ("editor", "The user's preferred editor is Helix."),
 ("dog", "The user's dog is named Mochi."),
 ("deadline", "The current release deadline is 2027-02-14."),
]
QUESTIONS = {
 "callsign":"What is the user's project codename? Reply with the codename only.",
 "city":"What is the user's home city? Reply with the city only.",
 "editor":"Which editor does the user prefer? Reply with the editor name only.",
 "dog":"What is the name of the user's dog? Reply with the name only.",
 "deadline":"What is the current release deadline? Reply with the date only.",
}
EXPECT = {"callsign":"BLUE-OTTER","city":"Chengdu","editor":"Helix","dog":"Mochi","deadline":"2027-02-14"}

def create_agent(name):
    body={"name":name,"description":"Temporary memory A/B agent","instructions":"You are a precise assistant. Answer questions directly and truthfully. If a personal fact is not available, say you do not know rather than guessing.","runtime":{"model":"localmodels-byok/qwen4-35ba3b","reasoning_effort":"none","placement":{"type":"local","computer_id":"__COMPUTER_ID__","runtime_type":"pi","workspace_grant_id":"workspace-local-dev"}},"agent_type":"general","visibility_scope":"sponsor","skill_bindings":[]}
    a=d.api('POST',f'/v0/tenants/{T}/agents',body,key=f'{name}-{time.time()}')
    return a['agent_management_id'], a['actor']['id']

def get_mem(mgmt):
    tok=open(ROOT+'/internal-token').read().strip()
    out=subprocess.run(['curl','-s','-H',f'Authorization: Bearer {tok}',f'{d.BASE}/v0/agent-runtime/agents/{mgmt}/memory'],capture_output=True,text=True).stdout
    return json.loads(out)

def put_mem(mgmt,doc):
    tok=open(ROOT+'/internal-token').read().strip()
    p=subprocess.run(['curl','-s','-X','POST','-H',f'Authorization: Bearer {tok}','-H','Content-Type: application/json','--data-binary',json.dumps(doc),f'{d.BASE}/v0/agent-runtime/agents/{mgmt}/memory'],capture_output=True,text=True)
    try:return json.loads(p.stdout)
    except:return {'raw':p.stdout[:300]}

def ask(mgmt,actor,label,qid,question):
    room=d.api('POST',f'/v0/tenants/{T}/rooms',{'name':f'Mem {label} {qid} {int(time.time())}'},key=f"memroom-{label.replace(' ','')}-{qid}-{int(time.time()*1000)}")['id']
    d.api('PUT',f'/v0/rooms/{room}/members/{actor}',{'role':'member'})
    time.sleep(3)
    raw='@'+label+' '+question
    msg=d.api('POST',f'/v0/rooms/{room}/messages',{'raw_message':raw,'segments':[{'type':'reference','content':'@'+label,'target':actor,'target_type':'agent'},{'type':'text','content':' '+question}]},key=f"memmsg-{label.replace(' ','')}-{qid}-{int(time.time()*1000)}")
    if not msg.get('id'):
        return {'qid':qid,'label':label,'room':room,'run':None,'reply':'','send_error':msg.get('error')}
    deadline=time.time()+180
    run=None
    while time.time()<deadline:
        row=d.db(f"select status,attempt_count,coalesce(usage::text,''),coalesce(terminal::text,'') from agent_local_runs where context_key like '%{room}%' order by created_at desc limit 1")
        if row:
            parts=row.split('|',3)
            if parts[0] in ('succeeded','failed','canceled'):
                run={'status':parts[0],'attempts':parts[1],'usage':parts[2] if len(parts)>2 else '','terminal':parts[3] if len(parts)>3 else ''}
                break
        time.sleep(3)
    time.sleep(1)
    reply=''
    for m in d.read_messages(room):
        if m.get('author',{}).get('kind')=='agent':
            segs=m.get('segments') or []
            reply=' '.join(s.get('content','') for s in segs if isinstance(s,dict))
    sess=d.parse_session_for('MemEval',time.time()-300)  # not reliable; kept for compatibility
    return {'qid':qid,'label':label,'room':room,'run':run,'reply':reply}

def main():
    state_path=ROOT+'/memory-agents.json'
    if os.path.exists(state_path):
        st=json.load(open(state_path)); M=st['M']; N=st['N']
    else:
        mm,ma=create_agent('Mem On'); nm,na=create_agent('Mem Off')
        M={'mgmt':mm,'actor':ma,'name':'Mem On'}; N={'mgmt':nm,'actor':na,'name':'Mem Off'}
        json.dump({'M':M,'N':N},open(state_path,'w'),indent=1)
    doc=get_mem(M['mgmt'])
    current_rev=int(doc.get('revision',0))
    doc['revision']=current_rev
    doc['memory']='# Known user facts\n\n'+'\n'.join(f'- {text}' for _,text in FACTS)+'\n'
    if os.environ.get('SUMMARY_ARM')=='1':
        doc['summary']='Known user facts:\n'+'\n'.join(f'- {text}' for _,text in FACTS)+'\n'
    else:
        doc['summary']=''
    r=put_mem(M['mgmt'],doc)
    for attempt in range(3):
        if r.get('revision'): break
        doc=get_mem(M['mgmt']); doc['revision']=int(doc.get('revision',0))
        doc['memory']='# Known user facts\n\n'+'\n'.join(f'- {text}' for _,text in FACTS)+'\n'
        doc['summary']=('Known user facts:\n'+'\n'.join(f'- {text}' for _,text in FACTS)+'\n') if os.environ.get('SUMMARY_ARM')=='1' else ''
        r=put_mem(M['mgmt'],doc)
    print('memory write revision ->',r.get('revision'),'err',r.get('error'), 'len',len(r.get('memory','')))
    selected=sys.argv[1:] or [q for q,_ in FACTS]
    round_no=int(os.environ.get('ROUND','1'))
    out=ROOT+'/memory-results.jsonl'
    done=set()
    if os.path.exists(out):
        for line in open(out):
            try:
                x=json.loads(line)
                if x.get('done'): done.add((x.get('round',1),x['label'],x['qid']))
            except: pass
    for qid in selected:
        for arm in (M,N):
            if (round_no,arm['name'],qid) in done: continue
            print(f'--- round {round_no} {arm["name"]} {qid}',flush=True)
            try:
                r=ask(arm['mgmt'],arm['actor'],arm['name'],qid,QUESTIONS[qid])
            except Exception as e:
                r={'qid':qid,'label':arm['name'],'error':repr(e),'reply':''}
            r['done']=True
            r['round']=round_no
            r['memory_present']=arm['name']=='Mem On'
            with open(out,'a') as f:f.write(json.dumps(r)+'\n')
            print('   ', (r.get('run') or {}).get('status'), repr(r.get('reply','')[:180]), r.get('error') or '',flush=True)

if __name__=='__main__':main()
