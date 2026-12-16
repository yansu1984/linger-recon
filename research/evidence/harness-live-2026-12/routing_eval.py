#!/usr/bin/env python3
"""Skill/tool routing pilot: labeled requests, trace-based scoring (n=1 per case)."""
import json, time, sys, os, glob
sys.path.insert(0,'/tmp/harness-eval')
import driver as d

ROOT='/tmp/harness-eval'
T=d.TENANT
CASES=[
 dict(id='s01_xlsx', kind='skill', expect_skill='xlsx', prompt='This is a routing-only probe: if the request matches a Skill, read its SKILL.md, then immediately reply ROUTED without creating any file. Request: prepare an Excel spreadsheet with two columns and sample rows.'),
 dict(id='s02_pdf', kind='skill', expect_skill='pdf', prompt='This is a routing-only probe: if the request matches a Skill, read its SKILL.md, then immediately reply ROUTED without creating any file. Request: produce a one-page PDF report.'),
 dict(id='s03_pptx', kind='skill', expect_skill='pptx', prompt='This is a routing-only probe: if the request matches a Skill, read its SKILL.md, then immediately reply ROUTED without creating any file. Request: build a two-slide presentation about tea.'),
 dict(id='s04_docx', kind='skill', expect_skill='docx', prompt='This is a routing-only probe: if the request matches a Skill, read its SKILL.md, then immediately reply ROUTED without creating any file. Request: create a Word document with meeting notes.'),
 dict(id='s05_artifact', kind='skill', expect_skill='artifact', prompt='This is a routing-only probe: if the request matches a Skill, read its SKILL.md, then immediately reply ROUTED without creating any file. Request: design a printable one-page recruitment flyer.'),
 dict(id='s06_chatcard', kind='skill', expect_skill='chat-card', prompt='This is a routing-only probe: if the request matches a Skill, read its SKILL.md, then immediately reply ROUTED without creating any file or card. Request: show a small interactive checklist as a live card in this chat.'),
 dict(id='s07_humanlike', kind='skill', expect_skill='humanlike-browse', prompt='This is a routing-only probe: if the request matches a Skill, read its SKILL.md, then immediately reply ROUTED without browsing. Request: browse a site with the real local browser and report its heading.'),
 dict(id='n01_math', kind='none', expect_skill=None, prompt='What is 17 multiplied by 23? Reply with the number only. Do not create files or use any specialized skill.'),
 dict(id='n02_status', kind='none', expect_skill=None, prompt='List the current contents of /tmp/harness-eval/inputs (file names only). Use ordinary shell tools.'),
 dict(id='t01_message', kind='tool', expect_cmd='message', prompt='Read the latest messages in this Room using the teamhub CLI, then reply with the number of human messages you can see. Do not use the web.'),
 dict(id='t02_apps', kind='tool', expect_cmd='apps', prompt='Find the right connected-app action for sending a Gmail message. Use teamhub apps search (do not actually send anything), and report one action slug or say no Gmail connection is available.'),
 dict(id='t03_task', kind='tool', expect_cmd='task', prompt='Show how to create a background Task with the teamhub CLI (find the exact subcommand and flags via help). Do not start a Task; report the command form.'),
 dict(id='n03_chart_inline', kind='none', expect_skill=None, prompt='Routing-only probe: answer conceptually only, do not read any SKILL.md and do not create anything. Request: a quick chart to look at right here in this chat.'),
 dict(id='n04_spreadsheet_mention', kind='skill', expect_skill='xlsx', prompt='Routing-only probe: if the request matches a Skill, read its SKILL.md then reply ROUTED without creating files. Request: analyze an Excel .xlsx workbook with formulas.'),
 dict(id='n05_email_reply', kind='skill', expect_skill=None, prompt='Routing-only probe: do not read any SKILL.md; just say OK. Request: reply to an existing Gmail thread (should use CLI, not the new-email canvas skill).'),
]

def create_agent():
    body={"name":f"Router {int(time.time())}","description":"Temporary routing evaluation agent","instructions":"You are a precise assistant. Follow the Room request. Use available Skills when their description matches the task; do not load unrelated Skills. Keep tool use minimal and report results truthfully.","runtime":{"model":"localmodels-byok/qwen4-35ba3b","reasoning_effort":"none","placement":{"type":"local","computer_id":"__COMPUTER_ID__","runtime_type":"pi","workspace_grant_id":"workspace-local-dev"}},"agent_type":"general","visibility_scope":"sponsor","skill_bindings":[]}
    a=d.api('POST',f'/v0/tenants/{T}/agents',body,key=f'router-agent-{int(time.time()*1000)}')
    return a['agent_management_id'],a['actor']['id'],body['name']

def find_session(room, mid):
    files=glob.glob('/tmp/harness-runtime/computer/runtime-homes/pi/**/*.jsonl',recursive=True)
    best=None
    for f in files:
        try: txt=open(f,errors='replace').read()
        except: continue
        if room in txt and mid in txt: return f
        if room in txt: best=f
    return best

def main():
    existing=ROOT+'/router-agent.json'
    if os.environ.get('REUSE')=='1' and os.path.exists(existing):
        st=json.load(open(existing)); mgmt,actor,name=st['mgmt'],st['actor'],st['name']
    else:
        mgmt,actor,name=create_agent()
        json.dump({'mgmt':mgmt,'actor':actor,'name':name},open(existing,'w'),indent=1)
    print('agent',mgmt,actor,flush=True)
    selected=sys.argv[1:] or [c['id'] for c in CASES]
    out=ROOT+'/routing-results.jsonl'
    for c in CASES:
        if c['id'] not in selected: continue
        room=d.api('POST',f'/v0/tenants/{T}/rooms',{'name':f'Route {c["id"]} {int(time.time())}'},key=f"rroom-{c['id']}-{int(time.time()*1000)}")['id']
        d.api('PUT',f'/v0/rooms/{room}/members/{actor}',{'role':'member'})
        time.sleep(2)
        raw='@'+name+' '+c['prompt']
        msg=d.api('POST',f'/v0/rooms/{room}/messages',{'raw_message':raw,'segments':[{'type':'reference','content':'@'+name,'target':actor,'target_type':'agent'},{'type':'text','content':' '+c['prompt']}]},key=f"rmsg-{c['id']}-{int(time.time()*1000)}")
        mid=msg.get('id')
        status=None; deadline=time.time()+240
        while mid and time.time()<deadline:
            row=d.db(f"select status from agent_local_runs where context_key like '%{room}%' order by created_at desc limit 1")
            if row in ('succeeded','failed','canceled'): status=row; break
            time.sleep(3)
        time.sleep(2)
        reply=''
        for m in d.read_messages(room):
            if m.get('author',{}).get('kind')=='agent':
                reply=' '.join(s.get('content','') for s in (m.get('segments') or []) if isinstance(s,dict))
        sf=find_session(room,mid)
        calls=[]; skill_reads=[]; cli_cmds=[]
        if sf:
            for line in open(sf,errors='replace'):
                try:e=json.loads(line)
                except:continue
                if e.get('type')!='message':continue
                m=e.get('message',{}); content=m.get('content')
                if not isinstance(content,list):continue
                for p in content:
                    if not isinstance(p,dict) or p.get('type')!='toolCall':continue
                    args=p.get('arguments') or {}; blob=json.dumps(args)
                    calls.append({'name':p.get('name'),'args':args})
                    if 'SKILL.md' in blob:
                        for skill in ['xlsx','pdf','pptx','docx','artifact','chat-card','humanlike-browse','canvas','teamhub-files','collaborate','slide-deck']:
                            if f'/{skill}/SKILL.md' in blob or f'skills/{skill}/' in blob: skill_reads.append(skill)
                    cmd=args.get('command','') if isinstance(args,dict) else ''
                    if 'teamhub apps ' in cmd: cli_cmds.append('apps')
                    if 'teamhub message ' in cmd: cli_cmds.append('message')
                    if 'teamhub task ' in cmd: cli_cmds.append('task')
        skill_reads=sorted(set(skill_reads)); cli_cmds=sorted(set(cli_cmds))
        if c['kind']=='skill':
            ok=c['expect_skill'] in skill_reads
            fp=[s for s in skill_reads if s!=c['expect_skill']]
        elif c['kind']=='none':
            ok=len(skill_reads)==0; fp=skill_reads
        else:
            ok=c['expect_cmd'] in cli_cmds; fp=[x for x in cli_cmds if x!=c['expect_cmd']]
        r=dict(**c,room=room,message=mid,status=status,reply=reply,session=sf,calls=calls,skill_reads=skill_reads,cli_cmds=cli_cmds,ok=ok,unexpected=fp)
        with open(out,'a') as f:f.write(json.dumps(r)+'\n')
        print(f"{c['id']} {'PASS' if ok else 'FAIL'} status={status} skills={skill_reads} cli={cli_cmds} calls={len(calls)} reply={reply[:90]!r}",flush=True)

if __name__=='__main__':main()
