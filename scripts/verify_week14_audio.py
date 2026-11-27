"""Check the final narration manifest against the actual MP3 and VTT files."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess

from week14_content import slides


AUDIO = Path(__file__).resolve().parents[1] / 'week14/lecture/audio'


def timestamp(seconds):
    ms = round(seconds * 1000)
    return f'{ms // 3_600_000:02}:{ms // 60_000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}'


def check(item):
    slide, track = item
    assert slide['page'] == track['page']
    stem = f"{track['page']:02}"
    mp3, vtt = AUDIO / f'{stem}.mp3', AUDIO / f'{stem}.vtt'
    probe = subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,sample_rate,channels',
        '-of', 'json', str(mp3)],
    )
    info = json.loads(probe)
    stream = info['streams'][0]
    assert (stream['codec_name'], stream['sample_rate'], stream['channels']) == ('mp3', '24000', 1)
    duration = float(info['format']['duration'])
    assert abs(duration - track['seconds']) < .14
    assert [x['text'] for x in track['cues']] == slide['narration']
    assert len(track['cues']) > 0
    end = 0.0
    expect = []
    for cue in track['cues']:
        assert end <= cue['start'] < cue['end'] <= duration
        end = cue['end']
        expect.append(f"{timestamp(cue['start'])} --> {timestamp(cue['end'])}\n{cue['text']}")
    assert vtt.read_text() == 'WEBVTT\n\n' + '\n\n'.join(expect) + '\n'
    return duration


def main():
    manifest = json.loads((AUDIO / 'manifest.json').read_text())
    assert len(manifest) == len(slides) == 48
    assert len(list(AUDIO.glob('*.mp3'))) == len(list(AUDIO.glob('*.vtt'))) == 48
    with ThreadPoolExecutor(max_workers=6) as executor:
        durations = list(executor.map(check, zip(slides, manifest, strict=True)))
    result = {
        'tracks': len(manifest),
        'captions': sum(len(x['cues']) for x in manifest),
        'all_tracks_seconds': round(sum(durations), 1),
        'continuous_route_seconds': round(sum(durations[:30] + durations[42:]), 1),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
