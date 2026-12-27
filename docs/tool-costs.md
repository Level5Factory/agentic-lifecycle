# What the tools here cost

`adoption.tools` in [`lifecycle.yaml`](../lifecycle.yaml) asks for tools that an agent can use in a new cloud session with little overhead. These are the numbers for the scripts of this repository, measured on 2026-12-27 in such a session with 4 cores, 16 GB of memory, Python 3.13 and PyYAML 6.0.5.

| What | Set-up | Time | Memory | Output |
| --- | --- | --- | --- | --- |
| `validate_lifecycle.py` | PyYAML: under 1 s, 0.8 MB | 0.1 s | 22 MB | 19 characters, or one line for each problem |
| `guide.py` | the same | 0.1 s | 23 MB | nothing, or one line with `--check` |
| All tests, on one core | pytest: 1 s | 26 s | 47 MB | about 1,200 characters if all pass, 2,000 and 3,200 with the two failures that were tried |

So nothing here needs another machine, and there is no setting for one.

The larger part of the cost is what an agent reads. A token is roughly four characters of this text.

| Text | Characters |
| --- | --- |
| `README.md`, once to set a project up | 25,000 |
| `lifecycle.yaml`, whole | 170,000 |
| The parts for one step and one role, from `guide.py` | 13,200 to 38,700, half of them at most 21,500 |

## What was reduced

- **Time:** both scripts now read YAML with the C library that PyYAML brings along. That took the validator from 0.2 s to 0.1 s, the guide from 0.3 s to 0.1 s, and the tests, which were fewer then, from 31 s to 20 s. Without that library they work as before, only slower.
- **Text:** an agent that gets only its parts reads about an eighth of the whole file. The [README](../README.md#only-what-a-step-needs) says how.

## Measure again

Do it after a change that makes one of these clearly slower or longer. Take a new environment, so that nothing is there already:

```sh
T=$(mktemp -d) && python -m venv "$T/new" && P="$T/new/bin/python"
(cd "$T" && new/bin/pip download -q pyyaml && ls -l *.whl)
time "$P" -m pip install -q --no-cache-dir pyyaml
time "$P" -m pip install -q --no-cache-dir pytest
run() { "$P" -c 'import resource as r, subprocess as s, sys, time as t; b = t.time(); s.run(sys.argv[1:]); print(round(t.time() - b, 1), "s", r.getrusage(r.RUSAGE_CHILDREN).ru_maxrss // 1024, "MB")' "$P" "$@"; }  # on Linux
run scripts/validate_lifecycle.py lifecycle.yaml
run scripts/guide.py lifecycle.yaml "$T/guide.md"
run -m pytest -q | tee "$T/tests.txt"  # the last line is from run
"$P" scripts/validate_lifecycle.py lifecycle.yaml | wc -m
wc -m "$T/tests.txt"
wc -m README.md lifecycle.yaml
(cd tests && "$P" -c "import test_guide as t; n = sorted(len(t.given(*place)) for place in t.PLACES); print(n[0], n[len(n) // 2], n[-1])")
```

For the output with a failure, change something that a test looks at, such as the version in `CHANGELOG.md`, run the tests again, and undo the change.
