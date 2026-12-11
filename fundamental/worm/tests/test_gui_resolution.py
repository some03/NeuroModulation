import importlib.util
import unittest
from pathlib import Path
from fundamental.worm.run_config import resolve_run_config, runner_arguments
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('viewer_server',ROOT/'GUI/yaminabe-neural-viewer/server.py')
server=importlib.util.module_from_spec(spec); spec.loader.exec_module(server)
class GUIResolutionTests(unittest.TestCase):
    def test_gui_and_cli_scientific_settings_match(self):
        modules, conditions, stimuli, _, _=server.load_catalogs()
        for stimulus in ('no_input','nacl_context_experience_1x'):
            for ash in (True,False):
                overrides={'seed':100,'duration_s':100,'environment_ash_enabled':ash}
                payload={'stimulusId':stimulus,'moduleIds':[], 'overrides':overrides,
                         'stimulusPoints':[{'x':0,'y':0,'normal':[-1,0],'schedule':[{'time':0,'scale':1}]}]}
                gui=server.resolve_gui_configs(payload,modules,conditions,stimuli)['conditions'][0]
                cli_overrides=dict(overrides,stimulus_id=stimulus,module_ids=[])
                if stimulus != 'no_input': cli_overrides['field_anchors']=payload['stimulusPoints']
                cli=resolve_run_config(explicit_overrides=cli_overrides)
                self.assertEqual(runner_arguments(gui),runner_arguments(cli))
