"""Train on local split folders. Only validation selects weights."""
import argparse,json,random
from pathlib import Path
import torch
from torch.utils.data import Dataset,DataLoader,TensorDataset
from safetensors.torch import load_file,save_file
from features import aligned as features,load_wav
from command_net import CommandNet as LightVoiceNet

class Commands(Dataset):
    def __init__(self,root):
        self.rows=[]
        for label,name in enumerate(LightVoiceNet.classes):
            files=sorted((root/name).rglob('*.wav'))
            if not files:
                raise ValueError(f'缺少样本 {root/name}')
            self.rows.extend((f,label) for f in files)
    def __len__(self):
        return len(self.rows)
    def __getitem__(self,i):
        path,label=self.rows[i]
        return load_wav(path),label

def cache(root,split):
    data=Commands(root/split)
    batches=[(features(x),y) for x,y in DataLoader(data,16)]
    return TensorDataset(*(torch.cat(items) for items in zip(*batches)))

@torch.no_grad()
def evaluate(model,data,device):
    model.eval()
    scores=torch.cat([model(x.to(device)).cpu() for x,_ in DataLoader(data,32)])
    y=data.tensors[1]
    probs,pred=scores.softmax(1).max(1)
    gated=torch.where(probs>=.90,pred,2)
    def metrics(p):
        return {'accuracy':(p==y).float().mean().item(),
                'confusion':torch.bincount(3*y+p,minlength=9).reshape(3,3).tolist()}
    return {'loss':torch.nn.functional.cross_entropy(scores,y).item(),
            'argmax':metrics(pred),'threshold_0.90':metrics(gated)}

def train(args):
    torch.manual_seed(42)
    random.seed(42)
    torch.set_num_threads(3)
    device='mps' if torch.backends.mps.is_available() else 'cpu'
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    trainset,val,test=[cache(args.data,s) for s in ['train','val','test']]
    counts=list(map(len,[trainset,val,test]))
    print(device,counts,flush=True)
    net=LightVoiceNet().to(device)
    opt=torch.optim.Adam(net.parameters(),lr=.003)
    loss_fn=torch.nn.CrossEntropyLoss()
    best=float('inf')
    history=[]
    for epoch in range(1,args.epochs+1):
        net.train()
        for x,y in DataLoader(trainset,32,shuffle=True):
            # Vary noise floor and loudness without changing the labels.
            x=(x+torch.rand(len(x),1,1,1)*.09*torch.randn_like(x)).clamp(0,1)
            opt.zero_grad()
            loss=loss_fn(net(x.to(device)),y.to(device))
            loss.backward()
            opt.step()
        stats=evaluate(net,val,device)
        history.append(stats['loss'])
        print(epoch,round(stats['loss'],4),stats['argmax']['accuracy'],flush=True)
        if stats['loss']<best:
            best=stats['loss']
            best_epoch=epoch
            save_file({k:v.cpu().contiguous() for k,v in net.state_dict().items()},str(out/'model.safetensors'))
    net.load_state_dict(load_file(str(out/'model.safetensors')))
    report=dict(classes=net.classes,counts=counts,best_epoch=best_epoch,
                val_loss=history,test=evaluate(net,test,device))
    (out/'metrics.json').write_text(json.dumps(report,indent=2))
    print(report['test'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--data',type=Path,default=Path('dataset/synthetic'))
    p.add_argument('--out',type=Path,default=Path('models/commands'))
    p.add_argument('--epochs',type=int,default=40)
    train(p.parse_args())
