# brion-quantum

Official CLI and Python client for **Brian** and the Brion Quantum A.I. system.

Talk to [brionquantum.com](https://brionquantum.com) over the public API, or probe the local Quantum VM on `127.0.0.1:8787`.

## Install

```bash
pip install "brion-quantum @ git+https://github.com/Brionengine/brion-quantum.git"
```

Or from a checkout:

```bash
pip install -e .
```

Console entry points: **`brion`** and **`brian`** (same CLI). Compatibility with the older local harness name `cli-anything-brion` is unchanged in the website repo.

## Configure

```bash
export BRION_API_KEY=your-api-key-here
# optional overrides
export BRION_API_BASE=https://brionquantum.com/api/v1
export BRION_QVM_URL=http://127.0.0.1:8787
```

Create an API key at [brionquantum.com](https://brionquantum.com).

## CLI

Primary groups:

```bash
brion --help                 # lists quantum | brian | api | doctor
brion doctor                 # package + local QVM (+ optional API) probe
brion quantum run ghz -n 2 --shots 128
brion quantum health
brion brian engine
brion brian resources
brion brian ask "Run a Bell pair"
brion api status
brion api processors
brion api circuit --pattern ghz --qubits 2 --shots 128
```

Flat aliases still work (`brion status`, `brion engine`, `brion local health`, …).

## Python

```python
from brion_quantum import BrionClient

client = BrionClient(api_key="YOUR_API_KEY")
print(client.engine())
print(client.resources()["summary"])
result = client.run_circuit(pattern="ghz", qubits=2, shots=128)
print(result["counts"])
```

## Local Quantum VM

If [Quantum Laptop](https://github.com/Brionengine/Quantum-Laptop) / `qvm.py serve` is on the Brian startup stack:

```bash
brion doctor
brion quantum health
brion quantum run bell --shots 1024
```

Simulator results are labeled as **classical simulation** (`is_simulator` / stderr banner). Real QPU jobs only happen through the cloud API or an explicit hardware path — never silently. The CLI never defaults to `--real` hardware spend.

## Startup

Brian Boot Latch keeps `qvm.py serve` on `127.0.0.1:8787`. After logon, `brion doctor` is a non-fatal probe so you can verify the package and QVM without taking down the boot stack.

## License

Apache-2.0
