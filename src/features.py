"""Shared preprocessing for training and inference."""
from math import gcd
import numpy as np
import torch
from scipy.signal import resample_poly
from scipy.io.wavfile import read
from mel import SAMPLE_RATE, N_FFT, filter_bank

def load_wav(path):
    rate, x = read(path)
    if x.dtype == np.uint8:
        x = (x.astype('float32')-128)/128
    elif x.dtype.kind == 'i':
        x = x.astype('float32') / float(2**(x.dtype.itemsize*8-1))
    if x.ndim == 2:
        x = x.mean(1)
    return prepare(x,rate)

def prepare(x,rate):
    x = np.asarray(x, dtype='float32').reshape(-1)
    if rate != SAMPLE_RATE:
        g = gcd(rate,SAMPLE_RATE)
        x = resample_poly(x,SAMPLE_RATE//g,rate//g)
    x = x - x.mean()
    peak = np.max(np.abs(x))
    limit = SAMPLE_RATE*3
    if peak < 1e-6:
        return torch.zeros(limit)
    active = np.flatnonzero(np.abs(x)>peak*.035)
    start = max(0,(active[0]+active[-1]-limit)//2)
    x = x[start:start+limit]/peak
    pad = limit-len(x)
    return torch.from_numpy(np.pad(x,(pad//2,pad-pad//2)))

def features(waves):
    stft = torch.stft(waves,N_FFT,480,1200,torch.hann_window(1200),return_complex=True)
    power = filter_bank @ stft.abs().square()
    db = 10*power.clamp_min(1e-10).log10()
    # Fixed 65 dB range relative to each recording's peak.
    relative = db-db.amax((1,2),keepdim=True)
    return ((relative+65).clamp_min(0)/65).unsqueeze(1)

def aligned(waves):
    """Trim using short-term energy, then map the utterance to 128 time steps."""
    maps = features(waves)
    rms = waves.reshape(len(waves),-1,480).square().mean(-1).sqrt()
    result=[]
    for row,energy in zip(maps,rms):
        active = torch.where(energy>energy.max()*.07)[0]
        if len(active):
            row=row[:,:,max(0,int(active[0])-4):int(active[-1])+6]
        result.append(torch.nn.functional.interpolate(row[None],size=(64,128),mode='bilinear',align_corners=False)[0])
    return torch.stack(result)
