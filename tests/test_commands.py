"""Offline checks. No microphone, personal dataset, credentials or device needed."""
import unittest
import numpy as np
import torch
from command_net import CommandNet
from features import prepare, aligned
from listen import Detector, predict


class Commands(unittest.TestCase):
    def test_shapes(self):
        model = CommandNet().eval()
        self.assertEqual(sum(p.numel() for p in model.parameters()), 25827)
        wave = prepare(np.zeros(16000), 16000)
        x = aligned(wave[None])
        self.assertEqual(tuple(x.shape), (1, 1, 64, 128))
        self.assertEqual(tuple(model(x).shape), (1, 3))
        self.assertEqual(predict(model, wave)[0], "UNKNOWN")

    def test_noise(self):
        rng = np.random.default_rng(32)
        for level in (0, 0.0009, 0.01):
            detector = Detector()
            for _ in range(200):
                frame = rng.normal(0, level, 960).astype("float32")
                self.assertIsNone(detector.push(frame))


if __name__ == "__main__":
    unittest.main()
