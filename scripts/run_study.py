"""Run the frozen grid once. Inspect no learning outcomes before terminal collection."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import hashlib
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
cohort = json.loads((ROOT / 'COHORT.json').read_text())
assert not (ROOT / 'analysis').exists(), 'Preserve first collection; never overwrite or silently restart.'
assert json.loads((ROOT / 'COLLECTOR_FIXTURES_FINAL.json').read_text())['passed']
output = ROOT / 'analysis'
head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
assert not subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip(), 'Commit implementation before collecting.'
output.mkdir()
(output / 'runs').mkdir()
environment = {
    'implementation_commit': head,
    'protocol_commit': '56c2400',
    'binary_sha256': hashlib.sha256((ROOT / 'collector').read_bytes()).hexdigest(),
    'source_sha256': hashlib.sha256((ROOT / 'scripts/collect.cpp').read_bytes()).hexdigest(),
    'compiler': subprocess.check_output(['clang++', '--version'], text=True),
    'cpu_workers': 4,
    'outcomes_inspected': False,
    'started_unix': time.time(),
}
(output / 'environment.json').write_text(json.dumps(environment, indent=2) + '\n')


def collect(task):
    seed, horizon, method = task
    name = f'runs/{seed}-{horizon}-{method}.json'
    path = output / name
    assert not path.exists()
    result = subprocess.run(
        [str(ROOT / 'collector'), '--run', str(seed), str(horizon), str(method), str(path)],
        capture_output=True, text=True,
    )
    if result.returncode:
        (output / f'collector-failure-{seed}-{horizon}-{method}.txt').write_text(result.stderr)
        raise RuntimeError(f'Collector failed: {seed}/{horizon}/{method}; no retry.')
    # Hash bytes without inspecting numerical outcomes while other runs remain.
    return {'seed': seed, 'horizon': horizon, 'method': method, 'file': name,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}


tasks = [(seed, horizon, method) for seed in cohort['seeds']
         for horizon in cohort['horizons'] for method in range(len(cohort['methods']))]
assert len(tasks) == cohort['expected_learning_runs'] == 1280
receipts = []
try:
    with (output / 'receipts.jsonl').open('x') as log, ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(collect, task) for task in tasks]
        for future in as_completed(futures):
            receipt = future.result()
            receipts.append(receipt)
            log.write(json.dumps(receipt, separators=(',', ':')) + '\n')
            log.flush()
            if len(receipts) % 20 == 0:
                print(f'Completed {len(receipts)}/{len(tasks)} registered runs; outcomes uninspected.', flush=True)
except Exception as error:
    (output / 'COLLECTION_FAILURE.json').write_text(json.dumps(
        {'terminal': True, 'complete': False, 'error': str(error), 'receipts': len(receipts)}, indent=2) + '\n')
    raise
(output / 'COMPLETE.json').write_text(json.dumps({
    'terminal': True, 'complete': True, 'learning_runs': len(receipts),
    'implementation_commit': head, 'no_rerun': True, 'elapsed_seconds': time.time()-environment['started_unix'],
}, indent=2) + '\n')
print('TERMINAL COMPLETE. Preserve all first outputs before analysis.', flush=True)
