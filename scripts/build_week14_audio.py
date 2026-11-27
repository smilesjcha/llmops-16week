"""Synthesize approved narration locally and time captions from the generated clips.

Run with mlx-audio 0.6.8 (Apple Silicon) and a Qwen3-TTS Base checkpoint.
Reference audio and matching transcript are local inputs kept outside Git.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
import wave

import mlx.core as mx
from mlx_audio.tts.utils import load_model
import numpy as np
from week14_content import slides


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'week14/lecture/audio'
WORK = ROOT / 'output/validation/week14/voice/cues'
RATE = 24000


def speakable(text):
    return re.sub(r'\bC0([1-6])\b', lambda m: '케이스 ' + '일이삼사오육'[int(m[1])-1], text)


def vtt_time(sec):
    ms = round(sec * 1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}'


def write_page(page, local_cues):
    silent = np.zeros(round(RATE * .24), dtype='<i2')
    audio = [np.zeros(round(RATE*.12),dtype='<i2')]
    duration = .12
    captions = []
    for idx, line in enumerate(page['narration'], 1):
        data = np.load(local_cues / f"{page['page']:02}-{idx:02}.npy",allow_pickle=False)
        captions.append({'start':round(duration,3),'end':round(duration+len(data)/RATE,3),'text':line})
        audio.extend((data,silent))
        duration += (len(data)+len(silent))/RATE
    n = f"{page['page']:02}"
    with TemporaryDirectory() as work:
        wav = Path(work)/'page.wav'
        with wave.open(str(wav),'wb') as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(RATE)
            f.writeframes(np.concatenate(audio).tobytes())
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),
                        '-af','loudnorm=I=-19:TP=-1.5:LRA=8',
                        '-ar','24000','-ac','1','-b:a','64k',str(OUT/f'{n}.mp3')],check=True)
    (OUT/f'{n}.vtt').write_text('WEBVTT\n\n'+'\n\n'.join(
        f"{vtt_time(c['start'])} --> {vtt_time(c['end'])}\n{c['text']}" for c in captions)+'\n',encoding='utf-8')
    return {'page':page['page'],'seconds':round(duration,3),'cues':captions}


def pcm_for(item):
    audio = np.asarray(item.audio).reshape(-1)
    if item.sample_rate != RATE or item.token_count >= 256 or not 1.2 <= len(audio)/RATE <= 21:
        return None
    if not np.isfinite(audio).all() or np.sqrt(np.mean(audio**2)) <= 0.003:
        return None
    return (audio.clip(-1,1)*32767).astype('<i2')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference',required=True,type=Path)
    parser.add_argument('--transcript',required=True,type=Path)
    parser.add_argument('--model',required=True)
    parser.add_argument('--batch',type=int,default=12)
    args = parser.parse_args()
    if args.batch < 1:
        parser.error('batch must be positive')
    OUT.mkdir(parents=True,exist_ok=True)
    ref = args.transcript.read_text().strip()
    items = [(f"{s['page']:02}-{n:02}", speakable(line)) for s in slides for n,line in enumerate(s['narration'],1)]
    signature = sha256(args.reference.read_bytes())
    signature.update(json.dumps([args.model, ref, items], ensure_ascii=False).encode())
    cache = WORK / signature.hexdigest()[:20]
    cache.mkdir(parents=True, exist_ok=True)
    pending = [(name,line) for name,line in items if not (cache/f'{name}.npy').exists()]
    # Batch similarly sized phrases so shorter cues spend less time padded.
    pending.sort(key=lambda pair:len(pair[1]))
    start = monotonic()
    model = load_model(args.model) if pending else None
    for at in range(0,len(pending),args.batch):
        batch = pending[at:at+args.batch]
        mx.random.seed(1400+at)
        outputs = model.batch_generate([line for _,line in batch],lang_code='korean',
            ref_audio=str(args.reference),ref_text=ref,temperature=.65,max_tokens=256)
        generated = set()
        for item in outputs:
            name=batch[item.sequence_idx][0]
            pcm=pcm_for(item)
            if pcm is not None:
                np.save(cache/f'{name}.npy',pcm)
                generated.add(name)
        for name,line in batch:
            if name in generated:
                continue
            for temp in (.55,.75):
                item=next(model.generate(line,lang_code='korean',ref_audio=str(args.reference),
                    ref_text=ref,temperature=temp,max_tokens=256))
                pcm=pcm_for(item)
                if pcm is not None:
                    np.save(cache/f'{name}.npy',pcm)
                    break
            else:
                raise RuntimeError(f'Could not generate a valid clip: {name}')
        print(f'{at+len(batch)}/{len(pending)} cues · {monotonic()-start:.1f}s',flush=True)
    manifest=[write_page(s,cache) for s in slides]
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(manifest)} tracks, {sum(p["seconds"] for p in manifest)/60:.1f} min')


if __name__ == '__main__':
    main()
