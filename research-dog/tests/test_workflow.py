from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from research_dog.audit import audit_run
from research_dog.modules import add_module, load_module, validate_recipe
from research_dog.promote import promote_module
from research_dog.runner import run_command
from research_dog.stages import complete_stage, stage_status
from research_dog.store import init_project
from research_dog.util import ResearchDogError


def add_demo_modules(root: Path) -> None:
    add_module(
        root,
        module_id="medseg.backbone.segresnet",
        name="SegResNet",
        paper="MONAI",
        repo="https://github.com/Project-MONAI/MONAI",
        commit="f300d3def29bfd2de1717b3a46881ba92d5cda17",
        license="Apache-2.0",
        input_contract="image:[B,1,H,W]",
        output_contract="logits:[B,C,H,W]",
    )
    add_module(
        root,
        module_id="medseg.head.seg",
        name="Seg head",
        paper="example",
        repo="https://github.com/example/seg-head",
        commit="UNKNOWN",
        license="UNKNOWN",
        input_contract="logits:[B,C,H,W]",
        output_contract="mask:[B,1,H,W]",
    )


class ModuleTests(unittest.TestCase):
    def test_add_list_and_validate_recipe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            add_demo_modules(root)
            module = load_module(root, "medseg.backbone.segresnet")
            self.assertEqual(module["status"], "registered")
            recipe = {
                "recipe_id": "demo",
                "input": "image:[B,1,H,W]",
                "output": "mask:[B,1,H,W]",
                "pipeline": [
                    {
                        "module": "medseg.backbone.segresnet",
                        "input": "image:[B,1,H,W]",
                        "output": "logits:[B,C,H,W]",
                    },
                    {
                        "module": "medseg.head.seg",
                        "input": "logits:[B,C,H,W]",
                        "output": "mask:[B,1,H,W]",
                    },
                ],
            }
            result = validate_recipe(root, recipe)
            self.assertTrue(result["valid"], result)
            recipe["pipeline"][1]["input"] = "wrong:[B,1,H,W]"
            result = validate_recipe(root, recipe)
            self.assertFalse(result["valid"])
            self.assertTrue(any("previous output" in e for e in result["errors"]))

    def test_reject_duplicate_and_bad_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            add_demo_modules(root)
            with self.assertRaises(ResearchDogError):
                add_module(
                    root,
                    module_id="medseg.backbone.segresnet",
                    name="dup",
                    paper="x",
                    repo="x",
                    commit="UNKNOWN",
                    license="UNKNOWN",
                    input_contract="a",
                    output_contract="b",
                )
            with self.assertRaises(ResearchDogError):
                add_module(
                    root,
                    module_id="Bad ID",
                    name="bad",
                    paper="x",
                    repo="x",
                    commit="UNKNOWN",
                    license="UNKNOWN",
                    input_contract="a",
                    output_contract="b",
                )


class RunAuditTests(unittest.TestCase):
    def test_run_audit_and_promote(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            add_demo_modules(root)
            script = root / "make_artifacts.py"
            script.write_text(
                "from pathlib import Path\n"
                "Path('out.txt').write_text('ok')\n"
                "Path('metrics.json').write_text('{\"dice\": 0.5}')\n",
                encoding="utf-8",
            )
            result = run_command(
                root,
                name="toy",
                command=f'"{sys.executable}" "{script}"',
                seed=123,
                dataset="toy",
                modules=["medseg.backbone.segresnet"],
                artifacts=["out.txt", "metrics.json"],
                cwd=str(root),
            )
            self.assertEqual(result["run"]["status"], "succeeded")
            audit = audit_run(root, result["run"]["run_id"])
            self.assertTrue(audit["ok"], audit)
            promoted = promote_module(root, "medseg.backbone.segresnet", result["run"]["run_id"])
            self.assertEqual(promoted["module"]["status"], "validated")
            self.assertEqual(len(promoted["module"]["evidence"]), 1)
            self.assertFalse(Path(promoted["module"]["evidence"][0]["audit"]).is_absolute())

    def test_failed_run_does_not_promote(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            add_demo_modules(root)
            script = root / "fail.py"
            script.write_text("raise SystemExit(3)\n", encoding="utf-8")
            result = run_command(
                root,
                name="fail",
                command=f'"{sys.executable}" "{script}"',
                modules=["medseg.backbone.segresnet"],
                cwd=str(root),
            )
            audit = audit_run(root, result["run"]["run_id"])
            self.assertFalse(audit["ok"])
            with self.assertRaises(ResearchDogError):
                promote_module(root, "medseg.backbone.segresnet", result["run"]["run_id"])


class StageTests(unittest.TestCase):
    def test_stage_order_and_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root)
            evidence = root / "w1.json"
            evidence.write_text(json.dumps({"papers": ["doi:10.1/example"]}), encoding="utf-8")
            with self.assertRaises(ResearchDogError):
                complete_stage(root, "w2", str(evidence))
            result = complete_stage(root, "w1", str(evidence))
            self.assertTrue(result["ok"])
            rows = {row["id"]: row for row in stage_status(root)}
            self.assertEqual(rows["w1"]["status"], "completed")
            self.assertEqual(rows["w2"]["status"], "pending")


if __name__ == "__main__":
    unittest.main()
