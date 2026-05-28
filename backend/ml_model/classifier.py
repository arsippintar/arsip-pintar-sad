import json
import numpy as np
import onnxruntime as ort

from transformers import AutoTokenizer
from scipy.special import softmax


# ================= PATH =================
MODEL_PATH = "./ml_model/model.onnx"

TOKENIZER_PATH = "./ml_model/tokenizer"

LABEL_PATH = "./ml_model/labels.json"

CONFIDENCE_THRESHOLD = 0.60


# ================= LOAD LABELS =================
with open(LABEL_PATH, "r") as f:
    LABELS = json.load(f)


# ================= LOAD TOKENIZER =================
tokenizer = AutoTokenizer.from_pretrained(
    TOKENIZER_PATH
)


# ================= LOAD ONNX =================
ort_session = ort.InferenceSession(
    MODEL_PATH,
    providers=["CPUExecutionProvider"]
)


# ================= CLASSIFY =================
def classify_text(text: str):

    encoding = tokenizer(
        text,
        truncation=True,
        padding="max_length",
        max_length=256,
        return_tensors="np"
    )

    ort_inputs = {
        "input_ids": encoding["input_ids"].astype(np.int64),
        "attention_mask": encoding["attention_mask"].astype(np.int64)
    }

    outputs = ort_session.run(
        None,
        ort_inputs
    )

    logits = outputs[0]

    probabilities = softmax(
        logits,
        axis=1
    )

    predicted_class = int(
        np.argmax(probabilities)
    )

    confidence = float(
        probabilities[0][predicted_class]
    )

    label = LABELS[str(predicted_class)]

    status = (
        "classified"
        if confidence >= CONFIDENCE_THRESHOLD
        else "needs_review"
    )

    return {
        "label": label,
        "confidence": round(confidence, 4),
        "status": status
    }