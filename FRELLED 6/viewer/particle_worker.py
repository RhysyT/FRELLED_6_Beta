"""Read particles outside Blender, publishing an array and reader metadata."""
if __package__:
    from .worker_bootstrap import wait_for_start
else:
    from worker_bootstrap import wait_for_start
import json
from pathlib import Path
import sys
import types


def main():
    if '--contained' in sys.argv and not wait_for_start():
        return
    directory = Path(sys.argv[1])
    # Import scientific modules without executing the Blender package initializer.
    package = types.ModuleType('viewer')
    package.__path__ = [str(Path(__file__).resolve().parent)]
    sys.modules['viewer'] = package
    from viewer.particle_io import Source
    import numpy as np
    try:
        request = json.loads((directory / 'request.json').read_text(encoding='utf-8'))
        source = Source(*request['arguments'])
        source.frame(request['frame'])  # Cache the displayed sequence frame too.
        state = dict(vars(source))
        array_key = 'data' if source.files is None else 'cached_data'
        np.save(directory / 'rows.npy', state.pop(array_key), allow_pickle=False)
        state['path'] = str(state['path'])
        if source.files is not None:
            state['files'] = {str(k): str(v) for k, v in source.files.items()}
        result = dict(state=state, array_key=array_key)
    except Exception as exc:
        result = dict(error=str(exc))
        from viewer.safety_policy import CountLimit
        if isinstance(exc, CountLimit):
            result['limit'] = dict(count=exc.count, maximum=exc.limit, path=exc.path)
    (directory / 'result.json').write_text(json.dumps(result), encoding='utf-8')


if __name__ == '__main__':
    main()
