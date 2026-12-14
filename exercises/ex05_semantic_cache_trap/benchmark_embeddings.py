"""So sánh trigram với embedding multilingual-e5-small chạy cục bộ."""

import argparse
import csv
from pathlib import Path
from statistics import mean

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from trap import entity_guard, evaluate_threshold, load_pairs, score_pairs


def e5_vectors(texts, model_dir):
    tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>"), pad_token="<pad>")
    tokenizer.enable_truncation(max_length=512)
    encoded = tokenizer.encode_batch([f"query: {text}" for text in texts])
    attention = np.asarray([item.attention_mask for item in encoded], dtype=np.int64)
    inputs = {
        "input_ids": np.asarray([item.ids for item in encoded], dtype=np.int64),
        "attention_mask": attention,
        "token_type_ids": np.asarray([item.type_ids for item in encoded], dtype=np.int64),
    }
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    session = ort.InferenceSession(
        str(model_dir / "model_quantized.onnx"), options, providers=["CPUExecutionProvider"]
    )
    states, = session.run(["last_hidden_state"], {entry.name: inputs[entry.name] for entry in session.get_inputs()})
    mask = attention[..., None]
    return (states * mask).sum(axis=1) / mask.sum(axis=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path, help="Directory with tokenizer.json and model_quantized.onnx")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    pairs = load_pairs()
    texts = list(dict.fromkeys(pair[key] for pair in pairs for key in ("cached", "incoming")))
    vectors = dict(zip(texts, e5_vectors(texts, args.model_dir)))
    trigram, e5 = score_pairs(pairs), score_pairs(pairs, embed_fn=vectors.__getitem__)

    with args.output.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["pair", "same_answer", "trigram_similarity", "e5_similarity", "entity_guard"])
        for index, (baseline, candidate) in enumerate(zip(trigram, e5), start=1):
            writer.writerow([
                index, int(candidate["same_answer"]), baseline["similarity"], candidate["similarity"],
                int(entity_guard(candidate["cached"], candidate["incoming"])),
            ])

    for name, scored in (("trigram", trigram), ("multilingual-e5-small", e5)):
        para = mean(pair["similarity"] for pair in scored if pair["same_answer"])
        near = mean(pair["similarity"] for pair in scored if not pair["same_answer"])
        print(f"{name}: mean paraphrase={para:.4f}, mean near-miss={near:.4f}")
        for threshold in (0.80, 0.85, 0.90, 0.95):
            plain = evaluate_threshold(scored, threshold)
            guarded = evaluate_threshold(scored, threshold, guard=entity_guard)
            print(f"  {threshold:.2f}  hits={plain['hits']}  false={plain['false_hits']} "
                  f"({plain['false_hit_rate']:.1%})  guarded={guarded['hits']} hits, "
                  f"{guarded['false_hits']} false")


if __name__ == "__main__":
    main()
