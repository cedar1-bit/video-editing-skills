#!/usr/bin/env python3
"""离线验证凭据范围、上传授权、路径边界和请求参数；仅使用临时假数据。"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('scope', ROOT/'scripts/lib/transcription_scope.py')
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)

class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.audio = self.root/'audio.mp3'
        self.audio.write_bytes(b'fake-audio')
        self.env = {**os.environ, 'VOLCENGINE_API_KEY': 'unit-test-not-a-real-key', 'VOLCENGINE_ENV_FILE': ''}
    def tearDown(self):
        self.tmp.cleanup()
    def run_script(self, name, args, env=None):
        return subprocess.run(['bash', str(ROOT/'scripts'/name), *map(str,args)],
            capture_output=True, text=True, env=env or self.env, timeout=20)
    def test_pipeline_rejects_outside_and_existing(self):
        with self.assertRaises(ValueError): scope.pipeline(str(self.audio), str(self.root.parent/'outside'))
        with self.assertRaises(ValueError): scope.pipeline(str(self.audio), str(self.root))
        out=self.root/'piece'
        scope.pipeline(str(self.audio),str(out))
        with self.assertRaises(FileExistsError): scope.pipeline(str(self.audio),str(out))
    def test_symlink_and_sensitive_input_rejected(self):
        link=self.root/'link.mp3';link.symlink_to(self.audio)
        with self.assertRaises(ValueError): scope.audio_scope(str(link),str(self.root/'out'))
        env=self.root/'.env';env.write_text('sensitive')
        with self.assertRaises(ValueError): scope.audio_scope(str(env),str(self.root/'out'))
        dest=self.root/'linked';dest.symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(ValueError): scope.audio_scope(str(self.audio),str(dest))
    def test_result_publish_never_overwrites(self):
        out=self.root/'out';out.mkdir()
        body=out/'.body';body.write_text('new')
        existing=out/'volcengine_v3_result.json';existing.write_text('old')
        with self.assertRaises(FileExistsError): scope.publish(str(body),str(out))
        self.assertEqual(existing.read_text(),'old')
    def test_remote_url_requires_https_without_credentials(self):
        for url in ['http://example.com/a.mp3','https://user:pass@example.com/a.mp3']:
            with self.assertRaises(ValueError):scope.audio_scope(url,str(self.root/'out'))
    def test_all_upload_entrypoints_require_confirmation(self):
        for name in ['run_transcribe.sh','volcengine_flash_transcribe.sh','volcengine_v3_transcribe.sh']:
            with self.subTest(name=name):
                r=self.run_script(name,[self.audio,self.root/'out'])
                self.assertNotEqual(r.returncode,0)
                self.assertIn('--allow-upload',r.stdout+r.stderr)
                self.assertFalse((self.root/'out').exists())
    def test_credentials_no_parent_fallback_and_no_links(self):
        skill=self.root/'skill';skill.mkdir()
        (self.root/'.env').write_text('VOLCENGINE_API_KEY=parent-test-value')
        js=ROOT/'scripts/lib/authorized_config.js'
        code="const m=require(process.argv[1]);const r=m.readKey(process.argv[2],JSON.parse(process.argv[3]));console.log(JSON.stringify(r));"
        def read(env):
            return json.loads(subprocess.check_output(['node','-e',code,str(js),str(skill),json.dumps(env)],text=True))
        self.assertEqual(read({})['state'],'missing_file')
        (skill/'.env').symlink_to(self.root/'.env')
        self.assertEqual(read({})['state'],'missing_file')
        self.assertEqual(read({'VOLCENGINE_API_KEY':'bad\nHeader:value'})['state'],'invalid_key')
        self.assertEqual(read({'VOLCENGINE_ENV_FILE':str(self.root/'.env')})['state'],'ok')
    def test_doctor_default_is_offline_and_does_not_echo_key(self):
        preload=self.root/'block-network.js'
        marker=self.root/'network-called'
        preload.write_text("require('https').request=()=>{require('fs').writeFileSync("+json.dumps(str(marker))+",'called');throw Error('network forbidden');};")
        r=subprocess.run(['node','--require',str(preload),str(ROOT/'scripts/doctor.js'),'--force','--json'],
            env=self.env,capture_output=True,text=True,timeout=15)
        self.assertFalse(marker.exists())
        self.assertNotIn(self.env['VOLCENGINE_API_KEY'],r.stdout+r.stderr)
        self.assertIn('"flash":null',r.stdout)
    def mock_bin(self, failure=False):
        bin_dir=self.root/('bin-fail' if failure else 'bin');bin_dir.mkdir()
        mock = '''#!/usr/bin/env python3
import sys,os,json,base64,stat
from pathlib import Path
a=sys.argv[1:]
assert a[0]=='-q' and '-L' not in a
assert '--proto' in a and a[a.index('--proto')+1]=='=https'
assert os.environ['VOLCENGINE_API_KEY'] not in ' '.join(a)
urls=[x for x in a if x.startswith('https://')]
assert len(urls)==1 and urls[0].startswith('https://openspeech.bytedance.com/api/v3/auc/bigmodel/')
headers=[a[i+1] for i,v in enumerate(a[:-1]) if v=='-H' and a[i+1].startswith('@')]
assert len(headers)==1
keyfile=Path(headers[0][1:]);assert stat.S_IMODE(keyfile.stat().st_mode)==0o600
assert keyfile.read_text()=='X-Api-Key: '+os.environ['VOLCENGINE_API_KEY']+'\\n'
if '--data-binary' in a:
 payload=json.loads(Path(a[a.index('--data-binary')+1][1:]).read_text())
 assert base64.b64decode(payload['audio']['data']) if os.environ.get('MOCK_ANY_AUDIO') else base64.b64decode(payload['audio']['data'])==b'fake-audio'
status='45000010' if os.environ.get('MOCK_FAILURE') else '20000000'
Path(a[a.index('-D')+1]).write_text('X-Api-Status-Code: '+status+'\\nX-Tt-Logid: test-log-id\\nX-Api-Message: PRIVATE_ERROR\\n')
Path(a[a.index('-o')+1]).write_text(json.dumps({'result':{'text':'PRIVATE_TRANSCRIPT','utterances':[{'text':'PRIVATE_TRANSCRIPT','start_time':0,'end_time':100,'words':[{'text':'test','start_time':0,'end_time':100}]}]},'message':'PRIVATE_ERROR'}))
if '-w' in a:print('200',end='')
'''
        (bin_dir/'curl').write_text(mock);(bin_dir/'curl').chmod(0o755)
        (bin_dir/'sleep').write_text('#!/bin/sh\nexit 0\n');(bin_dir/'sleep').chmod(0o755)
        return {**self.env,'PATH':str(bin_dir)+os.pathsep+self.env['PATH'],'MOCK_FAILURE':'1' if failure else ''}
    def test_both_engines_offline_success_and_no_overwrite(self):
        env=self.mock_bin()
        for name in ['volcengine_flash_transcribe.sh','volcengine_v3_transcribe.sh']:
            with self.subTest(name=name):
                out=self.root/name
                r=self.run_script(name,[self.audio,out,'--allow-upload'],env)
                self.assertEqual(r.returncode,0,r.stdout+r.stderr)
                result=out/'volcengine_v3_result.json'
                self.assertTrue(result.is_file())
                self.assertEqual(result.stat().st_mode&0o777,0o600)
                self.assertNotIn('PRIVATE_TRANSCRIPT',r.stdout+r.stderr)
                self.assertNotIn(self.env['VOLCENGINE_API_KEY'],r.stdout+r.stderr)
                before=result.read_bytes()
                r=self.run_script(name,[self.audio,out,'--allow-upload'],env)
                self.assertNotEqual(r.returncode,0)
                self.assertEqual(result.read_bytes(),before)
    def test_pipeline_success_and_rerun_preserves_previous_results(self):
        env=self.mock_bin()
        env['MOCK_ANY_AUDIO']='1'
        video=self.root/'source.wav'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=0.2',str(video)],check=True)
        out=self.root/'piece'
        r=self.run_script('run_transcribe.sh',[video,out,'--flash','--allow-upload'],env)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        transcript=out/'1_转录'
        self.assertTrue((transcript/'subtitles_words.json').is_file())
        before={p.name:p.read_bytes() for p in transcript.iterdir() if p.is_file()}
        r=self.run_script('run_transcribe.sh',[video,out,'--flash','--allow-upload'],env)
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(before,{p.name:p.read_bytes() for p in transcript.iterdir() if p.is_file()})
    def test_failed_response_not_echoed_or_published(self):
        env=self.mock_bin(failure=True)
        for name in ['volcengine_flash_transcribe.sh','volcengine_v3_transcribe.sh']:
            out=self.root/name
            r=self.run_script(name,[self.audio,out,'--allow-upload'],env)
            self.assertNotEqual(r.returncode,0)
            self.assertNotIn('PRIVATE_ERROR',r.stdout+r.stderr)
            self.assertNotIn(self.env['VOLCENGINE_API_KEY'],r.stdout+r.stderr)
            self.assertFalse((out/'volcengine_v3_result.json').exists())

if __name__ == '__main__':
    unittest.main()

