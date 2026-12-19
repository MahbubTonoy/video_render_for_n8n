import asyncio, os, shutil, subprocess, wave

def make_voiceover(scenes, seconds, folder):
    provider = os.getenv('TTS_PROVIDER', 'edge').lower()
    voice = os.getenv('TTS_VOICE', 'bn-BD-PradeepNeural')
    if provider not in ('edge','offline'): raise ValueError('Invalid TTS_PROVIDER')
    if provider == 'edge' and voice not in ('bn-BD-PradeepNeural','bn-BD-NabanitaNeural'): raise ValueError('Invalid TTS_VOICE')
    samples = round(seconds*48000)
    output = folder/'voiceover.wav'
    with wave.open(str(output),'wb') as final:
        final.setparams((1,2,48000,0,'NONE','not compressed'))
        for i, scene in enumerate(scenes):
            text = (scene.get('narration') or scene['body']).strip()
            if not text: raise ValueError('Empty narration')
            raw = folder/f'voice-{i}.mp3'
            if provider == 'edge':
                import edge_tts
                async def synthesize():
                    await asyncio.wait_for(edge_tts.Communicate(text,voice).save(str(raw)),timeout=60)
                asyncio.run(synthesize())
            else:
                raw = raw.with_suffix('.wav')
                engine = shutil.which('espeak-ng') or shutil.which('espeak')
                if not engine: raise RuntimeError('Offline speech engine missing')
                subprocess.run([engine,'-v','bn','-s','155','-w',str(raw),'--stdin'],input=text,text=True,check=True,capture_output=True,timeout=60)
            duration = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(raw)],text=True,timeout=30))
            target = seconds-.25
            if not 0 < duration <= target*2: raise RuntimeError(f'Scene {i+1}: narration too long or empty; shorten script')
            speed = max(1,duration/target)
            pcm = folder/f'voice-{i}.pcm'
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-af',f'atempo={speed:.6f},adelay=100,apad','-t',str(seconds),'-ar','48000','-ac','1','-f','s16le',str(pcm)],check=True,capture_output=True,timeout=90)
            data = pcm.read_bytes()
            if not any(data): raise RuntimeError(f'Scene {i+1}: silent audio')
            final.writeframes(data[:samples*2].ljust(samples*2,b'\0'))
            raw.unlink(); pcm.unlink()
    return output, provider
