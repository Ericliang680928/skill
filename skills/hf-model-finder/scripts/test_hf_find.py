#!/usr/bin/env python3
"""Offline tests: python3 test_hf_find.py"""
import argparse
import unittest
from unittest import mock

import hf_find as h

G = h.GIB
PC = {"ram_gb": 32, "vram_gb": 8, "unified_memory": False}


def files(*pairs):
    return [{"rfilename": n, "size": int(s * G)} for n, s in pairs]


class Files(unittest.TestCase):
    def test_quant_names_shards_and_helpers(self):
        groups = {g["quant"]: g for g in h.parse_gguf(files(
            ("M-7B-Q4_K_M.gguf", 4), ("m.q8_0.gguf", 7), ("M-UD-IQ4_XS.gguf", 3),
            ("BF16/M-BF16-00001-of-00002.gguf", 10), ("BF16/M-BF16-00002-of-00002.gguf", 5),
            ("mmproj-M-F16.gguf", 1), ("M.imatrix.gguf", 1), ("README.md", 0)))}
        self.assertEqual(set(groups), {"Q4_K_M", "Q8_0", "UD-IQ4_XS", "BF16"})
        self.assertTrue(groups["BF16"]["split"])
        self.assertEqual(groups["BF16"]["size"], 15 * G)

    def test_missing_size_is_unknown_not_zero(self):
        (g,) = h.parse_gguf([{"rfilename": "M-Q4_0.gguf"}])
        self.assertEqual(h.describe(g, PC)["fit"], "unknown")


class Fit(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(h.fit(6, PC), "gpu")
        self.assertEqual(h.fit(20, PC), "split")
        self.assertEqual(h.fit(60, PC), "no")
        self.assertEqual(h.fit(6, {"ram_gb": 16, "vram_gb": 0}), "cpu")
        mac = {"ram_gb": 16, "vram_gb": 0, "unified_memory": True}
        self.assertEqual(h.fit(11, mac), "gpu")
        self.assertEqual(h.fit(12, mac), "no")
        self.assertEqual(h.fit(6, {"ram_gb": None, "vram_gb": 0}), "unknown")

    def test_best_on_gpu_but_q4_when_slow(self):
        groups = h.parse_gguf(files(("M-Q4_K_M.gguf", 4), ("M-Q6_K.gguf", 5.5),
                                    ("M-Q8_0.gguf", 7.5), ("M-F16.gguf", 14)))
        first = lambda hw: h.candidates(groups, hw)[0]["quant"]
        self.assertEqual(first(PC), "Q6_K")
        self.assertEqual(first({"ram_gb": 32, "vram_gb": 0}), "Q4_K_M")
        self.assertEqual(h.candidates(groups, {"ram_gb": 4, "vram_gb": 0}), [])

    def test_typed_specs_do_not_mix_with_this_machine(self):
        hw = h.resolve_hardware(argparse.Namespace(ram=None, vram=8.0, unified=False))
        self.assertIsNone(hw["ram_gb"])


class Command(unittest.TestCase):
    groups = h.parse_gguf(files(("M-Q4_K_M.gguf", 4), ("M-Q6_K.gguf", 5.5)))

    def recommend(self, pulls, task="text-generation", groups=None):
        with mock.patch.object(h, "check_pull", side_effect=pulls):
            return h.recommend("a/b", groups or self.groups, PC, task)

    def test_verified_command_uses_real_download_size(self):
        out = self.recommend([(True, 6 * G, None)])
        self.assertEqual(out["command"], "ollama run hf.co/a/b:Q6_K")
        self.assertEqual(out["recommended"]["download_gb"], 6)

    def test_falls_back_when_rejected_or_projector_tips_it_over(self):
        out = self.recommend([(False, None, "bad tag"), (True, 5 * G, None)])
        self.assertEqual(out["recommended"]["quant"], "Q4_K_M")
        out = self.recommend([(True, 60 * G, None), (True, 5 * G, None)])
        self.assertEqual(out["recommended"]["quant"], "Q4_K_M")

    def test_prefers_a_smaller_file_that_stays_on_the_gpu(self):
        out = self.recommend([(True, 8 * G, None), (True, 5 * G, None)])
        self.assertEqual((out["recommended"]["quant"], out["recommended"]["fit"]), ("Q4_K_M", "gpu"))

    def test_unchecked_is_labelled(self):
        out = self.recommend([(None, None, "HTTP 429")])
        self.assertFalse(out["command_verified"])

    def test_no_command(self):
        self.assertIsNone(self.recommend([], task="text-to-image")["command"])
        split = h.parse_gguf(files(("M-Q4_0-00001-of-00002.gguf", 2),
                                   ("M-Q4_0-00002-of-00002.gguf", 2)))
        self.assertIsNone(self.recommend([], groups=split)["command"])

    def test_draft_heads_are_not_models(self):
        groups = h.parse_gguf(files(("MTP/mtp-M-Q6_K.gguf", 1.7), ("mtp-M-Q8_0.gguf", 3.8),
                                    ("MTP/dflash-M-Q4_K_M.gguf", 0.2), ("tiny-M-Q5_K_M.gguf", 1),
                                    ("M-Q4_K_M.gguf", 20)), total_params=35e9)
        self.assertEqual([g["quant"] for g in groups], ["Q4_K_M"])


class Licence(unittest.TestCase):
    def test_kinds(self):
        kind = lambda **card: h.license_of({"cardData": card})["kind"]
        self.assertEqual(kind(license="apache-2.0"), "permissive")
        self.assertEqual(kind(license="llama3.1"), "conditional")
        self.assertEqual(kind(license="cc-by-nc-4.0"), "noncommercial")
        self.assertEqual(kind(license="other", license_name="x-research-license"), "noncommercial")
        self.assertEqual(kind(), "unknown")

    def test_original_model_licence_wins_when_stricter(self):
        repo = {"id": "q/m-GGUF", "cardData": {"license": "apache-2.0", "base_model": ["o/m"]}}
        with mock.patch.object(h, "get_json", return_value={"cardData": {"license": "cc-by-nc-4.0"}}):
            self.assertEqual(h.licence_report(repo)["kind"], "noncommercial")


class Search(unittest.TestCase):
    def test_filters(self):
        def fake(path, params=None):
            if path == "/models":
                return [{"id": "a/x-abliterated"}, {"id": "a/nc"}, {"id": "a/ok"}]
            lic = "mit" if path.endswith("ok") else "cc-by-nc-4.0"
            return {"id": path[8:], "cardData": {"license": lic},
                    "siblings": files(("m-Q4_K_M.gguf", 4))}
        args = argparse.Namespace(query="m", sort="downloads", scan=5, limit=5, task=None,
                                  any_format=False, commercial=True, include_uncensored=False,
                                  ram=16.0, vram=0.0, unified=False)
        with mock.patch.object(h, "get_json", side_effect=fake), \
                mock.patch.object(h, "check_pull", return_value=(True, 4 * G, None)):
            out = h.cmd_search(args)
        self.assertEqual([r["id"] for r in out["results"]], ["a/ok"])
        self.assertEqual((out["skipped"]["licence"], out["skipped"]["safety_removed"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
