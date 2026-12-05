"""合成数据测试：权重封装格式识别。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import torch
from mseg.utils.checkpoint import describe_state_dict, load_state_dict


class TestCheckpointCompat(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.state = {
            "a.weight": torch.zeros(4, 3),
            "a.bias": torch.zeros(4),
        }

    def tearDown(self):
        self.tmp.cleanup()

    def test_wrapped_net_opt(self):
        path = self.dir / "pre.pth"
        torch.save({"net": self.state, "opt": {"lr": 0.01}}, path)
        state, meta = load_state_dict(path)
        self.assertEqual(meta["format"], "wrapped_net_opt")
        self.assertTrue(meta["has_optimizer"])
        self.assertEqual(set(state), set(self.state))

    def test_wrapped_state_dict(self):
        path = self.dir / "third.pth"
        torch.save({"state_dict": self.state, "epoch": 3}, path)
        state, meta = load_state_dict(path)
        self.assertEqual(meta["format"], "wrapped_state_dict")
        self.assertEqual(set(state), set(self.state))

    def test_raw_state_dict(self):
        path = self.dir / "self.pth"
        torch.save(self.state, path)
        state, meta = load_state_dict(path)
        self.assertEqual(meta["format"], "state_dict")
        self.assertFalse(meta["has_optimizer"])
        self.assertEqual(set(state), set(self.state))

    def test_describe(self):
        info = describe_state_dict(self.state)
        self.assertEqual(info["n_tensors"], 2)
        self.assertEqual(info["n_params"], 12 + 4)

    def test_unknown_type_raises(self):
        path = self.dir / "bad.pth"
        torch.save([1, 2, 3], path)
        with self.assertRaises(TypeError):
            load_state_dict(path)


if __name__ == "__main__":
    unittest.main()
