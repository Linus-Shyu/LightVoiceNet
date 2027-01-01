"""Generate offline eSpeak NG examples, separating voice variants by split."""
import ctypes as c
from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
import espeakng_loader as loader

lib = c.CDLL(loader.get_library_path())
rate = lib.espeak_Initialize(2, 0, loader.get_data_path().encode(), 0)
assert rate > 0
chunks = []

@c.CFUNCTYPE(c.c_int, c.POINTER(c.c_short), c.c_int, c.c_void_p)
def collect(samples, size, events):
    if samples and size:
        chunks.append(np.ctypeslib.as_array(samples, (size,)).copy())
    return 0

lib.espeak_SetSynthCallback(collect)
negative = ['turn on the fan','turn off the fan','turn on the TV','turn off the TV',
            'turn on the heater','turn off the heater','turn on','turn off','the light',
            'light','on','off','I like the light','hello there','what time is it',
            'turn up the light','turn down the light','please close the door',
            'turn on the music','turn off the music','good morning','open the window',
            'switch on the light','turn to the right']
rng = np.random.default_rng(7)
for split, voices in [('train','m1 m2 m3 m4 m5 f1 f2 f3'),('val','m6 f4'),('test','m7 f5')]:
    for voice in voices.split():
        for label, phrase in [('ON','turn on the light'),('OFF','turn off the light'),('UNKNOWN','')]:
            folder = Path('dataset/synthetic') / split / label
            folder.mkdir(parents=True,exist_ok=True)
            for i in range(24):
                name = rng.choice(['en-us','en-us','en-us'])+'+'+voice
                assert lib.espeak_SetVoiceByName(name.encode()) == 0, name
                lib.espeak_SetParameter(1,int(rng.integers(125,203)),0)
                lib.espeak_SetParameter(3,int(rng.integers(32,68)),0)
                chunks.clear()
                data = (phrase or negative[i]).encode()
                assert lib.espeak_Synth(data,len(data)+1,0,1,0,1,None,None)==0
                write(folder/f'{voice}_{i:02}.wav',rate,np.concatenate(chunks))
