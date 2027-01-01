"""从本地 CNN 微调，保留独立测试集。"""
from pathlib import Path
import torch
from safetensors.torch import load_file, save_file
from torch.utils.data import DataLoader,ConcatDataset
from command_net import CommandNet
from train import cache,evaluate

torch.manual_seed(42)
torch.set_num_threads(3)
device='mps' if torch.backends.mps.is_available() else 'cpu'
root=Path('dataset/personal')
train,val,test=[cache(root,s) for s in ('train','val','test')]
synth=cache(Path('dataset/synthetic'),'train')
model=CommandNet().to(device)
model.load_state_dict(load_file('models/commands/model.safetensors'))
opt=torch.optim.Adam(model.parameters(),lr=.0001)
best=float('inf')
out=Path('models/personal');out.mkdir(parents=True,exist_ok=True)
for epoch in range(20):
    model.train()
    for x,y in DataLoader(ConcatDataset([train,train,train,train,synth]),32,shuffle=True):
        opt.zero_grad();loss=torch.nn.functional.cross_entropy(model(x.to(device)),y.to(device));loss.backward();opt.step()
    stats=evaluate(model,val,device)
    print(epoch+1,round(stats['loss'],4),round(stats['argmax']['accuracy'],3),flush=True)
    if stats['loss']<best:
        best=stats['loss'];save_file({k:v.detach().cpu().contiguous() for k,v in model.state_dict().items()},str(out/'model.safetensors'))
model.load_state_dict(load_file(str(out/'model.safetensors')))
print('独立测试结果',evaluate(model,test,device))
