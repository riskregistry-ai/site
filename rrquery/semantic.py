"""Local MiniLM inference and exact cosine search over one registry edition."""

import numpy as np
from onnxruntime import InferenceSession, SessionOptions
from tokenizers import Tokenizer


class Encoder:
    def __init__(self, folder):
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding()
        options = SessionOptions()
        options.intra_op_num_threads = 2
        self.session = InferenceSession(
            str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def encode(self, texts):
        batches = []
        for i in range(0, len(texts), 32):
            tokens = self.tokenizer.encode_batch(texts[i : i + 32])
            mask = np.array([t.attention_mask for t in tokens], dtype=np.int64)
            inputs = {
                "input_ids": np.array([t.ids for t in tokens], dtype=np.int64),
                "attention_mask": mask,
                "token_type_ids": np.zeros_like(mask),
            }
            hidden = self.session.run(None, inputs)[0]
            # Mean pooling without padding, then unit length for cosine similarity.
            vectors = (hidden * mask[:, :, None].astype(np.float32)).sum(axis=1)
            vectors /= mask.sum(axis=1, keepdims=True)
            batches.append(vectors / np.linalg.norm(vectors, axis=1, keepdims=True))
        return np.concatenate(batches)


class VectorIndex:
    def __init__(self, encoder, path):
        self.encoder = encoder
        with np.load(path, allow_pickle=False) as data:
            self.ids = data["ids"].tolist()
            self.summaries = data["summaries"]
            self.phrases = data["phrases"]
            self.starts = data["starts"]

    def __call__(self, query):
        vector = self.encoder.encode([query])[0]
        # Balance the whole risk against its best individual example. A risk
        # with more examples gets no extra votes for the same incident.
        best = np.maximum.reduceat(self.phrases @ vector, self.starts)
        scores = (self.summaries @ vector + best) / 2
        cutoff = max(0.35, scores.max() - 0.10)
        return [
            self.ids[i]
            for i in np.argsort(-scores, kind="stable")
            if scores[i] >= cutoff
        ]
