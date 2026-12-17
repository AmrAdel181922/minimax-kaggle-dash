import json,os,subprocess,time,sys
# usage: upload_weights_dataset.py OWNER SLUG   (run after download_weights.py, from the folder that contains ds_tmp/)
# If the log shows "429": STOP and wait 2 hours.  Background processes may die when the agent session idles; just rerun (it resumes).
OWNER,SLUG=sys.argv[1],sys.argv[2]
BASE="https://www.kaggle.com/api/v1"
files=[("ds_tmp/diffusion_models/minimax_h3_fused_refdelta_r1024_turbo8_mystic07_int8_convrot.safetensors"),
"ds_tmp/Qwen3-VL-32B-Instruct/qwen3vl-32B-MiniMax-H3-Q4_K_M.gguf",
"ds_tmp/minimax_h3/minimax_h3_video_vae_int8_convrot.safetensors",
"ds_tmp/MiniMax-H3-audio_vae_fp32.safetensors"]
CH=512*1024*1024
def curl(args,inp=None):
    r=subprocess.run(["curl","-sS","-i","-m","900"]+args,input=inp,capture_output=True)
    return r.stdout.decode("latin1"),r.returncode
def api(path,body):
    for k in range(8):
        o=subprocess.run(["curl","-sS","-m","60","-X","POST","-H","Content-Type: application/json","-d",json.dumps(body),BASE+path],capture_output=True,text=True).stdout
        try:
            r=json.loads(o)
        except Exception: r={"code":0}
        if r.get("code")==429: raise SystemExit("429 from Kaggle: stop, wait 2 hours")
        return r
    raise SystemExit("api failed")
state_f="upload_state.json"
st=json.load(open(state_f)) if os.path.exists(state_f) else {}
for f in files:
    name=os.path.basename(f)
    if st.get(name,{}).get("done"): continue
    size=os.path.getsize(f)
    cur=st.get("_cur",{})
    if cur.get("name")==name:
        url=cur["url"]; tok=cur["tok"]
        q,_=curl(["-X","PUT","-H","Content-Length: 0","-H",f"Content-Range: bytes */{size}",url])
        import re
        m=re.search(r"Range: bytes=0-(\d+)",q,re.I); off=int(m.group(1))+1 if m else 0
        print("resume",name,off,flush=True)
    else:
        r=api("/blobs/upload",{"type":"dataset","name":name,"contentLength":size,"contentType":"application/octet-stream","lastModifiedEpochSeconds":int(os.path.getmtime(f))})
        print(name,{k:(v[:30] if isinstance(v,str) else v) for k,v in r.items()},flush=True)
        url=r["createUrl"]; tok=r["token"]; off=0
        st["_cur"]={"name":name,"url":url,"tok":tok}; json.dump(st,open(state_f,"w"))
    with open(f,"rb") as fh:
        while off<size:
            fh.seek(off); data=fh.read(min(CH,size-off)); end=off+len(data)-1
            for k in range(6):
                o,rc=curl(["-X","PUT","-H",f"Content-Range: bytes {off}-{end}/{size}","-H","Content-Type: application/octet-stream","--data-binary","@-",url],data)
                code=o.split(" ",2)[1] if o.startswith("HTTP") else "0"
                if code in("200","201"): off=end+1; break
                if code=="308":
                    off=end+1; break
                print("retry",code,rc,o[:200].replace("\n"," "),flush=True)
                # query resume offset
                q,_=curl(["-X","PUT","-H","Content-Length: 0","-H",f"Content-Range: bytes */{size}",url])
                import re
                m=re.search(r"Range: bytes=0-(\d+)",q,re.I)
                if m: off=int(m.group(1))+1; break
                time.sleep(10)
            else: raise SystemExit("chunk failed")
            print(f"{name} {off/size*100:.1f}%",flush=True)
    st[name]={"done":True,"token":tok}; json.dump(st,open(state_f,"w"))
body={"ownerSlug":OWNER,"slug":SLUG,"title":SLUG.replace("-"," "),"licenseName":"CC0-1.0","isPrivate":True,"files":[{"token":v["token"]} for k,v in st.items() if k!="_cur"]}
r=api("/datasets/create/new",body); print("CREATE",r,flush=True)
