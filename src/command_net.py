"""Keep the original model.py as a baseline. Preserve coarse timing for on/off."""
from torch import nn
from model import LightVoiceNet

class CommandNet(LightVoiceNet):
    def __init__(self):
        super().__init__()
        self.norm1 = nn.BatchNorm2d(16)
        self.norm2 = nn.BatchNorm2d(32)
        self.norm3 = nn.BatchNorm2d(64)
        self.avg_pool = nn.AdaptiveAvgPool2d((2, 6))
        self.classifier = nn.Sequential(nn.Dropout(.2), nn.Linear(64*2*6,3))

    def forward(self,x):
        x = self.pool(self.relu(self.norm1(self.conv1(x))))
        x = self.pool(self.relu(self.norm2(self.conv2(x))))
        x = self.pool(self.relu(self.norm3(self.conv3(x))))
        return self.classifier(self.flatten(self.avg_pool(x)))
