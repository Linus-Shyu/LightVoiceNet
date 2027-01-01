"""Local JSON-lines bridge for the SwiftUI client; audio stays in memory."""
import json,sys,time,threading,queue
from pathlib import Path
import numpy as np
import sounddevice as sd
from listen import Detector,load,predict_input,prepare

root=Path(__file__).resolve().parents[1]
lock=threading.RLock(); events=queue.Queue(maxsize=350)
stop=threading.Event(); stream=None; mic_thread=None; control=False; busy=False; pending=None

def emit(kind,**values):
    with lock:
        if kind=='lamp':
            try:
                (Path.home()/'Library/Logs/LightVoice-lamp.log').write_text(
                    time.strftime('%F %T ')+str(values.get('state'))+' '+str(values.get('message')))
            except OSError:
                pass
        print(json.dumps({'type':kind,**values},ensure_ascii=False),flush=True)

def device_list():
    return [{'id':i,'name':d['name'],'default':i==sd.default.device[0]} for i,d in enumerate(sd.query_devices()) if d['max_input_channels']>0]

def mic_start(index):
    global stream,mic_thread
    mic_stop()
    stop.clear()
    info=sd.query_devices(index,'input');rate=int(info['default_samplerate']);detector=Detector()
    profile=root/'models/deity/model.safetensors'
    active_net=net
    if 'deity' in info['name'].lower() and profile.exists():
        active_net=load(profile)
    fallback=root/'models/deity/recheck.safetensors'
    specialist=load(fallback) if active_net is net and 'deity' in info['name'].lower() and fallback.exists() else None
    def callback(buf,n,stamp,flags):
        if flags: emit('warning',message='Audio input overflow')
        try:events.put_nowait(buf[:,0].copy())
        except queue.Full:pass
    stream=sd.InputStream(device=index,samplerate=rate,channels=1,blocksize=round(rate*.02),dtype='float32',callback=callback)
    stream.start();emit('listening',active=True,device=info['name'])
    def run():
        last=0
        while not stop.is_set():
            try:frame=events.get(timeout=.2)
            except queue.Empty:continue
            rms=float(np.sqrt(np.mean(frame*frame)))
            if time.monotonic()-last>.12:
                emit('level',value=min(1.,rms*22));last=time.monotonic()
            clip=detector.push(frame)
            if clip is not None:
                label,score,prob=predict_input(active_net,second,prepare(clip,rate),specialist)
                emit('prediction',label=label,score=score,probabilities=prob,duration=round(len(clip)/rate,2))
                if label in ('ON','OFF'):
                    request_lamp(label,'voice')
    mic_thread=threading.Thread(target=run,daemon=True);mic_thread.start()

def mic_stop():
    global stream,mic_thread,pending
    stop.set()
    with lock:
        if pending and pending[1]=='voice':
            pending=None
    if stream is not None:
        stream.stop();stream.close();stream=None
    if mic_thread is not None:
        mic_thread.join(timeout=2);mic_thread=None
    while not events.empty():
        try:events.get_nowait()
        except queue.Empty:break
    emit('listening',active=False)

def lamp_worker(label,source):
    global busy,pending
    while True:
        try:
            from miot_lamp import connect,read_power,set_power
            device=connect()
            if source=='voice' and (stop.is_set() or not control):
                actual=read_power(device)
            elif label=='STATUS':
                actual=read_power(device)
            else:
                desired=label=='ON'
                try:
                    actual=set_power(device,desired)
                except Exception:
                    actual=read_power(device)
                if actual!=desired:
                    time.sleep(.3)
                    actual=read_power(device)
                with lock:
                    retry=actual!=desired and pending is None and (source!='voice' or (control and not stop.is_set()))
                if retry:
                    actual=set_power(device,desired)
                if actual!=desired:
                    raise RuntimeError('state mismatch')
            emit('lamp',state='on' if actual else 'off',message='Device confirmed',source=source)
        except Exception as exc:
            cause=exc
            while cause.__cause__ or cause.__context__:
                cause=cause.__cause__ or cause.__context__
            detail=type(cause).__name__
            if isinstance(cause,OSError):
                detail+=f' {cause.errno}'
            emit('lamp',state='unknown',message=f'{detail}. Check Local Network access and Wi-Fi.',source=source)
            if source=='startup':
                retry=threading.Timer(8,request_lamp,args=('STATUS','retry'))
                retry.daemon=True
                retry.start()
        with lock:
            if pending is None:
                busy=False
                return
            label,source=pending
            pending=None
            emit('lamp',state='pending',message='Sending '+label)

def request_lamp(label,source='manual'):
    global busy,pending
    if label not in ('ON','OFF','STATUS'):return
    with lock:
        if source=='voice' and stop.is_set():
            return
        if source=='voice' and not control:
            emit('lamp',state='pending',message=label+' heard. Enable Voice control.')
            return
        if busy:
            if label!='STATUS':
                pending=(label,source)
                emit('lamp',state='pending',message=label+' queued')
            return
        busy=True
        emit('lamp',state='pending',message='Sending '+label)
        threading.Thread(target=lamp_worker,args=(label,source),daemon=True).start()

try:
    model=root/'models/refined/model.safetensors'
    if not model.exists():model=root/'models/personal/model.safetensors'
    if not model.exists():model=root/'models/commands/model.safetensors'
    net=load(model)
    extra=root/'models/mic/model.safetensors'
    second=load(extra) if extra.exists() else None
    emit('ready',devices=device_list(),model='CommandNet',threshold=.7)
    if (root/'config.local.json').exists():request_lamp('STATUS','startup')
    for line in sys.stdin:
        try:
            command=json.loads(line);action=command.get('action')
            if action=='start':mic_start(command.get('device'))
            elif action=='stop':mic_stop()
            elif action=='devices':
                if stream is None:
                    # PortAudio caches the device list until reinitialized.
                    sd._terminate()
                    sd._initialize()
                emit('devices',devices=device_list())
            elif action=='control':
                with lock:
                    control=bool(command.get('enabled'))
                    if not control and pending and pending[1]=='voice':pending=None
                    emit('control',enabled=control)
                    emit('lamp',state='pending',message='Voice control enabled' if control else 'Listening only. Voice control off.')
            elif action=='lamp':request_lamp(command.get('command'),'manual')
            elif action=='quit':break
        except Exception as exc:emit('error',message=str(exc)[:180])
except Exception as exc:emit('error',message='Startup failed: '+str(exc)[:160])
finally:mic_stop()
