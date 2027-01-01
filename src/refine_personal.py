from pathlib import Path
import torch
from torch.utils.data import DataLoader,ConcatDataset
from safetensors.torch import load_file,save_file
from command_net import CommandNet
from train import cache,evaluate

torch.manual_seed(47);torch.set_num_threads(3)
dev='mps' if torch.backends.mps.is_available() else 'cpu'
root=Path('dataset/personal')
personal=cache(root,'train');valid=cache(root,'val');synthetic=cache(Path('dataset/synthetic'),'train')
net=CommandNet().to(dev);net.load_state_dict(load_file('models/personal/model.safetensors'))
opt=torch.optim.Adam(net.parameters(),lr=.00003)
best=evaluate(net,valid,dev)['loss']
print('baseline validation loss',best,flush=True)
out=Path('models/refined');out.mkdir(exist_ok=True)
for epoch in range(15):
 net.train()
 for x,y in DataLoader(ConcatDataset([personal]*15+[synthetic]),32,shuffle=True):
  x=(x+torch.randn_like(x)*.012).clamp(0,1)
  opt.zero_grad();loss=torch.nn.functional.cross_entropy(net(x.to(dev)),y.to(dev));loss.backward();opt.step()
 score=evaluate(net,valid,dev)['loss'];print(epoch+1,score,flush=True)
 if score<best:
  best=score;save_file({k:v.detach().cpu().contiguous() for k,v in net.state_dict().items()},str(out/'model.safetensors'))
