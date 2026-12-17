"""Populate the local cache once. No user media is uploaded."""
import argparse, os
from pathlib import Path
from huggingface_hub import snapshot_download
root=Path(os.environ.get("DUB_HOME",Path.home()/".cache"/"dich-am-thanh")).expanduser().resolve()
cli=argparse.ArgumentParser()
cli.add_argument("--asr",action="store_true",help="Also fetch multilingual Whisper small")
cli.add_argument("--check",action="store_true",help="Check local files only")
args=cli.parse_args()
def fetch(repo,folder,names):
    loc=root/folder
    if not args.check:
        snapshot_download(repo_id=repo,local_dir=str(loc),allow_patterns=names)
    missing=[f for f in names if not (loc/f).is_file()]
    if missing:raise SystemExit(f"{repo}: missing {missing}")
    print("OK",folder)
fetch("pnnbao-ump/VieNeu-TTS-v3-Turbo","vnmodel",["config.json","tokenizer.json","speaker_encoder.onnx"]+["onnx_int8/"+x for x in ["config.json","tokenizer.json","vieneu_prefill.onnx","vieneu_decode_step.onnx","vieneu_acoustic_cached.onnx","vieneu_backbone_shared.data","vieneu_v3_heads.npz"]])
fetch("OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX","vncodec",["codec_browser_onnx_meta.json"]+["moss_audio_tokenizer_"+x for x in ["decode_full.onnx","decode_shared.data","decode_step.onnx","encode.onnx","encode.data"]])
if args.asr:
    fetch("Systran/faster-whisper-small","whisper-small",["model.bin","config.json","tokenizer.json","vocabulary.txt"])
