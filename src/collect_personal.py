"""交互式采集。音频仅保存于本机 dataset/personal。"""
from pathlib import Path
import time
import sounddevice as sd
from scipy.io.wavfile import write

print(sd.query_devices())
choice=input('输入麦克风设备编号，直接回车使用默认设备：').strip()
device=int(choice) if choice else None
rate=int(sd.query_devices(device,'input')['default_samplerate'])
for label,phrase in [('ON','Turn on the light'),('OFF','Turn off the light'),('UNKNOWN','说不同的无关句子，例如 turn on the fan')]:
    for i in range(15):
        split='train' if i<10 else 'val' if i<12 else 'test'
        folder=Path('dataset/personal')/split/label
        folder.mkdir(parents=True,exist_ok=True)
        input(f'{label} {i+1}/15，{phrase}。回车后开始录音：')
        print('请说话，录音 3 秒…',flush=True)
        audio=sd.rec(int(rate*3),samplerate=rate,channels=1,dtype='float32',device=device)
        sd.wait()
        write(folder/f'{time.time_ns()}.wav',rate,audio)
print('录音完成，训练、验证、测试按采集顺序分别保存。')
