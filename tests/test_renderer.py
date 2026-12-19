"""API and validation tests; use local code, not a paid or external service."""
import json
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'renderer'))
os.environ['RENDER_API_KEY'] = 'test-only-not-a-real-secret-' + 'x'*32
from fastapi.testclient import TestClient
import app
import render_video

class RendererTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app.app)
        self.headers={'Authorization':'Bearer '+app.API_KEY}
        self.payload=json.loads((ROOT/'examples'/'sample_job.json').read_text())
        with app.LOCK:
            app.JOBS.clear();app.KEYS.clear()
    def test_health(self):
        self.assertEqual(self.client.get('/health').json()['max_seconds'],60)
    def test_unauthenticated_rejected(self):
        self.assertEqual(self.client.post('/jobs',json=self.payload).status_code,401)
    def test_wrong_key_rejected(self):
        self.assertEqual(self.client.post('/jobs',json=self.payload,headers={'Authorization':'Bearer wrong'}).status_code,401)
    def test_long_video_rejected(self):
        self.payload['duration_seconds']=1800
        self.assertEqual(self.client.post('/jobs',json=self.payload,headers=self.headers).status_code,422)
    def test_bool_duration_rejected(self):
        self.payload['duration_seconds']=True
        self.assertEqual(self.client.post('/jobs',json=self.payload,headers=self.headers).status_code,422)
    def test_missing_scenes_rejected(self):
        self.payload['scenes']=[]
        self.assertEqual(self.client.post('/jobs',json=self.payload,headers=self.headers).status_code,422)
    def test_external_url_not_accepted(self):
        self.payload['image_url']='http://localhost/secret'
        self.assertEqual(self.client.post('/jobs',json=self.payload,headers=self.headers).status_code,422)
    def test_width_guard(self):
        self.payload['width']=800
        self.assertEqual(self.client.post('/jobs',json=self.payload,headers=self.headers).status_code,422)
    def test_idempotency(self):
        with patch.object(app.EXECUTOR,'submit'):
            a=self.client.post('/jobs',json=self.payload,headers=self.headers)
            b=self.client.post('/jobs',json=self.payload,headers=self.headers)
            self.assertEqual(a.status_code,202)
            self.assertEqual(a.json()['job_id'],b.json()['job_id'])
            self.payload['duration_seconds']=35
            self.assertEqual(self.client.post('/jobs',json=self.payload,headers=self.headers).status_code,409)
    def test_concurrency_guard(self):
        with patch.object(app.EXECUTOR,'submit'):
            self.client.post('/jobs',json=self.payload,headers=self.headers)
            self.payload['request_key']='another'
            self.assertEqual(self.client.post('/jobs',json=self.payload,headers=self.headers).status_code,429)
    def test_no_download_before_ready(self):
        with patch.object(app.EXECUTOR,'submit'):
            j=self.client.post('/jobs',json=self.payload,headers=self.headers).json()['job_id']
            self.assertEqual(self.client.get('/jobs/'+j+'/video',headers=self.headers).status_code,409)
    def test_unknown_job(self):
        self.assertEqual(self.client.get('/jobs/'+'a'*32,headers=self.headers).status_code,404)
    def test_bengali_shaping_available(self):
        self.assertTrue(render_video.features.check_feature('raqm'))
        self.assertGreater(render_video.measure('n8n দিয়ে অটোমেশন।',render_video.font(30)),0)
    def test_invalid_art_fails(self):
        with self.assertRaises(Exception):render_video.load_art('not valid base64~')
    def test_oversized_heading_fails_without_cropping(self):
        from PIL import Image, ImageDraw
        d=ImageDraw.Draw(Image.new('RGB',(720,1280)))
        with self.assertRaises(ValueError):
            render_video.text_block(d,'অটোমেশন '*100,(0,0,200,40),30,24,'white')
    def test_logo_identity(self):
        from PIL import Image
        with Image.open(ROOT/'renderer/assets/logo-dark.png') as im:
            self.assertEqual(im.size,(2420,624))

if __name__=='__main__':unittest.main(verbosity=2)
