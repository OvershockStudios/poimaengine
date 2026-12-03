#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check installed runtime gameplay metadata against its canonical native header.

Pure file reads and JSON validation: no engine, compiler, SDK or subprocess is
imported or launched. Header-shape changes fail closed for deliberate review.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
KNOWN_FEATURES = frozenset((
    'baseline_v7', 'gameplay_persistence_v1', 'component_collections_v1',
    'animation_inertial_v1', 'animation_layers_v1', 'character_input_v1',
    'hierarchical_instances_v1', 'player_preferences_v1', 'input_actions_v1',
    'hit_regions_v1', 'animation_ik_v1', 'animation_ik_clearance_v1', 'animation_root_motion_v1',
    'camera_lens_v1', 'character_stance_v1', 'animation_ik_end_orientation_v1', 'animation_grounding_control_v1', 'animation_rate_v1', 'camera_pose_v1', 'capsule_cast_v1', 'physical_rig_v1', 'physical_rig_drive_v1', 'physical_rig_animation_v1', 'physical_recovery_v1', 'item_attachment_v1',
    'item_attachment_contact_v1', 'item_attachment_surface_v1', 'item_attachment_recovery_v1', 'item_attachment_release_v1', 'item_attachment_pickup_orientation_v1', 'item_attachment_pickup_v1', 'item_attachment_pickup_clearance_v1', 'item_attachment_pickup_pose_v1', 'item_attachment_pickup_blend_v1', 'item_attachment_pickup_hand_fallback_v1', 'item_attachment_pickup_steering_v1', 'item_attachment_aim_v1', 'particle_burst_v1', 'surface_mark_v1', 'surface_mark_direction_v2', 'surface_mark_texture_v3', 'surface_mark_timed_v4', 'surface_wetness_v1', 'solar_lighting_v1', 'water_reservoir_exchange_v1', 'weather_wind_v1', 'water_sample_v1', 'navigation_query_v1'))
NAVIGATION = 'navigation_query_v1'


def need(value, message):
    if not value:
        raise ValueError(message)


def read_text(path, cap=1024*1024):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= cap, 'A bounded regular metadata source is required.')
    return path.read_text(encoding='utf-8-sig')


def read_json(path):
    def pairs(rows):
        result = {}
        for key, value in rows:
            need(key not in result, 'Duplicate JSON member.')
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('Nonfinite JSON metadata.')
    return json.loads(read_text(path), object_pairs_hook=pairs, parse_constant=invalid)


def canonical(header):
    text = read_text(header)
    numbers = {}
    for declaration in re.findall(r'inline constexpr std::uint32_t ([^;]+);', text):
        for name, value in re.findall(r'\b([a-z_]+)\s*=\s*([0-9]+)\b', declaration):
            need(name not in numbers, 'Duplicate native ABI constant.')
            numbers[name] = int(value)
    symbols = dict(re.findall(r'inline constexpr const char\* ([a-z_]+)="([a-z0-9_]+)";', text))
    body = re.search(r'inline Contract available_contract\(bool navigation_bound=true,bool storage_bound=true\) \{(.*?)\n\}', text, re.S)
    need(body is not None, 'Unsupported canonical availability function shape.')
    body = body.group(1)
    need('std::vector<std::string> features{baseline_feature};' in text and
         'if(navigation_bound && runtime_navigation_available())result.features.push_back(navigation_feature);' in body and
         re.search(r'if\(storage_bound\) \{\s+result.services_bytes=reservoir_exchange_services_bytes;\s+'
                   r'result.features.push_back\(reservoir_exchange_feature\);\s+\}', body),
         'Canonical baseline or navigation availability policy changed.')
    refs = ['baseline_feature', *re.findall(r'result\.features\.push_back\(([a-z_]+)\);', body)]
    need(len(refs) == len(set(refs)) and all(name in symbols for name in refs), 'Canonical native feature symbols are incomplete or duplicated.')
    features = [symbols[name] for name in refs]
    need(set(features) == KNOWN_FEATURES and len(features) == 48 and refs.count('navigation_feature') == 1,
         'Known native availability feature contract changed.')
    extents = re.findall(r'result\.services_bytes=([a-z_]+);', body)
    need(extents and extents[-1] == 'water_sample_services_bytes' and all(name in numbers for name in extents),
         'Canonical service allocation endpoint changed.')
    need((numbers.get('call_version'), numbers.get('call_bytes'), numbers.get('services_version'),
          numbers.get(extents[-1])) == (1, 80, 7, 616), 'Known native call/epoch/extent contract changed.')
    return dict(call_version=numbers['call_version'], call_bytes=numbers['call_bytes'],
                services_version=numbers['services_version'], services_bytes=numbers[extents[-1]], features=features)


def validate(runtime, header):
    policy = canonical(header)
    need(type(runtime) is dict and runtime.get('format') == 'poima.runtime' and
         type(runtime.get('version')) is int and runtime['version'] == 1, 'Invalid runtime descriptor envelope.')
    for field in ('call_version', 'call_bytes', 'services_version', 'services_bytes'):
        value = runtime.get('gameplay_'+field)
        need(type(value) is int and value == policy[field], 'Runtime gameplay '+field+' differs from canonical native availability.')
    flags = runtime.get('features')
    need(type(flags) is dict and type(flags.get('navigation')) is bool and type(flags.get('simulation')) is bool,
         'Runtime navigation and simulation capabilities must be Boolean.')
    need(not flags['navigation'] or flags['simulation'], 'Navigation requires simulation in the installed runtime.')
    if 'atmosphere_sky' in flags:
        need(type(flags['atmosphere_sky']) is bool, 'Runtime atmospheric sky capability must be Boolean.')
        need(not flags['atmosphere_sky'] or (flags.get('renderer') is True and flags['simulation']),
             'Atmospheric sky requires rendering and simulation in the installed runtime.')
    if 'aerial_perspective' in flags:
        need(type(flags['aerial_perspective']) is bool, 'Runtime aerial perspective capability must be Boolean.')
        need(not flags['aerial_perspective'] or flags.get('atmosphere_sky') is True,
             'Aerial perspective requires atmospheric sky in the installed runtime.')
    if 'volumetric_clouds' in flags:
        need(type(flags['volumetric_clouds']) is bool, 'Runtime volumetric clouds capability must be Boolean.')
        need(not flags['volumetric_clouds'] or flags.get('atmosphere_sky') is True,
             'Volumetric clouds require atmospheric sky in the installed runtime.')
    if 'cloud_shadows' in flags:
        need(type(flags['cloud_shadows']) is bool, 'Runtime cloud shadows capability must be Boolean.')
        need(not flags['cloud_shadows'] or flags.get('volumetric_clouds') is True,
             'Cloud shadows require volumetric clouds in the installed runtime.')
    features = runtime.get('gameplay_features')
    need(type(features) is list and all(type(name) is str for name in features) and
         len(features) == len(set(features)), 'Runtime gameplay features must be unique strings.')
    expected = set(policy['features'])
    if not flags['navigation']:
        expected.remove(NAVIGATION)
    need(set(features) == expected and len(features) == len(expected), 'Runtime gameplay feature membership differs from canonical native availability.')
    # Feature order is not rights: CMake preserves its existing conditional
    # navigation append, while the native availability function inserts it earlier.
    return dict(passed=True, services_version=policy['services_version'], services_bytes=policy['services_bytes'],
                call_version=policy['call_version'], call_bytes=policy['call_bytes'],
                feature_count=len(expected), navigation=flags['navigation'])


def generated_fields(cmake, navigation):
    """Read the two packaging declarations and the unchanged navigation branch."""
    text = read_text(cmake)
    extent = re.findall(r'^set\(POIMA_RUNTIME_GAMEPLAY_SERVICES_BYTES ([0-9]+)\)$', text, re.M)
    features = re.findall(r'^set\(POIMA_RUNTIME_GAMEPLAY_FEATURES "(.*?)"\)$', text, re.M)
    need(len(extent) == len(features) == 1, 'Packaging declarations are missing or duplicated.')
    base = json.loads('['+features[0].replace('\\"', '"')+']')
    branch = ('set(POIMA_RUNTIME_NAVIGATION false)\n'
              'if(POIMA_ENABLE_NAVIGATION AND POIMA_ENABLE_SIMULATION)\n'
              '    set(POIMA_RUNTIME_NAVIGATION true)\n'
              '    string(APPEND POIMA_RUNTIME_GAMEPLAY_FEATURES ", \\\"navigation_query_v1\\\"")\n'
              'endif()')
    need(branch in text and NAVIGATION not in base, 'Packaging navigation conditional or static feature scope changed.')
    return dict(gameplay_services_bytes=int(extent[0]), gameplay_features=base+([NAVIGATION] if navigation else []))


def self_test(header, cmake, stale_runtime=None):
    policy = canonical(header)
    seed = dict(format='poima.runtime', version=1, gameplay_call_version=1, gameplay_call_bytes=80,
                gameplay_services_version=7, features=dict(simulation=True, navigation=False))
    cases = 0
    for navigation in (False, True):
        generated = copy.deepcopy(seed);generated['features']['navigation'] = navigation
        generated.update(generated_fields(cmake, navigation))
        result = validate(generated, header)
        need(result['feature_count'] == (48 if navigation else 47), 'Generated descriptor has the wrong feature count.')
        cases += 1
    good = copy.deepcopy(seed);good.update(generated_fields(cmake, False))
    def reject(value):
        nonlocal cases
        try:
            validate(value, header)
        except ValueError:
            cases += 1
            return
        raise AssertionError('Invalid descriptor was accepted.')
    atmosphere = copy.deepcopy(good)
    atmosphere['features'].update(renderer=True, atmosphere_sky=True)
    validate(atmosphere, header)
    cases += 1
    for flags in (dict(renderer=False, atmosphere_sky=True),
                  dict(renderer=True, simulation=False, atmosphere_sky=True),
                  dict(renderer=True, atmosphere_sky='true')):
        invalid_atmosphere = copy.deepcopy(good)
        invalid_atmosphere['features'].update(flags)
        reject(invalid_atmosphere)
    for flags in (dict(renderer=True, atmosphere_sky=True, aerial_perspective=True),
                  dict(aerial_perspective=False),
                  dict(renderer=True, atmosphere_sky=True, volumetric_clouds=True),
                  dict(volumetric_clouds=False),
                  dict(renderer=True, atmosphere_sky=True, volumetric_clouds=True, cloud_shadows=True),
                  dict(cloud_shadows=False)):
        candidate = copy.deepcopy(good)
        candidate['features'].update(flags)
        validate(candidate, header)
        cases += 1
    for flags in (dict(renderer=True, atmosphere_sky=True, aerial_perspective='true'),
                  dict(renderer=True, atmosphere_sky=False, aerial_perspective=True),
                  dict(renderer=True, aerial_perspective=True),
                  dict(renderer=True, atmosphere_sky=True, volumetric_clouds='true'),
                  dict(renderer=True, atmosphere_sky=False, volumetric_clouds=True),
                  dict(renderer=True, volumetric_clouds=True),
                  dict(renderer=True, atmosphere_sky=True, volumetric_clouds=True, cloud_shadows='true'),
                  dict(renderer=True, atmosphere_sky=True, volumetric_clouds=False, cloud_shadows=True),
                  dict(renderer=True, atmosphere_sky=True, cloud_shadows=True)):
        candidate = copy.deepcopy(good)
        candidate['features'].update(flags)
        reject(candidate)
    unnamed_616 = copy.deepcopy(good)
    unnamed_616['gameplay_features'].remove('water_sample_v1')
    reject(unnamed_616)
    previous_608 = copy.deepcopy(unnamed_616)
    previous_608['gameplay_services_bytes'] = 608
    reject(previous_608)
    unnamed_608 = copy.deepcopy(previous_608)
    unnamed_608['gameplay_features'].remove('weather_wind_v1')
    reject(unnamed_608)
    previous_600 = copy.deepcopy(unnamed_608)
    previous_600['gameplay_services_bytes'] = 600
    reject(previous_600)
    unnamed_600 = copy.deepcopy(previous_600)
    unnamed_600['gameplay_features'].remove('water_reservoir_exchange_v1')
    reject(unnamed_600)
    previous_584 = copy.deepcopy(unnamed_600)
    previous_584['gameplay_services_bytes'] = 584
    need(len(previous_584['gameplay_features']) == 44, 'Retained584 witness changed its frozen feature membership.')
    reject(previous_584)
    before_orientation = copy.deepcopy(previous_584)
    before_orientation['gameplay_features'].remove('item_attachment_pickup_orientation_v1')
    reject(before_orientation)
    unnamed_584 = copy.deepcopy(before_orientation)
    unnamed_584['gameplay_features'].remove('solar_lighting_v1')
    reject(unnamed_584)
    previous_576 = copy.deepcopy(unnamed_584)
    previous_576['gameplay_services_bytes'] = 576
    need(len(previous_576['gameplay_features']) == 42, 'Retained576 witness changed its frozen feature membership.')
    reject(previous_576)
    short_576 = copy.deepcopy(good);short_576['gameplay_services_bytes'] = 576;reject(short_576)
    unnamed_576 = copy.deepcopy(previous_576)
    unnamed_576['gameplay_features'].remove('surface_wetness_v1')
    reject(unnamed_576)
    previous_568 = copy.deepcopy(unnamed_576)
    previous_568['gameplay_services_bytes'] = 568
    need(len(previous_568['gameplay_features']) == 41, 'Retained568 witness changed its frozen feature membership.')
    reject(previous_568)
    short_568 = copy.deepcopy(good);short_568['gameplay_services_bytes'] = 568;reject(short_568)
    unnamed_568 = copy.deepcopy(previous_568)
    unnamed_568['gameplay_features'].remove('surface_mark_timed_v4')
    reject(unnamed_568)
    previous_560 = copy.deepcopy(unnamed_568)
    previous_560['gameplay_services_bytes'] = 560
    need(len(previous_560['gameplay_features']) == 40, 'Retained560 witness changed its frozen feature membership.')
    reject(previous_560)
    short_560 = copy.deepcopy(good);short_560['gameplay_services_bytes'] = 560;reject(short_560)
    unnamed_560 = copy.deepcopy(previous_560)
    unnamed_560['gameplay_features'].remove('surface_mark_texture_v3')
    reject(unnamed_560)
    previous_552 = copy.deepcopy(unnamed_560)
    previous_552['gameplay_services_bytes'] = 552
    need(len(previous_552['gameplay_features']) == 39, 'Retained552 witness changed its frozen feature membership.')
    reject(previous_552)
    short_552 = copy.deepcopy(good);short_552['gameplay_services_bytes'] = 552;reject(short_552)
    unnamed_552 = copy.deepcopy(previous_552)
    unnamed_552['gameplay_features'].remove('surface_mark_direction_v2')
    reject(unnamed_552)
    previous_544 = copy.deepcopy(unnamed_552)
    previous_544['gameplay_services_bytes'] = 544
    need(len(previous_544['gameplay_features']) == 38, 'Retained544 witness changed its frozen feature membership.')
    reject(previous_544)
    short_544 = copy.deepcopy(good);short_544['gameplay_services_bytes'] = 544;reject(short_544)
    unnamed_544 = copy.deepcopy(previous_544)
    unnamed_544['gameplay_features'].remove('surface_mark_v1')
    reject(unnamed_544)
    previous_536 = copy.deepcopy(unnamed_544)
    previous_536['gameplay_services_bytes'] = 536
    need(len(previous_536['gameplay_features']) == 37, 'Retained536 witness changed its frozen feature membership.')
    reject(previous_536)
    short_536 = copy.deepcopy(good);short_536['gameplay_services_bytes'] = 536;reject(short_536)
    unnamed_536 = copy.deepcopy(previous_536)
    unnamed_536['gameplay_features'].remove('particle_burst_v1')
    reject(unnamed_536)
    previous_528 = copy.deepcopy(unnamed_536)
    previous_528['gameplay_services_bytes'] = 528
    need(len(previous_528['gameplay_features']) == 36, 'Retained528 witness changed its frozen feature membership.')
    reject(previous_528)
    short_528 = copy.deepcopy(good);short_528['gameplay_services_bytes'] = 528;reject(short_528)
    old_496 = copy.deepcopy(previous_528)
    old_496['gameplay_services_bytes'] = 496
    for feature in ('item_attachment_pickup_hand_fallback_v1', 'item_attachment_pickup_steering_v1', 'item_attachment_pickup_blend_v1', 'item_attachment_pickup_pose_v1', 'item_attachment_pickup_clearance_v1', 'animation_ik_clearance_v1', 'physical_recovery_v1', 'item_attachment_v1', 'item_attachment_contact_v1', 'item_attachment_surface_v1', 'item_attachment_recovery_v1', 'item_attachment_release_v1', 'item_attachment_pickup_v1', 'item_attachment_aim_v1'):
        old_496['gameplay_features'].remove(feature)
    need(len(old_496['gameplay_features']) == 22, 'Retained496 witness changed its frozen feature membership.')
    reject(old_496)
    old_512 = copy.deepcopy(old_496);old_512['gameplay_services_bytes'] = 512
    old_512['gameplay_features'].append('physical_recovery_v1');reject(old_512)
    pre_hand = copy.deepcopy(previous_528);pre_hand['gameplay_features'].remove('item_attachment_pickup_hand_fallback_v1');reject(pre_hand)
    pre_steer = copy.deepcopy(pre_hand);pre_steer['gameplay_features'].remove('item_attachment_pickup_steering_v1');reject(pre_steer)
    pre_blend = copy.deepcopy(pre_steer);pre_blend['gameplay_features'].remove('item_attachment_pickup_blend_v1');reject(pre_blend)
    pre_pose = copy.deepcopy(pre_blend);pre_pose['gameplay_features'].remove('item_attachment_pickup_pose_v1');reject(pre_pose)
    pre_final = copy.deepcopy(pre_pose);pre_final['gameplay_features'].remove('item_attachment_pickup_clearance_v1');reject(pre_final)
    pre_clearance = copy.deepcopy(pre_final);pre_clearance['gameplay_features'].remove('animation_ik_clearance_v1');reject(pre_clearance)
    old_aim_528 = copy.deepcopy(pre_clearance);old_aim_528['gameplay_features'].remove('item_attachment_aim_v1');reject(old_aim_528)
    old_pickup_528 = copy.deepcopy(old_aim_528);old_pickup_528['gameplay_features'].remove('item_attachment_pickup_v1');reject(old_pickup_528)
    old_release_528 = copy.deepcopy(old_pickup_528);old_release_528['gameplay_features'].remove('item_attachment_release_v1');reject(old_release_528)
    strict_528 = copy.deepcopy(old_release_528);strict_528['gameplay_features'].remove('item_attachment_recovery_v1');reject(strict_528)
    old_528 = copy.deepcopy(strict_528);old_528['gameplay_features'].remove('item_attachment_surface_v1');reject(old_528)
    older_528 = copy.deepcopy(old_528);older_528['gameplay_features'].remove('item_attachment_contact_v1');reject(older_528)
    stale = read_json(stale_runtime) if stale_runtime else copy.deepcopy(old_496)
    if stale_runtime is None:
        stale['gameplay_services_bytes'] = 256
        stale['gameplay_features'] = [name for name in old_496['gameplay_features'] if name not in
            ('input_actions_v1', 'hit_regions_v1', 'animation_ik_v1', 'animation_root_motion_v1', 'camera_lens_v1', 'character_stance_v1', 'animation_ik_end_orientation_v1', 'animation_grounding_control_v1', 'animation_rate_v1', 'camera_pose_v1', 'capsule_cast_v1', 'physical_rig_v1', 'physical_rig_drive_v1', 'physical_rig_animation_v1')]
    need(stale['gameplay_services_bytes'] == 256, 'The retained regression witness must be the known stale 256-byte descriptor.')
    reject(stale)
    # The previous 400-byte runtime is a separate stale packaging witness,
    # retaining all of its old feature names. Compatibility of old gameplay
    # consumers remains separate from current installed-runtime metadata.
    old_400 = copy.deepcopy(old_496)
    old_400['gameplay_services_bytes'] = 400
    old_400['gameplay_features'] = [name for name in old_496['gameplay_features'] if name not in ('physical_rig_v1', 'physical_rig_drive_v1', 'physical_rig_animation_v1')]
    need(len(old_400['gameplay_features']) == 19, 'Retained 400-byte witness lost an earlier feature.')
    reject(old_400)
    # A new feature name cannot make an old allocation large enough.
    spoofed_400 = copy.deepcopy(old_400);spoofed_400['gameplay_features'].append('physical_rig_v1')
    reject(spoofed_400)
    spoofed_400['gameplay_features'].append('physical_rig_drive_v1');reject(spoofed_400)
    # Preserve the actual previous424 feature set as another stale packaging
    # witness; old consumer compatibility is tested independently.
    old_424 = copy.deepcopy(old_496);old_424['gameplay_services_bytes'] = 424
    old_424['gameplay_features'] = [name for name in old_496['gameplay_features'] if name not in
        ('physical_rig_drive_v1', 'physical_rig_animation_v1')]
    need(len(old_424['gameplay_features']) == 20, 'Retained424 witness lost an earlier feature.')
    reject(old_424)
    spoofed_424 = copy.deepcopy(old_424);spoofed_424['gameplay_features'].append('physical_rig_drive_v1');reject(spoofed_424)
    unnamed_448 = copy.deepcopy(old_424);unnamed_448['gameplay_services_bytes'] = 448;reject(unnamed_448)
    # The previous 448-byte installed runtime remains a stale descriptor, even
    # though unchanged 448-byte gameplay consumers remain supported separately.
    old_448 = copy.deepcopy(old_496);old_448['gameplay_services_bytes'] = 448
    old_448['gameplay_features'].remove('physical_rig_animation_v1')
    need(len(old_448['gameplay_features']) == 21 and
         set(old_448['gameplay_features']) == set(old_424['gameplay_features'])|{'physical_rig_drive_v1'},
         'Retained448 witness changed its frozen feature membership.')
    reject(old_448)
    spoofed_448 = copy.deepcopy(old_448);spoofed_448['gameplay_features'].append('physical_rig_animation_v1');reject(spoofed_448)
    unnamed_496 = copy.deepcopy(old_448);unnamed_496['gameplay_services_bytes'] = 496;reject(unnamed_496)
    # The larger allocation and animation name cannot replace either required
    # physical feature. These are current-runtime metadata membership checks,
    # not claims about negotiated consumer marker permissions.
    for prerequisite in ('physical_rig_v1', 'physical_rig_drive_v1'):
        incomplete_496 = copy.deepcopy(old_496);incomplete_496['gameplay_features'].remove(prerequisite);reject(incomplete_496)
    # Reconstruct generated packaging fields on the actual retained metadata,
    # retaining its platform/capability fields; validate the corrected result.
    corrected = copy.deepcopy(stale);corrected.update(generated_fields(cmake, corrected['features']['navigation']))
    validate(corrected, header);cases += 1
    for field, value in (('gameplay_call_version', 2), ('gameplay_call_bytes', 79),
                         ('gameplay_services_version', 8), ('gameplay_services_bytes', 320),
                         ('gameplay_services_bytes', True)):
        bad = copy.deepcopy(good);bad[field] = value;reject(bad)
    for features in (good['gameplay_features'][:-1], good['gameplay_features']+[NAVIGATION],
                     good['gameplay_features']+['unknown_v1'], good['gameplay_features']+[good['gameplay_features'][0]]):
        bad = copy.deepcopy(good);bad['gameplay_features'] = features;reject(bad)
    bad = copy.deepcopy(good);bad['features']['navigation'] = True;reject(bad)
    bad['gameplay_features'].append(NAVIGATION);bad['features']['simulation'] = False;reject(bad)
    need(policy['services_bytes'] == 616, 'Canonical extent changed during file-only tests.')
    return dict(passed=True, file_only_checks=cases, retained_stale_descriptor_rejected=True, retained_400_descriptor_rejected=True,
                retained_424_descriptor_rejected=True, retained_448_descriptor_rejected=True,
                unnamed_496_and_missing_physical_dependencies_rejected=True, retained_496_and_512_descriptors_rejected=True,
                old_528_missing_contact_rejected=True, old_528_missing_surface_rejected=True,
                retained_and_spoofed_528_rejected=True, unnamed_536_rejected=True,
                retained_and_spoofed_536_rejected=True, unnamed_544_rejected=True,
                retained_and_spoofed_544_rejected=True, unnamed_552_rejected=True,
                retained_and_spoofed_568_rejected=True, unnamed_576_rejected=True,
                retained_and_spoofed_576_rejected=True, unnamed_584_rejected=True,
                retained_584_and_unnamed_600_rejected=True,
                generated_navigation_false_and_true_checked=True, atmosphere_capability_checked=True,
                aerial_perspective_capability_checked=True, volumetric_clouds_capability_checked=True,
                cloud_shadows_capability_checked=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path)
    parser.add_argument('--header', type=Path, default=ROOT/'include/poima/gameplay_compatibility.hpp')
    parser.add_argument('--cmake', type=Path, default=ROOT/'CMakeLists.txt')
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--stale-runtime', type=Path)
    args = parser.parse_args()
    if bool(args.runtime) == args.self_test:
        parser.error('Supply --runtime OR --self-test.')
    if args.stale_runtime and not args.self_test:
        parser.error('--stale-runtime requires --self-test.')
    try:
        result = self_test(args.header, args.cmake, args.stale_runtime) if args.self_test else validate(read_json(args.runtime), args.header)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, AssertionError, KeyError, OSError, TypeError) as error:
        print(json.dumps(dict(passed=False, error=str(error)), sort_keys=True))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
