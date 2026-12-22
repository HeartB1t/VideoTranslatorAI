"""Run Wav2Lip's inference.py so that frames without a face are left as they are.

Upstream stops at the first frame where it finds no face, so one black cut
loses the lip sync of the whole video. This script loads the same inference.py
in the same process and only wraps its face detection:

    python wav2lip_launcher.py /path/to/Wav2Lip/inference.py <inference.py options>

It needs --nosmooth: smoothing would mix the placeholder boxes into real ones.
"""

import os
import sys


def tolerate_missing_faces(inference) -> bool:
    """Wrap the module's face_detect; False if upstream has changed too much."""
    original = getattr(inference, "face_detect", None)
    aligner = getattr(getattr(inference, "face_detection", None), "FaceAlignment", None)
    detect = getattr(aligner, "get_detections_for_batch", None)
    if not (callable(original) and callable(detect)
            and callable(getattr(inference, "main", None))):
        return False
    missing: list[bool] = []      # one flag per frame

    def get_detections_for_batch(self, images):
        try:
            rects = detect(self, images)
        except RuntimeError:
            missing.clear()       # out of memory: upstream restarts from the first frame
            raise
        missing.extend(rect is None for rect in rects)
        return [(0, 0, 1, 1) if rect is None else rect for rect in rects]

    def face_detect(images):
        missing.clear()
        faces = original(images)
        if not len(missing) == len(faces) == len(images):
            raise RuntimeError("Unexpected Wav2Lip face detection result")
        if all(missing):
            raise ValueError("Face not detected! No frame of the video contains a face.")
        for i, image in enumerate(images):
            if missing[i]:
                # The result is pasted into frame[y1:y2, x1:x2]: one pixel past
                # the corner is an empty area, so the frame does not change.
                height, width = image.shape[:2]
                faces[i] = [faces[i][0], (height, height + 1, width, width + 1)]
        if any(missing):
            print(f"Frames without a face, left unchanged: {sum(missing)} of {len(missing)}")
        return faces

    aligner.get_detections_for_batch = get_detections_for_batch
    inference.face_detect = face_detect
    return True


def main() -> None:
    import importlib.util
    import runpy

    del sys.argv[0]               # inference.py parses sys.argv while it loads
    script = sys.argv[0]
    sys.path.insert(0, os.path.dirname(script))
    spec = importlib.util.spec_from_file_location("inference", script)
    inference = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inference)
    if tolerate_missing_faces(inference):
        inference.main()
    else:
        print("Unknown Wav2Lip version: every frame must contain a face")
        runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    # Python puts this folder first in sys.path, where our secrets.py would hide
    # the standard module that numpy needs.
    _here = os.path.dirname(os.path.realpath(__file__))
    sys.path[:] = [p for p in sys.path if os.path.realpath(p) != _here]
    main()
