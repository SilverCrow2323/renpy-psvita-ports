import copy
import json
import unittest
from pathlib import Path

from tools.validate_port_catalog import (
    CatalogError,
    load_and_validate,
    validate_catalog,
    validate_readme_directory,
)

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "catalog" / "ports.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")


class PortCatalogTests(unittest.TestCase):
    def test_versioned_catalog_and_readme_are_aligned(self):
        catalog = load_and_validate(ROOT)
        self.assertEqual(len(catalog["records"]), 8)
        self.assertEqual(
            sum(record["ownership"] == "owned" for record in catalog["records"]),
            7,
        )
        self.assertEqual(
            sum(record["ownership"] == "external-collaboration" for record in catalog["records"]),
            1,
        )

    def test_schema_version_rejects_boolean_and_non_integer_values(self):
        for value in (True, False, "1", 1.0, None):
            data = copy.deepcopy(CATALOG)
            data["schema_version"] = value
            with self.subTest(value=value), self.assertRaisesRegex(CatalogError, "schema_version 1"):
                validate_catalog(data)

    def test_source_urls_reject_unicode_format_controls_and_surrogates(self):
        for marker in ("\\u202e", "\\u200b", "\\u0085", "\\ud800"):
            data = copy.deepcopy(CATALOG)
            data["records"][0]["source_url"] = "https://example.test/" + marker
            with self.subTest(marker=marker), self.assertRaisesRegex(CatalogError, "clean HTTPS URL"):
                validate_catalog(data)

    def test_title_ids_must_be_unique(self):
        data = copy.deepcopy(CATALOG)
        data["records"][1]["title_id"] = data["records"][0]["title_id"]
        with self.assertRaisesRegex(CatalogError, "title_id is duplicated"):
            validate_catalog(data)

    def test_owned_repositories_must_belong_to_the_account(self):
        data = copy.deepcopy(CATALOG)
        data["records"][0]["repository"] = "someone-else/Don-t-OpenYourVita"
        with self.assertRaisesRegex(CatalogError, "owned ports must belong"):
            validate_catalog(data)

    def test_external_collaboration_keeps_upstream_owner_and_maintainer(self):
        data = copy.deepcopy(CATALOG)
        external = data["records"][-1]
        external["repository"] = "SilverCrow2323/Harvest-December-Reharvested-Portable"
        with self.assertRaisesRegex(CatalogError, "external collaboration must retain"):
            validate_catalog(data)

    def test_source_urls_cannot_embed_credentials(self):
        data = copy.deepcopy(CATALOG)
        data["records"][0]["source_url"] = "https://user:password@example.org/game"
        with self.assertRaisesRegex(CatalogError, "without credentials"):
            validate_catalog(data)

    def test_title_id_evidence_path_cannot_escape_repository(self):
        data = copy.deepcopy(CATALOG)
        data["records"][0]["title_id_source"] = "../outside/param.sfo"
        with self.assertRaisesRegex(CatalogError, "remain inside"):
            validate_catalog(data)

    def test_hub_does_not_promote_unverified_gameplay_compatibility(self):
        data = copy.deepcopy(CATALOG)
        data["records"][0]["compatibility_status"] = "works-on-device"
        with self.assertRaisesRegex(CatalogError, "compatibility requires"):
            validate_catalog(data)

    def test_readme_directory_rejects_duplicate_owned_links(self):
        duplicate = "\n- Duplicate: https://github.com/SilverCrow2323/Don-t-OpenYourVita\n"
        marker = "\n## Other Ren'Py Vita Ports"
        altered = README.replace(marker, duplicate + marker, 1)
        with self.assertRaisesRegex(CatalogError, "README available-port links differ"):
            validate_readme_directory(altered, validate_catalog(CATALOG))


if __name__ == "__main__":
    unittest.main()
