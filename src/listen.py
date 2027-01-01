"""Local inference only. This CLI does not send lamp commands."""
import argparse
import time
from collections import deque
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import load_file
from features import aligned,prepare,load_wav
from command_net import CommandNet

ROOT=Path(__file__).resolve().parents[1]
def load(path=None):
    if path is None:
        personal = ROOT/'models/personal/model.safetensors'
        path = personal if personal.exists() else ROOT/'models/commands/model.safetensors'
    torch.set_num_threads(2)
    model=CommandNet()
    model.load_state_dict(load_file(str(path)))
    return model.eval()

@torch.inference_mode()
def predict(model,wave,threshold=.70):
    p=model(aligned(wave[None])).softmax(1)[0]
    score,i=p.max(0)
    label=model.classes[int(i)] if score>=threshold and wave.abs().max()>0 else 'UNKNOWN'
    return label,float(score),p.tolist()

def predict_checked(model, second, wave):
    first = predict(model, wave)
    label, score, probabilities = first
    if second is None or label != 'UNKNOWN' or not .50 <= score < .70:
        return first
    candidate = model.classes[int(np.argmax(probabilities))]
    if candidate in ('ON', 'OFF'):
        check = predict(second, wave, threshold=.90)
        if check[0] == candidate:
            return check
    return first

def predict_input(model, second, wave, specialist=None):
    result = predict_checked(model, second, wave)
    if specialist is None or result[0] != 'UNKNOWN':
        return result
    on, off, other = result[2]
    if other > .20 or min(on, off) < .20:
        # Only rescue an OFF-leading rejection with strong specialist confirmation.
        if off >= .40 and off > max(on, other):
            check = predict(specialist, wave, threshold=.95)
            if check[0] == 'OFF':
                return check
        return result
    check = predict(specialist, wave, threshold=.90)
    return check if check[0] in ('ON','OFF') else result

def speech_like(blocks):
    """Require sustained, varying, voiced audio before peak normalization."""
    x = np.asarray(blocks, dtype=np.float32)
    if not np.isfinite(x).all():
        return False
    x = x - x.mean(axis=1, keepdims=True)
    energy = np.sqrt(np.mean(x*x, axis=1))
    floor, peak = np.percentile(energy, [10, 95])
    if peak < .003 or peak < 5*floor:
        return False
    active = energy > max(.0015, floor*3, peak*.13)
    if active.sum() < 18 or np.std(energy[active]) < .12*peak:
        return False
    # Normalized autocorrelation at speech pitch lags, on 40 ms windows.
    windows = np.concatenate((x[:-1], x[1:]), axis=1)[active[:-1] & active[1:]]
    if len(windows) < 9:
        return False
    rate = x.shape[1]*50
    size = 2*windows.shape[1]
    spec = np.fft.rfft(windows, n=size)
    corr = np.fft.irfft(abs(spec)**2, n=size)
    periodic = corr[:,rate//400:rate//75].max(axis=1)/np.maximum(corr[:,0],1e-12)
    # A pure tone concentrates its energy in very few frequency bins.
    power = abs(spec)**2
    broadband = power.max(axis=1) < .32*power.sum(axis=1)
    return np.count_nonzero((periodic > .32) & broadband) >= 8

class Detector:
    """20 ms blocks. Keep 260 ms of pre-roll, finish after 560 ms quiet."""
    def __init__(self):
        self.pre=deque(maxlen=13)
        self.noise=deque(maxlen=100)
        self.frames=[]
        self.quiet=0
        self.blocked=False

    def push(self,x):
        level=float(np.sqrt(np.mean(x*x)))
        # Include all frames so a steady fan cannot trap us in speech mode.
        self.noise.append(level)
        floor=sorted(self.noise)[len(self.noise)//5]
        if len(self.noise)<12:
            self.pre.append(x)
            return
        limit=max(.00065, floor*(1.65 if self.frames else 2.45))
        loud=level>limit
        self.quiet=0 if loud else self.quiet+1
        if self.blocked:
            if self.quiet>=28:
                self.blocked=False
            return
        if not self.frames:
            if not loud:
                self.pre.append(x)
                return
            self.frames=list(self.pre)
            self.pre.clear()
        self.frames.append(x)
        if self.quiet>=28:
            data=self.frames[:-18]
            self.frames=[]
            if 36<=len(data)<=180 and speech_like(data):
                return np.concatenate(data)
        elif len(self.frames)>198:
            self.frames=[]
            self.blocked=True

def main():
    import sounddevice as sd
    parser=argparse.ArgumentParser()
    parser.add_argument('--device',type=int)
    parser.add_argument('--wav')
    args=parser.parse_args()
    net=load()
    if args.wav:
        print(predict(net,load_wav(args.wav)))
        return
    info=sd.query_devices(args.device,'input')
    rate=int(info['default_samplerate'])
    detector=Detector()
    last=0
    print(info['name'],'只识别')
    with sd.InputStream(device=args.device,samplerate=rate,channels=1) as s:
        while True:
            buf,overflow=s.read(round(rate*.02))
            if overflow:
                detector=Detector()
                continue
            clip=detector.push(buf[:,0].copy())
            if clip is None: continue
            label,score,probs=predict(net,prepare(clip,rate))
            print(label,probs,flush=True)

if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: pass
