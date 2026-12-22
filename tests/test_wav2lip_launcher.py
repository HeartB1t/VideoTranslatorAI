"""The launcher that keeps Wav2Lip going when some frames have no face."""

import contextlib
import io
import tempfile
import textwrap
import types
import unittest
from pathlib import Path

import numpy as np

from videotranslator.lipsync import apply_lipsync
from videotranslator.wav2lip_launcher import tolerate_missing_faces

FACE = (2, 1, 6, 5)               # x1, y1, x2, y2


def fake_inference(batch_size=2, out_of_memory_above=99):
    """A module with the parts of inference.py that the launcher relies on.

    A frame has a face when its first pixel is not 0.
    """
    class FaceAlignment:
        calls = 0

        def get_detections_for_batch(self, images):
            FaceAlignment.calls += 1
            # The first batch passes, so that a retry would count it twice.
            if FaceAlignment.calls > 1 and len(images) > out_of_memory_above:
                raise RuntimeError("CUDA out of memory")
            return [FACE if image[0, 0, 0] else None for image in images]

    module = types.SimpleNamespace(
        face_detection=types.SimpleNamespace(FaceAlignment=FaceAlignment),
        main=lambda: None)

    def face_detect(images):
        size = batch_size
        while True:
            rects = []
            try:
                for i in range(0, len(images), size):
                    rects.extend(FaceAlignment().get_detections_for_batch(
                        np.array(images[i:i + size])))
                break
            except RuntimeError:
                size //= 2
        if None in rects:
            raise ValueError("Face not detected! in all the frames")
        return [[image[y1:y2, x1:x2], (y1, y2, x1, x2)]
                for image, (x1, y1, x2, y2) in zip(images, rects)]

    module.face_detect = face_detect
    return module


def frames(faces):
    return [np.full((8, 10, 3), 50 if face else 0, np.uint8) for face in faces]


def changed(images, results):
    """Paste a generated mouth as inference.py does; True for the frames it changed."""
    out = []
    for image, (crop, (y1, y2, x1, x2)) in zip(images, results):
        assert crop.size and y2 > y1 and x2 > x1          # cv2.resize needs both
        frame = image.copy()
        frame[y1:y2, x1:x2] = np.full((y2 - y1, x2 - x1, 3), 200, np.uint8)
        out.append(not np.array_equal(frame, image))
    return out


class TolerateMissingFacesTests(unittest.TestCase):
    def detect(self, faces, **kwargs):
        module = fake_inference(**kwargs)
        self.assertTrue(tolerate_missing_faces(module))
        images = frames(faces)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            results = module.face_detect(images)
        return images, results, out.getvalue()

    def test_only_the_frames_with_a_face_change(self):
        for faces in ([0, 1, 1], [1, 0, 1], [1, 1, 0], [1] + [0] * 9, [0] * 9 + [1]):
            with self.subTest(faces=faces):
                images, results, log = self.detect(faces)
                self.assertEqual(changed(images, results), [bool(face) for face in faces])
                self.assertIn(f"{faces.count(0)} of {len(faces)}", log)

    def test_a_video_with_faces_everywhere_is_not_altered(self):
        images, results, log = self.detect([1, 1, 1])
        x1, y1, x2, y2 = FACE
        self.assertEqual([coords for _, coords in results], [(y1, y2, x1, x2)] * 3)
        self.assertEqual(log, "")

    def test_a_smaller_batch_after_out_of_memory_keeps_the_frames_aligned(self):
        faces = [0, 1, 1, 0, 1, 0, 1]
        images, results, _ = self.detect(faces, batch_size=4, out_of_memory_above=2)
        self.assertEqual(changed(images, results), [bool(face) for face in faces])

    def test_no_face_at_all_still_fails(self):
        with self.assertRaisesRegex(ValueError, "Face not detected"):
            self.detect([0, 0, 0])

    def test_an_unknown_version_is_left_alone(self):
        for name in ("face_detect", "face_detection", "main"):
            with self.subTest(missing=name):
                module = fake_inference()
                delattr(module, name)
                before = dict(vars(module))
                self.assertFalse(tolerate_missing_faces(module))
                self.assertEqual(vars(module), before)


class LauncherProcessTests(unittest.TestCase):
    """apply_lipsync against a small inference.py, in a real process."""

    HEAD = """
        import argparse, secrets, sys
        import audio                        # a module of the Wav2Lip folder
        secrets.token_hex(4)                # the standard module, not ours
        parser = argparse.ArgumentParser()
        for name in ("checkpoint_path", "face", "audio", "outfile"):
            parser.add_argument("--" + name, required=True)
        parser.add_argument("--nosmooth", action="store_true")
        args = parser.parse_args()
        assert sys.argv[0] == __file__ and args.nosmooth
    """
    FACES = """
        import numpy as np
        import face_detection

        def face_detect(images):
            rects = face_detection.FaceAlignment().get_detections_for_batch(np.array(images))
            if None in rects:
                raise ValueError("Face not detected! in all the frames")
            return [[image, rect] for image, rect in zip(images, rects)]

        def main():
            faces = face_detect([np.zeros((8, 8, 3), np.uint8)] * 3)
            open(args.outfile, "w").write(str(len(faces)))

        if __name__ == "__main__":
            main()
    """
    DETECTOR = """
        class FaceAlignment:
            def get_detections_for_batch(self, images):
                return [(1, 1, 4, 4), None, (1, 1, 4, 4)]
    """
    PLAIN = """
        if __name__ == "__main__":
            open(args.outfile, "w").write("plain")
    """

    def run_lipsync(self, *script):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name) / "Program Files" / "Wav2Lip"
        repo.mkdir(parents=True)
        for name, parts in (("inference.py", script), ("audio.py", ("",)),
                            ("face_detection.py", (self.DETECTOR,))):
            (repo / name).write_text("\n".join(textwrap.dedent(part) for part in parts),
                                     encoding="utf-8")
        log = []
        out = apply_lipsync(
            "in.mp4", "dub.wav", tmp.name, wav2lip_repo=repo,
            wav2lip_model=Path("model.pth"), wav2lip_work_dir=Path(tmp.name) / "work",
            ensure_assets=lambda: None, device_selector=lambda: "cpu", timeout=60,
            log=lambda *args, **kwargs: log.append(args[0]))
        return Path(out).read_text(encoding="utf-8"), "\n".join(log)

    def test_one_frame_without_a_face_does_not_lose_the_lip_sync(self):
        result, log = self.run_lipsync(self.HEAD, self.FACES)
        self.assertEqual(result, "3")
        self.assertIn("left unchanged: 1 of 3", log)

    def test_an_unknown_inference_script_runs_as_it_is(self):
        result, log = self.run_lipsync(self.HEAD, self.PLAIN)
        self.assertEqual(result, "plain")
        self.assertIn("Unknown Wav2Lip version", log)


if __name__ == "__main__":
    unittest.main()
