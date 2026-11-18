"""Integration checks for Blender's silent install failure and bounded retries."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import tempfile


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit', required=True)
    parser.add_argument('--blender', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    kit = Path(args.kit).resolve(strict=True)
    root = Path(args.output).resolve(); root.mkdir(parents=True, exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='retry-', dir=root))
    setup = load('setup', kit / 'bootstrap.py')
    helper = load('profile', kit / 'profile_runtime.py')
    original = setup.invoke
    results = {}
    for case in ('first-silent-failure', 'persistent-silent-failure'):
        profile = job / case
        attempts = []
        def observed(blender, env, label, argv):
            if label.startswith('install-'):
                attempts.append(label)
                if case == 'persistent-silent-failure' or len(attempts) == 1:
                    return 'Controlled zero exit without installed files'
            return original(blender, env, label, argv)
        setup.invoke = observed
        error = None
        try:
            code = setup.main(['install', '--blender', str(Path(args.blender).resolve()), '--profile', str(profile)])
            assert case == 'first-silent-failure' and code == 0
            assert len(attempts) == 2 and (setup.installation(profile) / 'release.json').is_file()
        except RuntimeError as exc:
            error = str(exc)
            assert case == 'persistent-silent-failure' and len(attempts) == 3 and 'expected files' in error
            assert not setup.installation(profile).exists()
        with helper.profile_operation(profile):
            pass
        results[case] = dict(passed=True, attempts=attempts, error=error, profile_lock_released=True)
    receipt = dict(passed=True, job=str(job), cases=results)
    (job / 'result.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
