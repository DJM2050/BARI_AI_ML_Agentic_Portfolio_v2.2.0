# BARI PI — Local Vision Inference

## Purpose and boundary

The optional `YOLODetectorProvider` connects a locally provisioned Ultralytics YOLO object-detection model to the existing BARI PI `InspectionFrame` and `Detection` contracts. It loads a local `.pt` or `.onnx` file, runs inference on one local image, normalizes pixel boxes to 0–1 coordinates, records a SHA-256-derived model version identifier and returns a validated frame for the existing inspection evaluator.

This is an inference adapter, not a trained BARI defect model. No model weights or sample photos are bundled, no remote model/image URLs are accepted, and weights are never downloaded automatically. The detector class names must be mapped to BARI's domain labels (for example `cable_damage` → `damaged_cable`). An unrecognized class remains unclassified by the inspection rules; it must not be assumed safe.

## Install the optional inference dependency

```bash
python -m pip install -e ".[api,dev,vision]"
```

## Run a local inspection

```python
from datetime import datetime, timezone
from bari_pi.core import Domain
from bari_pi.vision import evaluate_inspection
from bari_pi.vision_inference import YOLODetectorProvider

detector = YOLODetectorProvider(
    weights_path="/opt/bari-pi/models/approved-custom-detector.onnx",
    label_map={
        "cable_damage": "damaged_cable",
        "missing_component": "missing_hardware",
        "rack_hotspot": "hot_spot",
    },
    max_image_bytes=50 * 1024 * 1024,
)

frame = detector.inspect_image(
    "/var/lib/bari-pi/inspection/site-01-frame.jpg",
    domain=Domain.TELECOM,
    source_id="site-01",
    captured_at=datetime.now(timezone.utc),
    minimum_confidence=0.55,
    image_size=640,
)

# Deterministic BARI PI rules are a separate stage from model inference.
inspection = evaluate_inspection(frame, minimum_confidence=0.55)
print(inspection.risk, inspection.findings)
```

The adapter does not upload the image or write the inspection result to the API. An authorized application can serialize the frame metadata and send it to `POST /v1/inspections/evaluate`; image bytes remain under the local application's data-handling controls.

## Model and class preparation

- Use a model trained and validated for the target domain and camera conditions. Generic pretrained COCO weights do not establish telecom cable damage, facility thermal faults or robotics restricted-zone performance.
- Maintain a reviewed class mapping to BARI PI's rule labels. The adapter does not silently invent a mapping.
- Preserve the model file's provenance, training dataset lineage, evaluation metrics, approval record and release version outside the model hash.
- The adapter's SHA-256-derived version identifies the exact weight bytes but does not prove authenticity, integrity at runtime, training quality or approval.
- Treat PyTorch `.pt` checkpoints as executable/trusted artifacts. Only load model files from an approved source with verified provenance. Prefer an approved ONNX artifact where the deployment runtime and validation support it.
- Test precision, recall, false positives, false negatives, calibration, environmental robustness and class-specific failure modes before any operational use.

## Input and output limits

- Only local image files with supported image suffixes are accepted; HTTP/HTTPS URLs and remote sources are rejected.
- Default image size limit is 50 MiB; it can be configured up to 500 MiB.
- Default inference size is 640 and is bounded from 128 to 2048.
- A single image must return exactly one model result and at most 500 detections.
- Boxes are normalized using the model result's original image dimensions and validated by the existing BARI inspection contract.
- The adapter does not persist source images, render annotated copies, create work orders, dispatch missions or invoke equipment controls.

## Acceptance and limitations

Hosted CI tests the adapter with a deterministic fake model and synthetic image bytes. It verifies weight hashing, local-file checks, class mapping, normalized boxes and fail-closed malformed output handling. CI does not install Ultralytics, download weights, run GPU inference or validate a trained defect model.

Before a controlled pilot, the owner must supply approved domain-specific model weights and representative labeled datasets, complete independent model evaluation, validate camera/image handling and approve the inference runtime. No detection output is a safety signal or a certified condition assessment.
