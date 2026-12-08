import unittest
from console_image_paste import should_forward, save_clipboard_image, image_reference
from pathlib import Path
import tempfile
import json
from PIL import Image

class ImagePasteTests(unittest.TestCase):
    def test_only_focused_owned_console_with_image(self):
        self.assertTrue(should_forward(0x56, True, False, 100, 100, True))
        for kw in ({'vk':65},{'ctrl':False},{'alt':True},{'foreground':101},{'owner':0},{'has_image':False},{'injected':True}):
            args=dict(vk=0x56,ctrl=True,alt=False,foreground=100,owner=100,has_image=True)
            args.update(kw)
            self.assertFalse(should_forward(**args),kw)

    def test_image_saved_in_bound_project_with_pixels_and_unique_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / 'Client project'; project.mkdir()
            session = root / 'session'; session.mkdir()
            (session / 'session.json').write_text(json.dumps({'project_path':str(project)}))
            source = Image.new('RGB', (17, 13), (20, 80, 120))
            first = save_clipboard_image(session, lambda:source)
            second = save_clipboard_image(session, lambda:source)
            self.assertNotEqual(first,second)
            self.assertEqual(first.parent,project / 'CLI Attachments')
            with Image.open(first) as result:
                self.assertEqual(result.format,'PNG')
                self.assertEqual(result.size,source.size)
                self.assertEqual(result.tobytes(),source.tobytes())
            self.assertIn(first.as_posix(),image_reference(first))
            self.assertNotIn('\n',image_reference(first))

    def test_missing_project_does_not_read_clipboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'session.json').write_text('{}')
            def forbidden():
                self.fail('Clipboard read without bound project')
            with self.assertRaises(ValueError):
                save_clipboard_image(root,forbidden)

    def test_nonimage_clipboard_does_not_save_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'session.json').write_text(json.dumps({'project_path':str(root)}))
            with self.assertRaises(ValueError):
                save_clipboard_image(root,lambda:['C:/existing.png'])
            self.assertFalse((root/'CLI Attachments').exists())

if __name__=='__main__': unittest.main()
