# Halogen download and run

```bash
hf download peonist-ai/halogen-qwen4-35b-a3b-ht4 \
  --local-dir /home/shared/common/halogen-models/qwen4

podman run --rm -p 8731:8731 \
  --device /dev/kfd --device /dev/dri --group-add keep-groups \
  --ipc=host --ulimit memlock=-1:-1 \
  -e HALOGEN_CHECKPOINT=/models/qwen4-35b-a3b-ht4.hgn \
  -e HALOGEN_VISION_TOWER=1 \
  -e HALOGEN_KV_SLOTS=1 \
  -e HALOGEN_KV_POOL_POSITIONS=131072 \
  -v /home/shared/common/halogen-models/qwen4:/models:ro \
  -v /home/shared/common/halogen-models/qwen4/tokenizer:/tokenizer:ro \
  ghcr.io/peonist-ai/halogen-flash-server:0.23.5

```