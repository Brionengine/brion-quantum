"""brian / brion command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Optional, Sequence

from . import __version__
from .client import BrionAPIError, BrionClient
from .local_qvm import LocalQVM, LocalQVMError


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, sort_keys=True, default=str))


def _client_from_args(args: argparse.Namespace) -> BrionClient:
    return BrionClient(api_key=getattr(args, "api_key", None), base_url=getattr(args, "base", None))


def cmd_version(_: argparse.Namespace) -> int:
    print(f"brion-quantum {__version__}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    _print_json(_client_from_args(args).status())
    return 0


def cmd_engine(args: argparse.Namespace) -> int:
    _print_json(_client_from_args(args).engine())
    return 0


def cmd_resources(args: argparse.Namespace) -> int:
    _print_json(_client_from_args(args).resources())
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    prompt = " ".join(args.prompt).strip()
    if not prompt:
        print("Usage: brian ask <prompt>", file=sys.stderr)
        return 2
    data = _client_from_args(args).ask(prompt)
    if isinstance(data, dict) and args.raw:
        _print_json(data)
    elif isinstance(data, dict) and "answer" in data:
        print(data["answer"])
        if args.trace and data.get("tool_calls"):
            print("\n--- tool trace ---", file=sys.stderr)
            _print_json(data.get("tool_calls"))
    else:
        _print_json(data)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    client = _client_from_args(args)
    if args.circuit_json:
        circuit = json.loads(args.circuit_json)
        data = client.run_circuit(circuit=circuit, backend=args.backend, shots=args.shots)
    else:
        data = client.run_circuit(
            pattern=args.pattern,
            qubits=args.qubits,
            backend=args.backend,
            shots=args.shots,
        )
    _print_json(data)
    if isinstance(data, dict) and data.get("is_simulator") is True:
        print(
            f"# classical simulation ({data.get('backend', args.backend)})",
            file=sys.stderr,
        )
    return 0


def cmd_agents(args: argparse.Namespace) -> int:
    _print_json(_client_from_args(args).agents())
    return 0


def cmd_processors(args: argparse.Namespace) -> int:
    _print_json(_client_from_args(args).processors())
    return 0


def cmd_local_health(args: argparse.Namespace) -> int:
    qvm = LocalQVM(base_url=args.qvm_url)
    data = qvm.health()
    _print_json(data)
    backend = "qvm-service"
    if isinstance(data, dict):
        backend = f"qvm {data.get('qvm_version', '')}".strip()
    print(f"# classical simulation ({backend})", file=sys.stderr)
    return 0


def cmd_local_status(args: argparse.Namespace) -> int:
    qvm = LocalQVM(base_url=args.qvm_url)
    data = qvm.status()
    _print_json(data)
    print("# classical simulation (local Quantum VM)", file=sys.stderr)
    return 0


def cmd_local_run(args: argparse.Namespace) -> int:
    qvm = LocalQVM(base_url=args.qvm_url)
    params: dict[str, Any] = {"shots": args.shots}
    if args.n is not None:
        params["n"] = args.n
    data = qvm.run(args.circuit, **params)
    _print_json(data)
    label = "local Quantum VM"
    if isinstance(data, dict) and data.get("backend"):
        label = str(data["backend"])
    print(f"# classical simulation ({label})", file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="brian",
        description="Brian / Brion Quantum CLI — cloud API + local Quantum VM",
    )
    ap.add_argument("--api-key", default=None, help="API key (default: BRION_API_KEY)")
    ap.add_argument("--base", default=None, help="API base URL (default: BRION_API_BASE or production)")
    ap.add_argument("--version", action="store_true", help="print package version and exit")

    sub = ap.add_subparsers(dest="command")

    p = sub.add_parser("version", help="print package version")
    p.set_defaults(func=cmd_version)

    p = sub.add_parser("status", help="cloud system health (needs API key)")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("engine", help="Brian reasoning engine probe (public)")
    p.set_defaults(func=cmd_engine)

    p = sub.add_parser("resources", help="live backends Brian can reach (public)")
    p.set_defaults(func=cmd_resources)

    p = sub.add_parser("ask", help="send a prompt to Brian (needs API key)")
    p.add_argument("prompt", nargs=argparse.REMAINDER, help="prompt text")
    p.add_argument("--raw", action="store_true", help="print full JSON response")
    p.add_argument("--trace", action="store_true", help="print tool calls to stderr when present")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("run", help="run a circuit via Brian's tool API (needs API key)")
    p.add_argument("--pattern", default="bell", help="named pattern (bell, ghz, ...)")
    p.add_argument("--qubits", type=int, default=2)
    p.add_argument("--shots", type=int, default=128)
    p.add_argument("--backend", default="brion-sim")
    p.add_argument("--circuit-json", default=None, help="raw circuit JSON array instead of pattern")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("agents", help="list quantum agents (needs API key)")
    p.set_defaults(func=cmd_agents)

    p = sub.add_parser("processors", help="list quantum processors (needs API key)")
    p.set_defaults(func=cmd_processors)

    local = sub.add_parser("local", help="talk to the local Quantum VM (qvm.py serve)")
    local.add_argument("--qvm-url", default=None, help="override BRION_QVM_URL / http://127.0.0.1:8787")
    local_sub = local.add_subparsers(dest="local_command", required=True)

    p = local_sub.add_parser("health", help="GET /health")
    p.set_defaults(func=cmd_local_health)

    p = local_sub.add_parser("status", help="GET /status")
    p.set_defaults(func=cmd_local_status)

    p = local_sub.add_parser("run", help="GET /run for a library circuit")
    p.add_argument("circuit", nargs="?", default="bell")
    p.add_argument("--shots", type=int, default=1024)
    p.add_argument("-n", type=int, default=None, help="qubit count when the circuit accepts it")
    p.set_defaults(func=cmd_local_run)

    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if getattr(args, "version", False) and not args.command:
        return cmd_version(args)

    if not args.command:
        parser.print_help()
        return 2

    try:
        return int(args.func(args))
    except (BrionAPIError, LocalQVMError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
