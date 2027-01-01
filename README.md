# LightVoiceNet

A macOS voice controller for a Xiaomi screen light. A small PyTorch CNN classifies
“Turn on the light”, “Turn off the light” and unrelated audio locally. SwiftUI
shows input levels, predictions and the device's confirmed power state.

**[Read the build log (中文) · 从声音到开灯](https://linusshyu.dev/2027/01/01/Light/)** · [Portfolio](https://linusshyu.dev/portfolio/#lightvoicenet)

Why did an unrelated recording score 64.15% for “ON”? The article follows the
signal from a microphone through 64 Mel filters and a 25,827-parameter CNN to
the decision to leave the light alone. It includes the training curve and
the SwiftUI integration.

This is the daily-use source distribution. It contains no personal recordings,
pretrained weights, research datasets, account credentials or device configuration.
Train a baseline locally before launching the app.

## Quick start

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

The app prefers refined, then personal, then baseline weights. Optional microphone
recheck models are not distributed. For a recognition-only CLI use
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
