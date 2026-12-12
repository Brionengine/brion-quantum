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

Console entry points: `brian` and `brion` (same CLI).

## Configure

```bash
export BRION_API_KEY=your-api-key-here
# optional overrides
export BRION_API_BASE=https://brionquantum.com/api/v1
export BRION_QVM_URL=http://127.0.0.1:8787
```

Create an API key at [brionquantum.com](https://brionquantum.com) (dashboard).

## CLI

```bash
brian status                 # cloud system health
brian engine                # Brian reasoning engine probe (public)
brian resources             # live backends Brian can reach (public)
brian ask "Run a Bell pair" # talk to Brian (needs API key)
brian run --pattern ghz --qubits 2 --shots 128
brian local status          # local Quantum VM on this machine
brian local health
brian version
```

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

If [Quantum Laptop](https://github.com/Brionengine/Quantum-Laptop) / `qvm.py serve` is running:

```bash
brian local status
brian local health
```

Simulator results are labeled as classical simulation. Real QPU jobs only happen through the cloud API or an explicit hardware path — never silently.

## License

Apache-2.0
