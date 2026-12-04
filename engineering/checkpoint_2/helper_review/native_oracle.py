import json
from pathlib import Path

HERE = Path.cwd() / 'engineering/checkpoint_2/helper_review'
for label in ('float_strict', 'float_isclose', 'infinite_distance', 'synthesized_raise', 'real_raise_control'):
    directory = HERE / label
    namespace = {'__name__': '__native_oracle__'}
    exec(compile((directory / 'solution.py').read_text(), str(directory / 'solution.py'), 'exec'), namespace)
    try:
        exec(compile((directory / 'tests.py').read_text(), str(directory / 'tests.py'), 'exec'), namespace)
        result = {'pass': True}
    except BaseException as error:
        result = {'pass': False, 'exception': type(error).__name__, 'message': str(error)}
    print(json.dumps({'case': label, 'native_python': result}))
