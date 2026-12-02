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


def main(binary, output, previous_binary=None):
    output.mkdir(exist_ok=True)
    require(not any(output.iterdir()), "Use an empty evidence directory.")
    evidence = []

    def run(label, *args, executable=None):
        completed = subprocess.run([executable or binary, *args], cwd=output, capture_output=True,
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

    catalog = cli("catalog", "project", "package", "list")["packages"]
    packages = {entry["id"]: entry for entry in catalog}
    require(len(packages) == len(catalog) and len({entry["path"].lower() for entry in catalog}) == len(catalog),
            "Package IDs and destination paths must be unique")
    package = packages["poima.animation"]
    cinema = packages["poima.cinematic_camera"]
    require(cinema["license"] == "Apache-2.0" and
            cinema["source"] == "packages/camera/CinematicCameraPath.cs" and
            cinema["path"] == "gameplay-src/CinematicCameraPath.cs",
            "Cinematic camera package identity or provenance")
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
        require(owner.call("project.package.list")["packages"] == catalog, "Owner catalog differs from CLI")
        discovery = owner.call("world.describe", {"view": "method", "name": "project.package.install"})
        advertised = discovery["methods"]["project.package.install"]["properties"]["package"]["enum"]
        require(advertised == list(packages), "Install schema advertises different packages from its catalog")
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
    shared = output / "Two packages"
    shared_manifest = Path(cli("create-shared", "project", "create", shared,
                               "--name", "Two source packages", "--gameplay")["manifest"])
    shared_before = cli("inspect-shared", "project", "inspect", shared_manifest)
    shared_guards = dict(expected_project_sha256=shared_before["manifest_sha256"],
                         expected_revision=shared_before["revision"])
    selected_packages = (package, cinema)
    requests = {}
    for selected in selected_packages:
        package_id = selected["id"]
        requests[package_id] = output / (package_id + ".json")
        requests[package_id].write_text(json.dumps(dict(shared_guards, package=package_id,
            expected_package_sha256=selected["sha256"])) + "\n", encoding="utf-8")
    mixup = output / "mixed-package-digest.json"
    mixup.write_text(json.dumps(dict(shared_guards, package=cinema["id"],
        expected_package_sha256=package["sha256"])) + "\n", encoding="utf-8")
    cli("cross-package-digest-refusal", "project", "package", "install", shared_manifest,
        "--request", mixup, error=-32009)
    require(not (shared / cinema["path"]).exists(), "Another package's digest installed camera source")

    def shared_install(args):
        label, selected = args
        return run(label, "project", "package", "install", shared_manifest,
                   "--request", requests[selected["id"]])

    races = [(f"shared-race-{selected['id']}-{attempt}", selected)
             for selected in selected_packages for attempt in (1, 2)]
    with ThreadPoolExecutor(len(races)) as workers:
        competing = list(workers.map(shared_install, races))
    expected_sources = {"poima.animation": b"namespace Poima.Animation;",
                        "poima.cinematic_camera": b"namespace Poima.Camera;"}
    for selected in selected_packages:
        package_id = selected["id"]
        receipts = []
        for (_, requested), call in zip(races, competing, strict=True):
            if requested == selected:
                if call[2] == 0:
                    receipts.append(keep(call))
                else:
                    keep(call, -32009)
        receipts.append(keep(shared_install((f"shared-current-retry-{package_id}", selected))))
        require(sum(receipt["changed"] for receipt in receipts) == 1 and
                all(receipt["package"] == selected and receipt["sha256"] == selected["sha256"]
                    for receipt in receipts), "Each destination must receive exactly its selected source once")
        installed_source = (shared / selected["path"]).read_bytes()
        require(len(installed_source) == selected["bytes"] and
                sha256(installed_source).hexdigest() == selected["sha256"] and
                expected_sources[package_id] in installed_source, "Installed bytes differ from the selected package")
    require(cli("inspect-shared-after", "project", "inspect", shared_manifest) == shared_before,
            "Concurrent package installations must preserve the entry world and manifest")
    require(not list(shared.rglob(".poima-source-*")), "Concurrent installs left project staging directories")
    if previous_binary:
        old_catalog = keep(run("previous-catalog", "project", "package", "list",
                               executable=previous_binary))["packages"]
        previous, = [entry for entry in old_catalog if entry["id"] == cinema["id"]]
        require(previous["path"] == cinema["path"] and previous["sha256"] != cinema["sha256"],
                "Select an earlier cinematic package with the same destination and different bytes")
        legacy = output / "Previous camera package"
        legacy_manifest = Path(keep(run("previous-create", "project", "create", legacy,
            "--name", "Explicit camera source upgrade", "--gameplay",
            executable=previous_binary))["manifest"])
        legacy_before = cli("inspect-previous", "project", "inspect", legacy_manifest)
        upgrade_request = output / "camera-upgrade.json"
        base = dict(package=previous["id"], expected_project_sha256=legacy_before["manifest_sha256"],
                    expected_revision=legacy_before["revision"])

        def select_digest(package):
            upgrade_request.write_text(json.dumps(dict(base,expected_package_sha256=package["sha256"])),
                                       encoding="utf-8")

        select_digest(previous)
        installed = keep(run("previous-install", "project", "package", "install", legacy_manifest,
                             "--request", upgrade_request, executable=previous_binary))
        require(installed["changed"] and installed["package"] == previous,
                "The earlier executable did not install its own embedded source")
        old_path = legacy / previous["path"]
        old_source = old_path.read_bytes()
        require(sha256(old_source).hexdigest() == previous["sha256"], "Earlier installed source digest")
        conflict = cli("previous-digest-refused", "project", "package", "install", legacy_manifest,
                       "--request", upgrade_request, error=-32009)
        require("Read the package catalog again" in conflict and old_path.read_bytes() == old_source,
                "The previous catalog digest must not select the current source")
        select_digest(cinema)
        conflict = cli("previous-source-preserved", "project", "package", "install", legacy_manifest,
                       "--request", upgrade_request, error=-32009)
        require("Keep your edits" in conflict and old_path.read_bytes() == old_source,
                "Installing current source must preserve the earlier version")
        local_source = old_source + b"\n// Creator's camera timing note.\n"
        old_path.write_bytes(local_source)
        conflict = cli("edited-previous-source-preserved", "project", "package", "install", legacy_manifest,
                       "--request", upgrade_request, error=-32009)
        require("Keep your edits" in conflict and old_path.read_bytes() == local_source,
                "Installing current source must preserve hand edits to the previous version")
        require(cli("inspect-previous-after", "project", "inspect", legacy_manifest) == legacy_before,
                "An upgrade conflict changed the authored world or project")
    (output / "cli.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, packages={entry["id"]: entry["sha256"] for entry in catalog},
                          scenarios=len(evidence))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--previous-binary", type=Path,
        help="Optional earlier Windows or Linux executable with the prior cinematic package")
    args = parser.parse_args()
    previous = args.previous_binary.resolve() if args.previous_binary else None
    if args.output:
        main(args.binary.resolve(), args.output.resolve(), previous)
    else:
        with tempfile.TemporaryDirectory(prefix="poima-source-package-") as scratch:
            main(args.binary.resolve(), Path(scratch), previous)
