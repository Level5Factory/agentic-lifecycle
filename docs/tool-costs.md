# What the tools here cost

`adoption.tools` in [`lifecycle.yaml`](../lifecycle.yaml) asks for tools that an agent can use in a new cloud session with little overhead. These are the numbers for the scripts of this repository, measured on 2026-12-27 in such a session with 4 cores, 16 GB of memory, Python 3.13 and PyYAML 6.0.5.

| What | Set-up | Time | Memory | Output |
| --- | --- | --- | --- | --- |
| `validate_lifecycle.py` | PyYAML: under 1 s, 0.8 MB | 0.1 s | 22 MB | 19 characters, or one line for each problem |
| `guide.py` | the same | 0.1 s | 23 MB | nothing, or one line with `--check` |
| All tests, on one core | pytest: 1 s | 20 s | 46 MB | about 1,100 characters if all pass |

So nothing here needs another machine, and there is no setting for one.

The larger part of the cost is what an agent reads. A token is roughly four characters of this text.

| Text | Characters |
| --- | --- |
| `README.md`, once to set a project up | 23,000 |
| `lifecycle.yaml`, whole | 159,000 |
| The parts for one step and one role, from `guide.py` | 13,200 to 35,600, half of them at most 20,600 |

## What was reduced

- **Time:** both scripts now read YAML with the C library that PyYAML brings along. That took the validator from 0.2 s to 0.1 s, the guide from 0.3 s to 0.1 s, and the tests from 31 s to 20 s. Without that library they work as before, only slower.
- **Text:** an agent that gets only its parts reads about an eighth of the whole file. The [README](../README.md#only-what-a-step-needs) says how.

## Measure again

Do it after a change that makes one of these clearly slower or longer. Take a new environment, so that nothing is there already:

```sh
python -m venv new && new/bin/pip install pyyaml pytest
/usr/bin/time -v new/bin/python scripts/validate_lifecycle.py lifecycle.yaml
/usr/bin/time -v new/bin/python scripts/guide.py lifecycle.yaml guide.md
/usr/bin/time -v new/bin/python -m pytest -q
wc -c README.md lifecycle.yaml guide.md
```
