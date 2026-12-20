from types import SimpleNamespace
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import eval as suite
import scene
import tasks


class Fixtures(unittest.TestCase):
    def test_plan_shape(self):
        q=suite.plan(); self.assertEqual(len(q),48)
        self.assertEqual([sum(x['task']==k for x in q) for k in tasks.TASKS],[3]*6+[10]*3)

    def test_oracles_and_public_prompt_separation(self):
        self.assertEqual(sum(len(tasks.cases(k)) for k in tasks.TASKS),145)
        self.assertEqual(tasks.oracle('dag','2 2\n1 2\n0 1\n1 0\n'),'CYCLE')
        self.assertEqual(tasks.oracle('glob','\\?*\n?ok\n'),'YES')
        self.assertEqual(tasks.oracle('clock','-1\n'),'23:59')
        self.assertNotIn('145',tasks.prompt('clock'))

    def test_extract(self):
        self.assertEqual(suite.extract('```cpp\ncode\n```'),'code\n')
        with self.assertRaises(ValueError):suite.extract('```cpp\nx\n```\nnotes')

    def test_ppm(self):
        with self.assertRaises(ValueError):scene.scores(b'P6\n3 3\n255\nmissing')
        b=b'P6\n320 180\n255\n'+b'\x00'*320*180*3
        self.assertEqual(scene.scores(b)['passed'],0)
        with self.assertRaises(ValueError):scene.scores(b+b'junk')

    def test_camera_path_bounds_and_distinct_views(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'path.csv';p.write_text('camera_x\n-12\n0\n12\n')
            self.assertEqual(suite.camera_path(p),[-12,0,12])
            for v in ('camera_x\n0\n0\n','camera_x\n0\n17\n','bogus\n0\n1\n'):
                p.write_text(v)
                with self.assertRaises(ValueError):suite.camera_path(p)
        self.assertIn('camera_x',tasks.prompt('scene-camera'))
        self.assertNotIn('camera_x',tasks.prompt('scene'))

    def test_visual_delta(self):
        before={'image_sha256':'fixture1','review_protocol':'v1','ratings':dict(framing=1,shape_depth=1,light_shadow=0,separation=1)}
        after={**before,'image_sha256':'fixture2','ratings':{**before['ratings'],'light_shadow':2}}
        self.assertEqual(scene.qa_delta(before,after)['delta_out_of_8'],2)
        with self.assertRaises(ValueError):scene.qa_delta(before,{**after,'review_protocol':'v2'})


class Protocol(unittest.TestCase):
    def test_stream_timing_visible_distinction(self):
        f=[b'data: {"choices":[{"delta":{"reasoning_content":"a"}}]}\n',
           b'data: {"choices":[{"delta":{"content":"b"},"finish_reason":"stop"}]}\n',
           b'data: [DONE]\n']
        d=suite.stream_response(f,1,iter([2,4,5]).__next__)
        self.assertEqual((d['ttft_generated_s'],d['ttft_visible_s'],d['wall_s'],d['visible_answer']),(1,3,4,'b'))

    def test_no_tool_calls_and_no_partial_stream(self):
        with self.assertRaisesRegex(ValueError,'tool response'):
            suite.stream_response([b'data: {"choices":[{"delta":{"tool_calls":[{}]}}]}\n'],0)
        with self.assertRaisesRegex(ValueError,'incomplete'):suite.stream_response([],0)

    def test_isolation_command(self):
        output=SimpleNamespace(returncode=0,stdout=b'ok',stderr=b'')
        with patch('eval.subprocess.run',return_value=output) as sp:
            self.assertEqual(suite.sandbox('gcc@sha256:'+'a'*64,b'// not run',b'1')[1],b'ok')
        argv=sp.call_args.args[0]
        for arg in ('--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','65534:65534'):
            self.assertIn(arg,argv)
        self.assertNotIn('--privileged',argv)
        self.assertEqual(sum(1 for arg in argv if 'type=bind' in arg),1)
        self.assertIn('dst=/input,readonly',argv[argv.index('--mount')+1])
        with self.assertRaises(ValueError):suite.sandbox('gcc:latest',b'x',b'x')

    def test_timeout_removes_only_named_container(self):
        from subprocess import TimeoutExpired
        with patch('eval.subprocess.run',side_effect=[TimeoutExpired(['docker'],18),SimpleNamespace(returncode=0,stderr=b'')]) as sp:
            self.assertEqual(suite.sandbox('gcc@sha256:'+'a'*64,b'x',b'y')[0],124)
        start,stop=sp.call_args_list
        self.assertEqual(stop.args[0],['docker','rm','-f',start.args[0][start.args[0].index('--name')+1]])

    def test_summary_flags_missing_and_retries(self):
        row={'task':'span','stage':'first-pass','seed':7001,'stack':'test','status':'graded','test_passed':16,
             'test_total':16,'all_passed':True,'model_wall_s_if_captured':1.2}
        x=suite.summarize([row])['test'];self.assertFalse(x['complete_planned_cohort']); self.assertEqual(x['all_tests_passed_attempts'],1)
        with self.assertRaises(ValueError):suite.summarize([row,row])
        with self.assertRaises(ValueError):suite.summarize([{**row,'stage':'retry'}])
