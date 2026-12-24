"""Local CLS encoder and fingerprinted cache. No downloads or outbound requests."""
import hashlib
from pathlib import Path


def digest(s):
    return hashlib.sha256(s.encode("utf8")).hexdigest()


class Encoder:
    def __init__(self, directory):
        import os
        os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np
        p = Path(directory)
        tok = p/"tokenizer.json"
        weights = p/"model_quantized.onnx"
        self.signature = hashlib.sha256(tok.read_bytes()+weights.read_bytes()).hexdigest()
        self.tokenizer = Tokenizer.from_file(str(tok))
        self.tokenizer.enable_truncation(max_length=512)
        self.tokenizer.enable_padding()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        self.session = ort.InferenceSession(str(weights), opts, providers=["CPUExecutionProvider"])

    def encode(self, texts):
        np = self.np
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        out = []
        for i in range(0, len(order), 16):
            batch = self.tokenizer.encode_batch([texts[j] for j in order[i:i+16]])
            arrays = {name:np.array([getattr(t,key) for t in batch],dtype=np.int64)
                      for name,key in [('input_ids','ids'),('attention_mask','attention_mask'),
                                       ('token_type_ids','type_ids')]}
            v = self.session.run(None,{a.name:arrays[a.name] for a in self.session.get_inputs()})[0][:,0,:]
            out.append(v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9))
        return np.vstack(out)[np.argsort(order)]

    def index(self, rows, path):
        items = [r for r in rows if not r["blocked"]]
        if not items:
            raise ValueError("无合格语料")
        matrix = self.encode([r["raw"] for r in items])
        temp = path.with_suffix(".tmp.npz")
        self.np.savez_compressed(temp, signature=self.signature, ids=[r['id'] for r in items],
                                hashes=[digest(r["raw"]) for r in items], vectors=matrix)
        temp.replace(path)
        return len(items)

    def open(self, rows, path):
        with self.np.load(path,allow_pickle=False) as cache:
            if str(cache["signature"]) != self.signature:
                raise ValueError("向量模型已更换，请重建索引")
            current = {r['id']:digest(r['raw']) for r in rows if not r["blocked"]}
            ok = [(i,k) for i,(k,h) in enumerate(zip(cache["ids"].tolist(),cache["hashes"].tolist()))
                  if current.get(k)==h]
            if len(ok)!=len(current) or not ok:
                raise ValueError("语料发生变化或为空，请重建索引")
            self.ids = [k for _,k in ok]
            self.vectors = cache["vectors"][[i for i,_ in ok]]
        return self

    def search(self, query):
        scores = self.vectors @ self.encode([query])[0]
        return dict(zip(self.ids,scores.tolist()))
