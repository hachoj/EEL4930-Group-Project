import json, subprocess, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import full_game as f
from learning import LearningSession


def mock_cli(args,**kwargs):
    text=args[-1]
    if 'Point result:' in text:answer='OK'
    elif 'Game summary:' in text:answer='- Advance safely'
    elif 'you coach OFFENSE' in text:answer=json.dumps(dict(move_B='N',move_C='N',action='throw_C'))
    else:answer=json.dumps(dict(D1='stay',D2='stay',D3='stay'))
    return SimpleNamespace(stdout=json.dumps(dict(result=answer)))

class PromptTests(unittest.TestCase):
    def test_render(self):
        o,d,m,_=f.pull_setup(__import__('random').Random(1))
        for side in (0,1):
            rules,state,menu=f.render_llm_messages(o,d,side,0,3,m)
            self.assertIn('RULES',rules);self.assertIn('19 E',state);self.assertIn('Answer: {',state)
            self.assertNotIn('catch',state);self.assertNotIn('get_open',state)
    def test_v2_lists_only_legal_moves_no_odds(self):
        o=[[7,2],[3,5],[0,19]];d=[[4,8],[3,8],[7,5]]
        _,state,menu=f.render_llm_messages(o,d,0,0,3,[2,1,0])
        self.assertNotIn('%',state);self.assertNotIn('get_open',menu['C'])
        self.assertEqual(menu['C']['NW'],[0,19]);self.assertEqual(menu['C']['SE'],[1,18]);self.assertIn('C at [0, 19] can move: stay, S, SE, E.',state)
        _,state,menu=f.render_llm_messages(o,d,0,2,3,[2,1,0])
        self.assertIn('must throw',state)
    def test_effort_flag_absent_by_default(self):
        session=LearningSession('haiku')
        with patch('subprocess.run',side_effect=mock_cli) as call:session.request('hello')
        self.assertNotIn('--effort',call.call_args.args[0])
    def test_session_rules_effort_reset(self):
        s=LearningSession('haiku',effort='high',mode='game');s.rules='RULES sentinel'
        with patch('subprocess.run',side_effect=mock_cli) as call:
            s.request('first');s.request('second');s.reset();s.request('third')
        a,b,c=[v.args[0] for v in call.call_args_list]
        for argv in (a,b,c):self.assertEqual(argv[argv.index('--effort')+1],'high')
        self.assertIn('--session-id',a);self.assertIn('--resume',b);self.assertIn('--session-id',c)
        self.assertIn('RULES sentinel',a[-1]);self.assertNotIn('RULES sentinel',b[-1]);self.assertIn('RULES sentinel',c[-1])
        with patch('subprocess.run',side_effect=[subprocess.CalledProcessError(1,'claude'),subprocess.CalledProcessError(1,'claude'),SimpleNamespace(stdout='{"result":"OK"}')]) as call:
            s.request('recover')
        self.assertIn('RULES sentinel',call.call_args.args[0][-1]);self.assertIn('--session-id',call.call_args.args[0])
    def test_turn_and_games(self):
        with tempfile.TemporaryDirectory() as td,patch('subprocess.run',side_effect=mock_cli) as call:
            for mode in ('turn','game','run'):
                s=LearningSession('haiku',effort='medium') if mode=='run' else None
                g=f.game('LLM','Scripted',1700,None,target=2,out=Path(td)/mode,session=s,session_mode=mode,effort='medium')
                self.assertTrue(g['finished']);self.assertEqual(g['session_mode'],mode)
                if mode=='turn':
                    self.assertTrue(all('--resume' not in v.args[0] and '--session-id' not in v.args[0] for v in call.call_args_list))
                else:self.assertEqual(len(g['lessons']),int(mode=='run'))
                call.reset_mock()

_original_init=f.init_worker
def mocked_worker_init(path,args):
    # Spawn-safe: install the mock independently inside each worker process.
    f.subprocess.run=mock_cli
    _original_init(path,args)

class ParallelTests(unittest.TestCase):
    def test_game_jobs(self):
        import contextlib,io,sys
        with tempfile.TemporaryDirectory() as td:
            argv=['full_game.py','--team0','LLM','--team1','Scripted','--session-mode','game','--jobs','2','--n','2','--target','2','--effort','low','--out',td]
            with patch.object(sys,'argv',argv),patch.object(f,'init_worker',mocked_worker_init),contextlib.redirect_stdout(io.StringIO()):f.main()
            games=json.loads((Path(td)/'LLM_vs_Scripted_games.json').read_text())
            self.assertTrue(all(g['finished'] for g in games))
            self.assertNotEqual(games[0]['learning']['initial_session_id'],games[1]['learning']['initial_session_id'])
            self.assertTrue((Path(td)/'learning_curve.png').exists())

class FreeDefenseTests(unittest.TestCase):
    o=[[4,4],[3,5],[7,2]]
    d=[[4,3],[3,7],[6,4]]
    def request(self,answer,side=1,version='v2'):
        captured=[]
        class Session:
            calls=0
            rules=''
            def request(self,state,parse,kind):
                captured.append(state)
                return parse(answer)
        info={}
        result=f.llm(self.o,self.d,side,0,3,[0,1,2],'haiku',Path('/tmp'),session=Session(),action_info=info,prompt_version=version)
        return result,info,captured[0]
    def test_directions_and_blocked_collision(self):
        result,info,state=self.request(dict(D1='N',D2='stay',D3='W'))
        self.assertEqual(result[1],[[4,3],[3,7],[5,4]]) # A blocks D1
        self.assertEqual(result[3],[0,1,2]);self.assertIsNone(info['switch'])
        self.assertEqual(info['modes']['D1'],'N');self.assertNotIn('tight_front',state)
        result,_,_=self.request(dict(D1='E',D2='stay',D3='SW'))
        self.assertEqual(result[1],[[5,3],[3,7],[6,4]]) # D1 reserves shared destination
    def test_invalid(self):
        for token in ('get_open','tight_front','switch_D2','north'):
            with self.assertRaises(KeyError):self.request(dict(D1=token,D2='stay',D3='stay'))
        self.d=[[0,0],[3,7],[6,4]]
        result,_,_=self.request(dict(D1='SW',D2='stay',D3='stay'));self.assertEqual(result[1][0],[0,0])  # off-field acts as blocked
        with self.assertRaises(KeyError):self.request(dict(move_B='get_open',move_C='stay',action='hold'),side=0)
    def test_v1_source_unchanged(self):
        import inspect
        original=subprocess.check_output(['git','show','00c90c9:full_game.py'],text=True)
        self.assertEqual(inspect.getsource(f.render_llm_prompt).rstrip(),('def render_llm_prompt'+original.split('def render_llm_prompt',1)[1].split('\nRULES =',1)[0]).rstrip())
