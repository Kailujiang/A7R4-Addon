#!/usr/bin/env python3
"""把 src/ 里 #define NAME 0x... 的固件地址换成 A7R4 v1.20 的值（来源 a7r4_anchors.json）。"""
import json,re,sys,os
HERE=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.dirname(HERE)
ANCH=os.path.join(os.path.dirname(ROOT),'a7r4-port','a7r4_anchors.json')
d=json.load(open(ANCH)); R=d['resolved']
pat=re.compile(r'^(\s*#\s*define\s+([A-Za-z_]\w*)\s+)(0x[0-9A-Fa-f]+)([uUlL]*)(.*)$',re.M)
n=0; miss=[]
for base,_,files in os.walk(os.path.join(ROOT,'src')):
    for f in files:
        if not f.endswith(('.c','.h')): continue
        p=os.path.join(base,f); t=open(p).read()
        def sub(m):
            global n
            name=m.group(2)
            if name in R and int(m.group(3),16)>=0x1000:
                n+=1
                return f"{m.group(1)}{R[name]['a7r4']}{m.group(4)}{m.group(5)}"
            if int(m.group(3),16)>=0x1000 and name not in R and not name.startswith(('STR_SYN_','PROC_ID_EXT_','WID_')):
                miss.append((f,name,m.group(3)))
            return m.group(0)
        t2=pat.sub(sub,t)
        if t2!=t: open(p,'w').write(t2)
print(f'[+] patched {n} constants')
if miss: print('[!] unpatched firmware-specific defines:',miss)
