import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("bundles", ROOT / "scripts/check_bundles.py")
bundles = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundles)


class BundleTests(unittest.TestCase):
    def test_frontmatter_delimiters_must_occupy_their_own_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "example"
            skill.mkdir()
            for description in ['"Use --- to separate sections"', '|\n  Preserve\n  ---\n  within the description']:
                with self.subTest(description=description):
                    (skill / "SKILL.md").write_text(
                        f'---\nname: example\ndescription: {description}\n---\n# Example\n')
                    self.assertEqual(bundles.check(root), [])
            (skill / "SKILL.md").write_text('---\nname: example\ndescription: Example\n')
            self.assertTrue(any("frontmatter" in error for error in bundles.check(root)))

    def test_markdown_examples_are_not_packaged_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "example"
            skill.mkdir()
            (skill / "real file.md").write_text("Reference")
            (skill / "SKILL.md").write_text('---\nname: example\ndescription: Example\n---\n'
                '```markdown\n[Example](missing.md)\n```\n'
                '`[inline sample](also-missing.md)`\n'
                '[Real reference][ref]\n\n[ref]: real%20file.md\n')
            self.assertEqual(bundles.check(root), [])
            with (skill / "SKILL.md").open("a") as file:
                file.write('\n[Broken](missing.md)\n[Outside](../../outside.md)\n')
            errors = bundles.check(root)
            self.assertEqual(len(errors), 2)
            self.assertTrue(any("missing.md" in error for error in errors))
            self.assertTrue(any("outside.md" in error for error in errors))


    def test_markdown_images_check_local_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "example"
            docs = skill / "docs"
            docs.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\nname: example\ndescription: Example\n---\n")
            (docs / "diagram one.png").touch()
            guide = docs / "guide.md"
            guide.write_text(
                "![Included diagram][included]\n\n[included]: diagram%20one.png\n"
                "![Remote image](https://example.com/diagram.png)\n"
                "`![An example](example-only.png)`\n")
            self.assertEqual(bundles.check(root), [])
            with guide.open("a") as file:
                file.write("\n![Missing diagram](missing.png)\n")
            self.assertEqual(bundles.check(root), [
                "example/docs/guide.md: missing/outside local reference missing.png",
            ])


if __name__ == "__main__":
    unittest.main()
