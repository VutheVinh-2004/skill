import argparse,sys,json,os,subprocess as sp,functools,re,hashlib,html
from pathlib import Path
import numpy as np
home=Path.home()
work=Path(os.environ.get("DUB_HOME",home/".cache"/"dich-am-thanh")).expanduser().resolve()
def ffmpeg():
    import shutil
    local=work/'ffmpeg.exe'
    if local.is_file():return str(local)
    system=shutil.which("ffmpeg")
    if system:return system
    from imageio_ffmpeg import get_ffmpeg_exe
    return get_ffmpeg_exe()
os.environ.update(HF_HUB_OFFLINE='1',HF_HOME=str(work/'hf'))
def ff(*args,data=None):
    return sp.check_output([ffmpeg(),'-nostdin','-loglevel','error',*map(str,args)],input=data)
def sec(t):
    v=0.
    for a in t.replace(',','.').split(':'):v=v*60+float(a)
    return v
def read(p):
    return p.read_text(encoding='utf-8-sig')
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=1)
def source(a):
    lo,hi=a.start,a.end
    assert 0<=lo<hi
    rows=[]
    ext=a.input.suffix.lower()
    if ext in ('.srt','.vtt','.txt'):
        lines=read(a.input).splitlines()
        labels=sum(bool(re.match(r'^\d+ (giây|phút|tiếng)',l)) for l in lines)>1
        for i,l in enumerate(lines):
            if '-->' in l and ext!='.txt':
                x,y=l.split('-->',1)
                j=i+1
                while j<len(lines) and lines[j].strip():j+=1
                text=html.unescape(re.sub('<[^>]*>','',' '.join(lines[i+1:j])))
                rows.append([sec(x.strip()),sec(y.strip().split()[0]),text])
            elif ext=='.txt' and re.fullmatch(r'(?:\d+:)?\d+:\d\d',l.strip()):
                j=i+1
                if j<len(lines) and re.match(r'^\d+ (giây|phút|tiếng)',lines[j]):j+=1
                elif labels:continue
                if rows and sec(l)<=rows[-1][0]:continue
                if j<len(lines):rows.append([sec(l),None,lines[j].strip()])
        for i,r in enumerate(rows):
            if r[1] is None:r[1]=rows[i+1][0] if i+1<len(rows) else min(r[0]+8,hi)
    else:
        if os.getenv("DUB_ASR"):sys.path.insert(0,os.environ["DUB_ASR"])
        from faster_whisper import WhisperModel
        model=Path(os.getenv("DUB_WHISPER",work/"whisper-small"))
        if not (model/"model.bin").exists():raise RuntimeError("Missing Whisper model. Run prepare.py --asr")
        m=WhisperModel(str(model),device='cpu',compute_type='int8',cpu_threads=4)
        raw=ff('-ss',lo,'-i',a.input.resolve(),'-t',hi-lo,'-vn','-ac',1,'-ar',16000,'-f','s16le','-')
        segs,_=m.transcribe(np.frombuffer(raw,'<i2').astype('f')/32768,word_timestamps=True,beam_size=3,language=a.lang)
        for s in segs:
            rows.append([lo+s.start,lo+s.end,s.text,[[round(w.start,3),round(w.end,3),w.word] for w in s.words]])
    out=[[round(max(x-lo,0),3),round(min(y,hi)-lo,3),t,*rest] for x,y,t,*rest in rows if x<hi and y>lo and y>x]
    if not out:raise ValueError('Không có lời thoại ở khoảng đã chọn')
    save(a.output,dict(offset=lo,duration=round(hi-lo,3),source=out))
    print(len(out),'rows',out[0][:3],out[-1][:3])
def engine():
    sys.path[:0]=[str(work/'voice-tokenizers'),str(work/'vnvoice')]
    from vieneu._v3_turbo_engine import onnx_runtime_lite as lite
    from vieneu.v3turbo import V3TurboVieNeuTTS
    if not (work/'vnmodel/onnx_int8/config.json').is_file():raise RuntimeError("Run prepare.py first")
    lite.OnnxV3LiteEngine=functools.partial(lite.OnnxV3LiteEngine,codec_dir=str(work/'vncodec'))
    return V3TurboVieNeuTTS(device='cpu',backend='onnx',backbone_repo=str(work/'vnmodel'),onnx_dir=str(work/'vnmodel'/'onnx_int8'),precision='int8',threads=4)
R=48000
fmt=['-f','s16le','-ar',str(R),'-ac','1']
def dub(a):
    obj=json.loads(read(a.input))
    total=round(obj['duration']*R)
    cache=a.input.parent/(a.input.stem+'-cache')
    cache.mkdir(exist_ok=True)
    out=a.output
    if out.exists() or out.suffix.lower()!='.mp3':raise ValueError('Chọn tên .mp3 chưa tồn tại')
    out.parent.mkdir(parents=True,exist_ok=True)
    chunks=[];last=0;tts=None
    for i,(start,end,text) in enumerate(obj['vi']):
        s,e=round(start*R),round(end*R)
        if not last<=s<e<=total or not text.strip():raise ValueError(('Kiểm tra mốc',i))
        last=e
        key=hashlib.sha256(json.dumps([a.voice,text,2]).encode()).hexdigest()[:24]
        f=cache/(key+'.npy')
        if not f.exists():
            if tts is None:tts=engine()
            np.random.seed(42)
            x=np.asarray(tts.infer(text,voice=a.voice,temperature=.69,max_chars=265,silence_p=.12)).ravel()
            active=np.flatnonzero(abs(x)>max(.0015,abs(x).max()*.008))
            if not len(active):raise ValueError(('Im lặng',i))
            x=x[max(0,active[0]-960):active[-1]+2400].astype(float)
            x*=min(3200/np.sqrt(np.mean(x*x)),31500/abs(x).max())
            temp=f.with_suffix('.tmp')
            with temp.open('wb') as fp:np.save(fp,x.astype('<i2'))
            temp.replace(f)
        n=len(np.load(f,mmap_mode='r'))
        speed=n/(e-s)
        if speed>1.3 or speed<.74:print('REVIEW',i,round(speed,2),flush=True)
        if speed>1.35:raise ValueError(('Rút gọn câu hoặc điều chỉnh thời gian',i))
        chunks.append((s,e,f,max(.85,speed)))
        print(i,round(speed,2),flush=True)
    if not chunks:raise ValueError('Thiếu lời Việt')
    tmp=out.with_suffix('.mix.tmp.mp3')
    with sp.Popen([ffmpeg(),'-y','-loglevel','error',*fmt,'-i','-','-af','loudnorm=I=-17:TP=-1.8:LRA=9','-ar','48000','-b:a','128k',str(tmp)],stdin=sp.PIPE) as proc:
        pos=0
        for s,e,f,speed in chunks:
            x=np.load(f).tobytes()
            for _ in range(4):
                b=np.frombuffer(ff(*fmt,'-i','-','-af',f'atempo={speed}',*fmt,'-',data=x),'<i2').astype(float)
                if len(b)<=e-s:break
                speed*=len(b)/(e-s)*1.006
            if len(b)>e-s or not len(b):raise ValueError(('Kiểm tra đoạn',s/R))
            m=min(480,len(b)//2)
            b[:m]*=np.linspace(0,1,m);b[-m:]*=np.linspace(1,0,m)
            proc.stdin.write(bytes(2*(s-pos)))
            proc.stdin.write(b.astype('<i2').tobytes())
            pos=s+len(b)
        proc.stdin.write(bytes(2*(total-pos)))
        proc.stdin.close()
        if proc.wait():raise RuntimeError('MP3 encoding failed')
    with sp.Popen([ffmpeg(),'-v','error','-i',str(tmp),*fmt,'-'],stdout=sp.PIPE) as p:
        decoded=sum(len(z) for z in iter(lambda:p.stdout.read(65536),b''))
        assert p.wait()==0 and abs(decoded/2-total)<R*.03
    if out.exists():raise FileExistsError(out)
    tmp.rename(out)
    print('OK',out,decoded/2/R)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    sub=ap.add_subparsers(dest='mode',required=True)
    for k in ['source','dub']:
        p=sub.add_parser(k)
        p.add_argument('input',type=Path)
        p.add_argument('output',type=Path)
        if k=='source':
            p.add_argument('start',type=sec)
            p.add_argument('end',type=sec)
            p.add_argument('--lang')
        else:p.add_argument('--voice',default='Hải Đăng')
    args=ap.parse_args()
    (source if args.mode=='source' else dub)(args)
