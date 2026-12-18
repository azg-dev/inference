import contextlib
import http.server
import io
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace as Args
import unittest
from unittest.mock import patch

import rig_ab as ab

class SSE(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,data):
        self.send_response(200); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        reply={'data':[{'id':ab.MODEL}]} if self.path=='/v1/models' else {'live':{'running':4}}
        self.send(json.dumps(reply).encode())
    def do_POST(self):
        req=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert req['temperature']==0 and req['max_tokens']==2
        payload=[{'choices':[{'delta':{'role':'assistant'}}]},
                 {'choices':[{'delta':{'content':'fixture'}}]},
                 {'choices':[{'delta':{},'finish_reason':'length'}],'usage':{'prompt_tokens':12,
                  'completion_tokens':2,'prompt_tokens_details':{'cached_tokens':0}},
                  'timings':{'predicted_per_second':321}}]
        self.send(b''.join(b'data: '+json.dumps(p).encode()+b'\n\n' for p in payload)+b'data: [DONE]\n\n')

class Test(unittest.TestCase):
    def test_two_loopback_runs_and_mismatch(self):
        with tempfile.TemporaryDirectory() as td, http.server.ThreadingHTTPServer(('127.0.0.1',0),SSE) as srv:
            p=Path(td); t=threading.Thread(target=srv.serve_forever,daemon=True); t.start()
            bank=p/'prompts.json'
            ab.corpus(Args(pair=7,lines=8,output=bank))
            obj=json.loads(bank.read_text()); self.assertEqual(len(set(obj['prompts'])),8)
            try:
                with patch.object(ab,'PORT',srv.server_port):
                    for arm in ('mi50','5090'):
                        config=str(p/(arm+'.cfg')); ab.write(config,{'parallel':4})
                        ab.write(config+'.meta.json',{'config_sha256':ab.digest({'parallel':4}),'arm':arm,
                           'base':ab.BASE,'patch_sha256':ab.PATCH,'artifacts_sha256':'fixture','source_revision':ab.REV,
                           'context_cap':16384,'kv':'int8','prefill':2048,'drafting':'off','clients':4})
                        args=Args(config=config,prompts=bank,output=p/arm,output_tokens=2,timeout=3,wall_csv=None)
                        self.assertEqual(ab.trial(args),0)
                A=p/'mi50.json'; B=p/'5090.json'
                results=json.loads(A.read_text())
                self.assertEqual(results['summary']['complete'],4)
                self.assertEqual(results['requests'][0]['engine_decode_tok_s'],321)
                self.assertIsNone(results['summary']['wall_meter'])
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(ab.compare(Args(left=A,right=B)),0)
                results['requests'][0]['reused_tokens']=1; A.write_text(json.dumps(results))
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(ab.compare(Args(left=A,right=B)),1)
                results['meta']['corpus_sha256']='mismatch'; A.write_text(json.dumps(results))
                with self.assertRaises(ValueError): ab.compare(Args(left=A,right=B))
            finally:
                srv.shutdown(); t.join()

    def test_meter_integral_and_coverage(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'meter.csv'; p.write_text('epoch_s,watts\n0,100\n2,200\n4,100\n')
            x=ab.power(p,1,3)
            self.assertAlmostEqual(x['avg_watts'],175)
            self.assertAlmostEqual(x['window_watt_hours'],350/3600)
            with self.assertRaises(ValueError): ab.power(p,1,5)

if __name__=='__main__': unittest.main()
