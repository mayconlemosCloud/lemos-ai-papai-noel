# Créditos da realidade aumentada

| Item | Origem | Licença |
|---|---|---|
| `vision_bundle.mjs`, `wasm/` | npm `@mediapipe/tasks-vision` 1.5.0 (Google). Só foi retirada a linha `sourceMappingURL` | Apache 2.0 (`LICENSE`) |
| `modelos/face_landmarker.task` | MediaPipe Models, float16 v1 | Apache 2.0 |
| `modelos/gesture_recognizer.task` | MediaPipe Models, float16 v1 | Apache 2.0 |
| `modelos/selfie_segmenter.tflite` | MediaPipe Models, float16 | Apache 2.0 |
| `modelos/blaze_face_full_range.tflite` | MediaPipe Models, float16 v1 | Apache 2.0 |
| `rosto-canonico.js` | `canonical_face_model.obj` do repositório MediaPipe, convertido para JS | Apache 2.0 |

Gorro, chifres, nariz, barba, luvas, neve, cenário e moldura são desenhados por código em `js/ar.js`.
Não há imagens nem modelos 3D de terceiros.

## Privacidade

O MediaPipe 1.5 envia estatísticas de uso (não imagens) para `odml.pa.googleapis.com`.
`visao-worker.js` recusa qualquer pedido que não seja ao próprio servidor local, então isso não sai do notebook.
Ao atualizar a biblioteca, mantenha esse bloqueio e confira a aba de rede.

## Servidor

`.mjs` precisa sair como `text/javascript` e `.wasm` como `application/wasm`.
