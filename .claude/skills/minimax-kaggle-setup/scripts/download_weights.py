#!/usr/bin/env python3
"""OPTIONAL (only for the private-dataset route). Downloads the 4 big weight files (~37 GB, needs ~40 GB free disk) into ./ds_tmp.
Public HF repos, no token needed.  pip install huggingface_hub"""
from huggingface_hub import hf_hub_download
H3 = "DeepBeepMeep/MiniMax-H3"
for repo, f in [("MATLOWAI/minimax-h3-fused-turbo-int8-convrot", "diffusion_models/minimax_h3_fused_refdelta_r1024_turbo8_mystic07_int8_convrot.safetensors"),
                (H3, "minimax_h3/minimax_h3_video_vae_int8_convrot.safetensors"), (H3, "MiniMax-H3-audio_vae_fp32.safetensors"),
                (H3, "Qwen3-VL-32B-Instruct/qwen3vl-32B-MiniMax-H3-Q4_K_M.gguf")]:
    print("ok", hf_hub_download(repo_id=repo, filename=f, local_dir="ds_tmp"), flush=True)
