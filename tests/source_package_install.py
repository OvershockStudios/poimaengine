#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise built-in gameplay source installation through the native owner."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/python"))
from poima_client import WorldClient
from poima_client.errors import RpcError


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main(binary, output):
    output.mkdir(exist_ok=True)
    require(not any(output.iterdir()), "Use an empty evidence directory.")
    evidence = []

    def run(label, *args):
        completed = subprocess.run([binary, *args], cwd=output, capture_output=True,
                                   text=True, encoding="utf-8", timeout=30)
        reply = json.loads(completed.stdout)
        return (label, tuple(map(str, args)), completed.returncode, reply, completed.stderr)

    def keep(call, error=None):
        label, args, code, reply, stderr = call
        evidence.append(dict(label=label, args=args, exit_code=code, reply=reply, stderr=stderr))
        if error is not None:
            require(code == 4 and reply["diagnostics"][0]["error_code"] == error, label)
            return reply["diagnostics"][0]["message"]
        require(code == 0, f"{label}: {reply}")
        return reply["result"]

    def cli(label, *args, error=None):
        return keep(run(label, *args), error)

    def install_event(label):
        return run(label, "project", "package", "install", manifest, "--request", request)

    def write_request(**overrides):
        request.write_text(json.dumps({**guards, **overrides}) + "\n", encoding="utf-8")

    package, = cli("catalog", "project", "package", "list")["packages"]
    require(package["id"] == "poima.animation" and package["license"] == "Apache-2.0" and
            package["source"] == "packages/animation/GripWeightMotion.cs", "Package identity or provenance")
    project = output / "Project"
    manifest = Path(cli("create", "project", "create", project, "--name", "Package install", "--gameplay")["manifest"])
    before = cli("inspect", "project", "inspect", manifest)
    guards = dict(package=package["id"], expected_package_sha256=package["sha256"],
                  expected_project_sha256=before["manifest_sha256"], expected_revision=before["revision"])
    destination = project / package["path"]
    request = output / "install.json"
    write_request(package="unknown")
    keep(install_event("unknown-package"), -32602)
    write_request(expected_package_sha256="0" * 64)
    keep(install_event("wrong-package-hash"), -32009)
    write_request(expected_project_sha256="0" * 64)
    keep(install_event("wrong-project-hash"), -32009)
    write_request(expected_revision=before["revision"] + 1)
    keep(install_event("wrong-revision"), -32009)
    require(not destination.exists(), "Rejected preflight published source")
    write_request()
    alias = destination.with_name(destination.name.lower())
    alias.write_bytes(b"// Different creator source with a case-equivalent name.\n")
    require("Case-insensitive" in keep(install_event("portable-case-conflict"), -32091) and
            alias.read_bytes().startswith(b"// Different"), "Case conflict changed creator source")
    alias.unlink()
    with WorldClient.open(binary, project=manifest, trace_directory=output / "owner") as owner:
        require(owner.call("project.package.list")["packages"] == [package], "Owner catalog differs from CLI")
        require(owner.call("world.describe", {"view": "method", "name": "project.package.install"})["schema_revision"] == 267,
                "Package method is missing from the new discovery revision")
        try:
            owner.call("project.package.install", dict(profile="creator", project=manifest.name, **guards))
        except RpcError as failure:
            require(failure.code == -32004, "Package writes require the configured owner")
        else:
            raise AssertionError("Unconfigured owner installed a package")
        keep(install_event("owner-lock-refusal"), -32009)
        require(not destination.exists(), "An independent CLI wrote into the open owner's project")
    require(owner.transport.returncode == 0, "World owner did not close naturally")

    with ThreadPoolExecutor(2) as workers:
        calls = list(workers.map(install_event, ("concurrent-install-1", "concurrent-install-2")))
    installed = [keep(call) for call in calls if call[2] == 0]
    for call in calls:
        if call[2] != 0:
            keep(call, -32009)
    require(sum(reply["changed"] for reply in installed) == 1, "Competing installs did not publish exactly once")
    require(all(reply["project_id"] == before["project_id"] and reply["revision"] == before["revision"] and
                reply["package"] == package and reply["sha256"] == package["sha256"]
                for reply in installed), "Install provenance differs from catalog or project")
    source = destination.read_bytes()
    require(sha256(source).hexdigest() == package["sha256"] and len(source) == package["bytes"] and
            b"namespace Poima.Animation;" in source, "Installed source differs from the embedded resource")
    require(cli("inspect-after-install", "project", "inspect", manifest) == before,
            "The package write changed the entry world or manifest")
    require(not keep(install_event("retry"))["changed"], "Identical retry wrote the file again")

    with WorldClient.open(binary, project=manifest, trace_directory=output / "later-owner") as owner:
        updated = owner.call("world.transact", dict(request_id=uuid.uuid4().hex,
            base_revision=before["revision"], ops=[dict(op="entity.rename", id=before["entry"]["camera"],
                                                       name="Revised camera")]))
        require(updated["committed"], "Fixture revision did not advance")
        retry = keep(install_event("stale-inert-retry"))
        require(not retry["changed"] and retry["revision"] == updated["revision"], "Exact stale retry is not inert")
    require(owner.transport.returncode == 0, "Revised world owner did not close naturally")

    checkpoint = cli("checkpoint", "project", "checkpoint", manifest, "--output", output / "Checkpoint")
    revised = source + b"\n// A creator's local refinement.\n"
    destination.write_bytes(revised)
    changed = cli("inspect-revised", "project", "inspect", manifest)
    write_request(expected_project_sha256=changed["manifest_sha256"], expected_revision=changed["revision"])
    conflict = keep(install_event("creator-edits-preserved"), -32009)
    require("Keep your edits" in conflict and destination.read_bytes() == revised,
            "Install overwrote creator source or did not explain the conflict")
    restored = output / "Recovered source"
    cli("restore-source-draft", "project", "draft", checkpoint["checkpoint"], "--output", restored,
        "--expected-base-sha256", checkpoint["source_sha256"])
    require((restored / package["path"]).read_bytes() == source and destination.read_bytes() == revised,
            "Source recovery did not preserve the earlier package or current edits")
    require(not list(project.rglob(".poima-source-*")), "Install left project staging directories")
    (output / "cli.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, package=package["id"], sha256=package["sha256"],
                          scenarios=len(evidence))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        main(args.binary.resolve(), args.output.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix="poima-source-package-") as scratch:
            main(args.binary.resolve(), Path(scratch))
