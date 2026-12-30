import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import get_args

from router.content import ImagePurpose, check_content
from router.reading import check_handoff
from router.receipts import feedback_next
from router.repository import RouterError, sha256_hex


BRIEF = dict(composition="bars", hierarchy="title before chart", palette="red", typography="sans", exact_text="A")


def image_record(index):
    return {**BRIEF, "image_id": f"frame-{index}", "purpose": "decorative",
            "generation": {"status": "passed", "n": 1, "call_id": f"call-{index}",
                           "canvas": "single", "width": 1080, "height": 1440,
                           "artifact_path": f"file-{index}.png",
                           "artifact_sha256": str(index) * 64, "evidence": [f"file-{index}.png"]}}


def image_delivery(count=6):
    return {"schema_version": 1, "stage": "image-generation", "posts": [{
        "channel": "wechat", "image_count": count, "images": [image_record(n) for n in range(count)],
    }]}


def evidence_panel(locator="Table 1"):
    return {"kind": "redrawn", "source": "Lab test", "locator": locator,
            "method": "programmatic", "criterion": "Compare every value and unit with the source"}


class ContentDeliveryTests(unittest.TestCase):
    def test_every_image_needs_an_explicit_known_purpose_in_both_stages(self):
        for stage in ("visual-plan", "image-generation"):
            for fields in ({}, {"technical": True}, {"purpose": None}, {"purpose": ""},
                           {"purpose": "decoration"}, {"purpose": False}, {"purpose": []}):
                with self.subTest(stage=stage, fields=fields):
                    data = image_delivery(2)
                    data["stage"] = stage
                    images = data["posts"][0]["images"]
                    if stage == "visual-plan":
                        for image in images:
                            del image["generation"]
                    del images[1]["purpose"]
                    images[1].update(fields)
                    with self.assertRaisesRegex(RouterError, "Image purpose"):
                        check_content(data)

    def test_technical_images_need_source_panels_in_plans_and_generation(self):
        for stage in ("visual-plan", "image-generation"):
            for fields, reason in (
                ({}, "evidence panel"),
                ({"technical_panels": []}, "evidence panel"),
                ({"technical_panels": None}, "evidence panel"),
                ({"technical_panels": [dict(evidence_panel(), locator=" ")]}, "source and check"),
            ):
                with self.subTest(stage=stage, fields=fields):
                    data = image_delivery(1)
                    data["stage"] = stage
                    image = data["posts"][0]["images"][0]
                    if stage == "visual-plan":
                        del image["generation"]
                    image.update(purpose="technical-evidence", **fields)
                    with self.assertRaisesRegex(RouterError, reason):
                        check_content(data)

    def test_decorative_images_have_a_separate_path_and_reject_panel_or_flag_conflicts(self):
        data = image_delivery(1)
        image = data["posts"][0]["images"][0]
        self.assertEqual(check_content(data)["channels"]["wechat"]["images_passed"], 1)
        for panels in ([evidence_panel()], [], None):
            with self.subTest(panels=panels), self.assertRaisesRegex(RouterError, "Decorative image"):
                check_content({**data, "posts": [{"channel": "wechat", "images": [
                    {**image, "technical_panels": panels},
                ]}]})
        for purpose, flag in (("technical-evidence", False), ("decorative", True), ("decorative", 0)):
            record = {**image, "purpose": purpose, "technical": flag}
            with self.subTest(purpose=purpose, flag=flag), self.assertRaisesRegex(RouterError, "conflicts with purpose"):
                check_content({**data, "posts": [{"channel": "wechat", "images": [record]}]})

    def test_technical_plan_keeps_final_image_verification_for_generation(self):
        panel = evidence_panel()
        image = {**BRIEF, "image_id": "diagram", "purpose": "technical-evidence", "technical_panels": [panel]}
        data = {"schema_version": 1, "stage": "visual-plan", "posts": [
            {"channel": "wechat", "images": [image]},
        ]}
        result = check_content(data)
        self.assertEqual((result["status"], result["channels"]["wechat"]["images_passed"]), ("passed", 0))
        panel["visual_check"] = "not-run"
        self.assertEqual(check_content(data)["status"], "passed")
        panel.update(visual_check="passed", visual_evidence=["declared proof"])
        with self.assertRaisesRegex(RouterError, "excludes final-image verification"):
            check_content(data)

    def test_each_technical_panel_needs_two_passing_evidence_records(self):
        data = image_delivery(2)
        technical = data["posts"][0]["images"][0]
        panel = dict(evidence_panel(), fact_check="passed", fact_evidence=["compare source values"],
                     visual_check="passed", visual_evidence=["inspect final export"])
        technical.update(purpose="technical-evidence", technical=True,
                         technical_panels=[panel, dict(panel, locator="Figure 2")])
        result = check_content(data)
        self.assertEqual((result["status"], result["authenticity"]), ("passed", "not-verified"))
        self.assertEqual(result["channels"]["wechat"]["images_passed"], 2)
        second = technical["technical_panels"][1]
        second["visual_check"] = "failed"
        with self.assertRaisesRegex(RouterError, "passing fact and visual checks"):
            check_content(data)
        second["visual_check"] = "passed"
        for key, empty in (("fact_evidence", []), ("visual_evidence", [" "])):
            with self.subTest(key=key), self.assertRaisesRegex(RouterError, key):
                data_with_gap = deepcopy(data)
                data_with_gap["posts"][0]["images"][0]["technical_panels"][1][key] = empty
                check_content(data_with_gap)
        technical["generation"] = {"status": "failed"}
        second["visual_check"] = "failed"
        result = check_content(data)
        self.assertEqual((result["status"], result["channels"]["wechat"]["images_passed"]), ("incomplete", 1))

    def test_templates_use_the_executable_purpose_enum_and_both_stages(self):
        templates = Path(__file__).resolve().parents[1] / "templates"
        schema = json.loads((templates / "content-delivery.schema.json").read_text())
        image = schema["$defs"]["image"]
        self.assertIn("purpose", image["required"])
        self.assertEqual(set(image["properties"]["purpose"]["enum"]), set(get_args(ImagePurpose)))
        for stage, passed_images in (("visual-plan", 0), ("image-generation", 2)):
            with self.subTest(stage=stage):
                data = json.loads((templates / f"content-{stage}.example.json").read_text())
                self.assertEqual(data["stage"], stage)
                result = check_content(data)
                self.assertEqual((result["status"], result["authenticity"]), ("passed", "not-verified"))
                self.assertEqual(result["channels"]["wechat"]["images_passed"], passed_images)

    def test_exact_count_and_unknown_output(self):
        data = image_delivery()
        self.assertEqual(check_content(data)["channels"]["wechat"]["images_passed"], 6)
        post = data["posts"][0]
        post["images"][5]["generation"] = {"status": "unknown"}
        self.assertEqual(check_content(data)["status"], "incomplete")
        self.assertEqual(check_content(data)["channels"]["wechat"]["images_passed"], 5)
        del post["images"][5]
        with self.assertRaisesRegex(RouterError, "requested count"):
            check_content(data)

    def test_collage_crops_call_reuse_file_reuse_and_wrong_ratio_fail(self):
        cases = [
            ({"canvas": "collage"}, "uncropped generation"),
            ({"derived_from": "single"}, "uncropped generation"),
            ({"n": 2}, "uncropped generation"),
            ({"call_id": "call-0"}, "uncropped generation"),
            ({"artifact_sha256": "0" * 64}, "distinct artifact digest"),
            ({"artifact_path": "file-0.png"}, "distinct artifact path"),
            ({"width": 1440}, "planned ratio"),
        ]
        for fields, message in cases:
            with self.subTest(fields=fields), self.assertRaisesRegex(RouterError, message):
                data = image_delivery()
                data["posts"][0]["images"][5]["generation"].update(fields)
                check_content(data)

    def test_explicit_collage_is_one_canvas_and_plans_cannot_claim_generation(self):
        data = image_delivery(1)
        post = data["posts"][0]
        post["layout"] = post["images"][0]["generation"]["canvas"] = "collage"
        self.assertEqual(check_content(data)["channels"]["wechat"]["images_passed"], 1)
        data["stage"] = "visual-plan"
        with self.assertRaisesRegex(RouterError, "excludes generation"):
            check_content(data)
        del post["images"][0]["generation"]
        self.assertEqual(check_content(data)["channels"]["wechat"]["images_passed"], 0)
        data["publication"] = "published"
        with self.assertRaisesRegex(RouterError, "claim publication"):
            check_content(data)

    def test_technical_exact_values_need_a_deterministic_method_and_independent_evidence(self):
        data = image_delivery(1)
        panel = dict(evidence_panel(), exact_data=True, method="generated", fact_check="passed",
                     fact_evidence=["table extraction"], visual_check="unknown")
        data["posts"][0]["images"][0].update(purpose="technical-evidence", technical_panels=[panel])
        with self.assertRaisesRegex(RouterError, "programmatic rendering"):
            check_content(data)
        panel["method"] = "programmatic"
        with self.assertRaisesRegex(RouterError, "fact and visual checks"):
            check_content(data)
        panel.update(visual_check="passed", visual_evidence=["final visual readback"])
        self.assertEqual(check_content(data)["status"], "passed")

    def test_generated_asset_readback_detects_a_stale_digest(self):
        data = image_delivery(1)
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            artifact = root / "file-0.png"
            artifact.write_bytes(b"new image evidence")
            with self.assertRaisesRegex(RouterError, "different digest"):
                check_content(data, artifact_root=root)
            data["posts"][0]["images"][0]["generation"]["artifact_sha256"] = sha256_hex(artifact.read_bytes())
            self.assertEqual(check_content(data, artifact_root=root)["artifact_readback"], "checked")


class FeedbackDecisionTests(unittest.TestCase):
    repository = "hilt21/project-router"
    identity = {"project_id": "content-studio", "snapshot_sha": "a" * 40}

    def test_a_nontrigger_cannot_schedule_feedback_even_with_write_authorization(self):
        result = feedback_next({"trigger": "none", "write_authorized": True}, self.repository)
        self.assertEqual(result["action"], "none")
        self.assertFalse(result["mutations_authorized"])

    def test_same_repo_duplicate_wins_and_bogus_issue_urls_are_rejected(self):
        data = {**self.identity, "trigger": "correction", "issue_lookup": "found", "write_authorized": True,
                "issue_url": f"https://github.com/{self.repository}/issues/8"}
        self.assertEqual(feedback_next(data, self.repository)["action"], "link-existing")
        data["issue_url"] = "https://github.com/other/project-router/issues/8"
        with self.assertRaisesRegex(RouterError, "router repository"):
            feedback_next(data, self.repository)

    def test_unknown_lookup_and_missing_authorization_each_keep_a_draft(self):
        data = {**self.identity, "trigger": "observed-failure", "write_authorized": True}
        self.assertEqual(feedback_next(data, self.repository)["action"], "draft")
        data.update(issue_lookup="not-found", write_authorized=False)
        self.assertEqual(feedback_next(data, self.repository)["action"], "draft")
        data["write_authorized"] = True
        result = feedback_next(data, self.repository)
        self.assertEqual(result["action"], "request-host-write")
        self.assertFalse(result["mutations_authorized"])


class ReadingHandoffTests(unittest.TestCase):
    source = {"reading_id": "workshop", "expressions": [
        {"id": "branch", "kind": "diagram"}, {"id": "thresholds", "kind": "interaction"},
        {"id": "lost", "kind": "table"},
    ]}
    delivery = {"reading_id": "workshop", "publication": "draft", "expressions": [
        {"id": "branch", "disposition": "rebuilt", "target": "preview.html#branch"},
        {"id": "thresholds", "disposition": "retained", "target": "preview.html#thresholds",
         "display": "passed", "display_evidence": ["markup observed"], "behavior": "not-run"},
        {"id": "lost", "disposition": "unrecoverable", "reason": "No source beyond the title"},
    ]}

    def test_per_expression_coverage_targets_and_draft_state(self):
        data = deepcopy(self.delivery)
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(RouterError, "target file is missing"):
                check_handoff(self.source, data, artifact_root=root)
            page = root / "preview.html"
            page.write_text("<div id='branch'></div>")
            with self.assertRaisesRegex(RouterError, "matching HTML anchor"):
                check_handoff(self.source, data, artifact_root=root)
            page.write_text("<div id='branch'></div><div id='thresholds'></div>")
            self.assertEqual(check_handoff(self.source, data, artifact_root=root)["coverage"], 3)
        data["publication"] = "saved"
        with self.assertRaisesRegex(RouterError, "Draft scope"):
            check_handoff(self.source, data, draft_only=True)
        data["expressions"].pop()
        with self.assertRaisesRegex(RouterError, "scoped expression IDs"):
            check_handoff(self.source, data)

    def test_display_never_stands_in_for_behavior_or_publication(self):
        data = deepcopy(self.delivery)
        item = data["expressions"][1]
        item["behavior"] = "passed"
        with self.assertRaisesRegex(RouterError, "own evidence"):
            check_handoff(self.source, data)
        item.update(behavior_evidence=["observed 10, 20, 40"], static_fallback=True)
        with self.assertRaisesRegex(RouterError, "live interaction"):
            check_handoff(self.source, data)
        item["static_fallback"] = False
        data.update(publication="published", public_url="https://example.com/preview")
        with self.assertRaisesRegex(RouterError, "public readback"):
            check_handoff(self.source, data)

    def test_targets_may_share_a_component_only_via_explicit_merge(self):
        data = deepcopy(self.delivery)
        first, second, _ = data["expressions"]
        second["target"] = first["target"]
        with self.assertRaisesRegex(RouterError, "explicit equivalent merge"):
            check_handoff(self.source, data)
        second.update(disposition="merged", reason="Both functions are shown in the shared component")
        self.assertEqual(check_handoff(self.source, data)["status"], "passed")
