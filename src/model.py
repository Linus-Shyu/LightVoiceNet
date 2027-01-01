import torch
import torch.nn as nn


class LightVoiceNet(nn.Module):
    """输入 [批次, 1, Mel 频带, 时间帧]，输出每条录音的三个分类分数。"""

    classes = ("ON", "OFF", "UNKNOWN")

    def __init__(self):
        super().__init__()

        # 卷积保留频带和时间维度，逐层增加特征通道。
        self.conv1 = nn.Conv2d(1, 16, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(16, 32, kernel_size=3, padding=1)
        self.conv3 = nn.Conv2d(32, 64, kernel_size=3, padding=1)

        # 这两层没有可训练参数，三个模块可以共用。
        self.relu = nn.ReLU()
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)

        self.avg_pool = nn.AdaptiveAvgPool2d((1, 1))
        self.flatten = nn.Flatten(start_dim=1)
        self.classifier = nn.Linear(64, len(self.classes))

    def forward(self, x):
        # 以下形状以 64 个 Mel 频带、301 帧为例。
        x = self.conv1(x)
        x = self.relu(x)
        x = self.pool(x)  # [N, 16, 32, 150]

        x = self.conv2(x)
        x = self.relu(x)
        x = self.pool(x)  # [N, 32, 16, 75]

        x = self.conv3(x)
        x = self.relu(x)
        x = self.pool(x)  # [N, 64, 8, 37]

        # 每张特征图取平均，保留各个通道。
        x = self.avg_pool(x)  # [N, 64, 1, 1]
        x = self.flatten(x)   # [N, 64]
        return self.classifier(x)  # [N, 3]，直接交给 CrossEntropyLoss


if __name__ == "__main__":
    model = LightVoiceNet()
    x = torch.randn(1, 1, 64, 301)

    # 直接运行本文件时打印每层形状，导入模型训练时保持安静。
    def show_shape(layer, inputs, result):
        print(f"{layer.__class__.__name__:20} {list(result.shape)}")

    for layer in model.children():
        layer.register_forward_hook(show_shape)

    print("Input:", x.shape)
    with torch.no_grad():
        output = model(x)
    print("Output:", output.shape, model.classes)
    total_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print("Total parameters:", total_params)
