# LightVoiceNet

A macOS voice controller for a Xiaomi screen light. A small PyTorch CNN classifies
“Turn on the light”, “Turn off the light” and unrelated audio locally. SwiftUI
shows input levels, predictions and the device's confirmed power state.

**[Read the build log (中文) · 从声音到开灯](https://linusshyu.dev/2027/01/01/Light/)** · [Portfolio](https://linusshyu.dev/portfolio/#lightvoicenet)

Why did an unrelated recording score 64.15% for “ON”? The article follows the
signal from a microphone through 64 Mel filters and a 25,827-parameter CNN to
the decision to leave the light alone. It includes the training curve and
the SwiftUI integration.

## Try the pretrained model

[![Hugging Face model](https://img.shields.io/badge/Hugging%20Face-LightVoiceNet-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/LinusShyu/LightVoiceNet)

[Explore the model on Hugging Face](https://huggingface.co/LinusShyu/LightVoiceNet) · MIT · 3 × 25,827 parameters

[Download daily v1 · Safetensors](https://github.com/Linus-Shyu/LightVoiceNet/releases/download/daily-v1/LightVoiceNet-daily-v1.zip) · [Model card and WAV example](https://github.com/Linus-Shyu/LightVoiceNet/releases/tag/daily-v1)

Each of the three CommandNet checkpoints has 25,827 parameters. The primary
classifier handles ordinary inputs. Two optional checks handle uncertain
predictions, including a specialist for the Deity VO-7U. They were tuned for
one speaker. Try your own voice with lamp control off.

In a fresh checkout, after installing uv, run:

```sh
uv sync --python 3.12
unzip -n ~/Downloads/LightVoiceNet-daily-v1.zip 'models/*' SHA256SUMS
shasum -a 256 -c SHA256SUMS
bash LightVoice/scripts/build-app.sh
open LightVoice/dist/LightVoice.app
```

The SwiftUI app loads the downloaded checkpoints automatically. No recordings,
credentials or device settings are included. To train your own model instead,
start in a separate checkout without the downloaded weights.

## Train from scratch

Use macOS 13 or newer, Swift 5.9+ with the macOS SDK, uv and Python 3.12.
Run from the repository root. The first dependency install requires internet access.

```sh
uv sync --python 3.12
PYTHONPATH=src uv run python -m unittest discover -s tests
uv run python src/synthesize.py
uv run python src/train.py
bash LightVoice/scripts/build-app.sh
open LightVoice/dist/LightVoice.app
```

Keep the app in this location. It finds the Python environment and backend relative
to its bundle. Allow microphone access when prompted. Start with Voice control off.
The synthetic baseline is a starting point. False detections and missed commands
are possible. The model does not authenticate speakers.

## Optional personalization

Run these in order after baseline training. The recorder saves 45 WAV files
locally. Use only speech you have permission to record. Restart the app after training.

```sh
uv run python src/collect_personal.py
uv run python src/train_personal.py
uv run python src/refine_personal.py
```

The app prefers refined, then personal, then baseline weights. The daily release includes optional
microphone recheck models. For a recognition-only CLI use
`uv run python src/listen.py`. Some training and setup prompts are in Chinese.

## Optional lamp

The MIoT adapter targets `yeelink.light.lamp22` on the same LAN, using interface
`en0`. Check your network interface before use. With your own authorized device token,
run `uv run python src/save_lamp_token.py` from a private terminal, then
`uv run python src/miot_lamp.py status`. Restart the app and test manual buttons
before enabling voice control. Credentials are stored in plaintext in
`config.local.json` with owner-only permissions. Never share that file.
Device status and transport errors may be written under the user Library/Logs directory.
Listening alone does not save recordings.

## Architecture

20 ms voice detector → 48 kHz preprocessing → 64 × 128 log-Mel features →
three Conv/BatchNorm/ReLU/Pool blocks → 2 × 6 adaptive pooling →
768 features → dropout → three logits. Each CommandNet has 25,827 trainable
parameters. The SwiftUI client talks to a local Python subprocess over JSON lines.

## Privacy and license

Git ignores new files by default except the listed source paths. Inspect staged
changes before committing. Never include tokens, logs, audio, locally trained
weights, or screenshots with identifying information in issues or patches.

MIT for this project's code. Dependencies, including the eSpeak NG runtime used
for synthetic training samples, retain their respective licenses.
