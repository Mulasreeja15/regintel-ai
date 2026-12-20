from pathlib import Path
from urllib.request import urlopen
from hashlib import sha256
import shutil
assets = {'ThirdPartyNotices.txt': ('https://raw.githubusercontent.com/microsoft/onnxruntime/v1.20.1/ThirdPartyNotices.txt', 'cf7342f7ba482ef715ae58f5f497a8d3564fa255164175aea324cd293c5701a0'), 'ort-wasm-simd-threaded.mjs': ('https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/ort-wasm-simd-threaded.mjs', '745eb7c0ce6f18a6aa521971b2877babc7ffb27eecb58ab3bc6e5ef4692672e8'), 'ort-wasm-simd-threaded.wasm': ('https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/ort-wasm-simd-threaded.wasm', '207d02be4591c156b0a98f024f3d58005b5b04c92274d759fb390338c63559ea'), 'model_quint8_avx2.onnx': ('https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/onnx/model_quint8_avx2.onnx', 'b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21'), 'ort.wasm.min.js': ('https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/ort.wasm.min.js', 'e66568724f8848e57cc2a56e4bea3a5b86ce3ff81b2da11eac8ed7ab02b27bd4'), 'ORT-LICENSE.txt': ('https://raw.githubusercontent.com/microsoft/onnxruntime/v1.20.1/LICENSE', '2f07c72751aed99790b8a4869cf2311df85a860b22ded05fa22803587a48922c'), 'vocab.txt': ('https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/vocab.txt', '07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3'), 'MiniLM-LICENSE.txt': ('https://www.apache.org/licenses/LICENSE-2.0.txt', 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30')}
root = Path(__file__).resolve().parent
dest = root/'runtime'
dest.mkdir(exist_ok=True)
for name,(url,digest) in assets.items():
    path = dest/name
    if path.exists() and sha256(path.read_bytes()).hexdigest()==digest:
        continue
    print('Downloading', name)
    data = urlopen(url,timeout=120).read()
    if sha256(data).hexdigest()!=digest:
        raise ValueError('Checksum mismatch for '+name)
    path.write_bytes(data)
