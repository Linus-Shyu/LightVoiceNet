import torch
import matplotlib.pyplot as plt

def hz_to_mel(frequency):
    return 2595 * torch.log10(1 + frequency / 700)


def mel_to_hz(mel):
    return 700 * (10 ** (mel / 2595) - 1)


N_MELS = 64
F_MIN = 0
F_MAX = 8000

mel_min = hz_to_mel(torch.tensor(float(F_MIN)))
mel_max = hz_to_mel(torch.tensor(float(F_MAX)))

mel_points = torch.linspace(
    mel_min,
    mel_max,
    N_MELS + 2
)

hz_points = mel_to_hz(mel_points)

# FFT frequency bins

SAMPLE_RATE = 48000
N_FFT = 2048

freqs = torch.fft.rfftfreq(
    N_FFT,
    d = 1 / SAMPLE_RATE
)

# Create Mel filter bank

filter_bank = torch.zeros(N_MELS, len(freqs))

# Generate Mel filter bank
for i in range(N_MELS):
    left = hz_points[i]
    center = hz_points[i+1]
    right = hz_points[i+2]
    rising = (freqs - left) / (center - left)
    falling = (right - freqs) / (right - center)
    filter_bank[i] = torch.clamp(torch.minimum(rising, falling), min=0)


if __name__ == "__main__":
    plt.figure(figsize=(14, 5))

    for i in range(N_MELS):
        plt.plot(freqs, filter_bank[i])

    plt.title("Mel Filter Bank")
    plt.xlabel("Frequency (Hz)")
    plt.ylabel("Weight")

    plt.xlim(0, 8000)
    plt.grid(True)
    plt.show()