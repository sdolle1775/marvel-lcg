from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from engine.file.thumbnail import THUMBNAIL_WIDTH, load_thumbnail


def picture(width: int, height: int) -> bytes:
    output = BytesIO()
    Image.effect_noise((width, height), 60).convert("RGB").save(output, format="PNG")
    return output.getvalue()


class TestThumbnail(unittest.TestCase):

    def test_large_artwork_is_shrunk_and_stored_once(self):
        with tempfile.TemporaryDirectory() as root:
            source = picture(720, 1000)
            small = load_thumbnail(source, Path(root))
            with Image.open(BytesIO(small)) as image:
                self.assertEqual(image.size, (THUMBNAIL_WIDTH, 500))
            self.assertLess(len(small), len(source))
            stored, = Path(root).iterdir()
            stored.write_bytes(b"stored copy")
            self.assertEqual(load_thumbnail(source, Path(root)), b"stored copy")

    def test_small_or_unreadable_artwork_is_returned_unchanged(self):
        with tempfile.TemporaryDirectory() as root:
            for source in (picture(100, 140), b"not an image"):
                self.assertEqual(load_thumbnail(source, Path(root)), source)
            self.assertEqual(list(Path(root).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
