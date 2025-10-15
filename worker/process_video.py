import os
import tempfile
import subprocess
import json
from flask import Flask, request, jsonify
from yt_dlp import YoutubeDL
import openai

openai.api_key = os.environ.get('API_KEY_OPENAI')
FFMPEG = os.environ.get('FFMPEG_PATH', 'ffmpeg')

app = Flask(__name__)

def download_video(url, outdir):
    ydl_opts = {'outtmpl': os.path.join(outdir, 'video.%(ext)s'), 'format': 'bestvideo+bestaudio/best'}
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        fname = ydl.prepare_filename(info)
    return fname, info

def transcribe_audio(audio_path):
    with open(audio_path, 'rb') as f:
        resp = openai.Audio.transcriptions.create(file=f, model='whisper-1')
    return resp['text']

def generate_segments_from_transcript(transcript):
    prompt = f"Receba a transcrição abaixo e retorne JSON de até 3 trechos interessantes <=60s.\n{transcript[:4000]}"
    resp = openai.ChatCompletion.create(model='gpt-4o', messages=[{'role':'user','content':prompt}], max_tokens=400)
    text = resp['choices'][0]['message']['content']
    try:
        segments = json.loads(text)
    except Exception:
        segments = [{'start':0.0, 'end':min(60.0, len(transcript.split())/2), 'label':'clip'}]
    for s in segments:
        if s['end'] - s['start'] > 60: s['end'] = s['start'] + 60
    return segments

def cut_video(input_path, start, end, out_path):
    cmd = [FFMPEG, '-y', '-ss', str(start), '-i', input_path, '-t', str(end-start), '-c', 'libx264', '-preset', 'fast', '-crf', '23', out_path]
    subprocess.check_call(cmd)

def make_srt_from_transcript(transcript, out_srt_path):
    with open(out_srt_path, 'w', encoding='utf-8') as f:
        f.write('1\n00:00:00,000 --> 00:00:59,000\n')
        f.write(transcript[:2000].replace('\n',' '))

@app.route('/process', methods=['POST'])
def process():
    data = request.get_json()
    url = data.get('url')
    if not url: return jsonify({'error':'url required'}), 400
    workdir = tempfile.mkdtemp()
    try:
        video_path, info = download_video(url, workdir)
        audio_path = os.path.join(workdir, 'audio.mp3')
        subprocess.check_call([FFMPEG, '-y', '-i', video_path, '-vn', '-ac', '1', '-ar', '16000', audio_path])
        transcript = transcribe_audio(audio_path)
        segments = generate_segments_from_transcript(transcript)
        outputs = []
        for i, seg in enumerate(segments):
            out_clip = os.path.join(workdir, f'clip_{i}.mp4')
            cut_video(video_path, seg['start'], seg['end'], out_clip)
            srt_path = os.path.join(workdir, f'clip_{i}.srt')
            make_srt_from_transcript(transcript, srt_path)
            out_final = os.path.join(workdir, f'clip_{i}_final.mp4')
            subprocess.check_call([FFMPEG, '-y', '-i', out_clip, '-vf', f"subtitles={srt_path}", '-c:a', 'copy', out_final])
            outputs.append({'file': out_final, 'label': seg.get('label','clip')})
        return jsonify({'outputs': [{'path': o['file'], 'label': o['label']} for o in outputs], 'output_url': outputs[0]['file']})
    except Exception as e:
        return jsonify({'error':str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)