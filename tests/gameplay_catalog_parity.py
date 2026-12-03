#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare native service policy, installed discovery and publisher validation."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from native_gameplay_publish_requirements import publish

# These host capabilities are negotiated by the persistence and component
# manifests. The C# generator/publisher service requirement wire omits them.
HOST_METADATA = {"gameplay_persistence_v1", "component_collections_v1"}


def check_catalog(executable, runtime, *, dotnet=None):
    catalog_text = subprocess.check_output([executable], text=True)
    catalog = json.loads(catalog_text)
    manifest = json.loads(runtime.read_text())
    host = catalog["host" if manifest["features"]["navigation"] else "host_without_navigation"]
    for field, native in host.items():
        discovery = manifest["gameplay_" + field]
        if field == "features":
            native, discovery = sorted(native), sorted(discovery)
        if discovery != native:
            raise AssertionError(f"Runtime discovery differs from host for {field}: {discovery!r} vs {native!r}")

    cases = catalog["cases"]
    publisher_names = publish.GAMEPLAY_FEATURE_PREFIX_BYTES.keys() | publish.GAMEPLAY_IN_PREFIX_FEATURES
    expected = set(cases) - HOST_METADATA
    if publisher_names != expected:
        raise AssertionError(f"Publisher catalog differs from native host: "
                             f"missing={sorted(expected - publisher_names)}, extra={sorted(publisher_names - expected)}")

    with tempfile.TemporaryDirectory() as temp:
        requirement = Path(temp) / "requirements.json"

        def read(value):
            requirement.write_text(json.dumps(value))
            return publish.generated_requirements(requirement)

        for feature in sorted(expected):
            case = cases[feature]
            required = case["required"]
            try:
                result = read(required)
            except ValueError as error:
                raise AssertionError(f"Publisher rejected native declaration for {feature}: {required}") from error
            if result != required:
                raise AssertionError(f"Publisher changed native declaration for {feature}")
            width = required["services_bytes"]
            for invalid in (*case["missing"], dict(required, services_bytes=width - 1),
                            dict(required, services_bytes=width + 1)):
                try:
                    read(invalid)
                except ValueError:
                    continue
                raise AssertionError(f"Publisher accepted invalid {feature} declaration: {invalid}")
        if dotnet:
            managed_project = Path(__file__).resolve().parent / "gameplay_catalog_managed" / "Catalog.csproj"
            managed_catalog = Path(temp) / "catalog.json"
            catalog["cases"] = {name: cases[name] for name in expected}
            managed_catalog.write_text(json.dumps(catalog))
            subprocess.run([dotnet, "run", "--project", managed_project, "--configuration", "Release",
                            "--artifacts-path", Path(temp) / "artifacts", "--", managed_catalog], check=True)
    print(f"Checked installed discovery and publisher parity over {len(expected)} service declarations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("--dotnet", help="Also replay every native declaration through the .NET 10 SDK")
    args = parser.parse_args()
    check_catalog(args.executable.resolve(), args.runtime, dotnet=args.dotnet)
