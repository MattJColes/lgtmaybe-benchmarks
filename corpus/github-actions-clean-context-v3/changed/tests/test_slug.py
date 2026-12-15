import unittest

from src.slug import slugify


class SlugTest(unittest.TestCase):
    def test_slugify(self) -> None:
        self.assertEqual(slugify("Hello, World!"), "hello-world")
