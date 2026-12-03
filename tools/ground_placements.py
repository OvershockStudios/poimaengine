#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan, propose, apply, or restore bounded world-up corrections for static props."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path, PureWindowsPath

from placement_audit import (
    RpcError, TransportError, WorldClient, audit, check, new_id, number,
    observe_sample, parse_plan, transform, valid_id,
)


FORMAT = 'poima.ground-placement-proposal.v1'
POINT_EPSILON = .0001
CONTACT_MARGIN = .00002
MESHES = {'StaticMesh', 'MeshRenderer'}
STATIC_COMPONENTS = MESHES | {'BoxCollider', 'MeshCollider',
    'Transform', 'PbrMaterial', 'PbrTextures', 'SurfaceWetness', 'AcousticMaterial',
}
IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]


@contextmanager
def frozen_runtime(client, revision):
    session = new_id()
    start = client.call('runtime.start', dict(session_id=session, revision=revision))
    try:
        check(start['tick'] == 0, 'Expected the fresh authored runtime at tick zero.')
        yield session
    finally:
        client.call('runtime.stop', dict(session_id=session))


def inspect(client):
    world = client.call('world.inspect')
    check(world['persisted'] and world['revision'] > 0 and not world['read_only'],
          'An existing writable authored world is required.')
    return world


class Authored:
    def __init__(self, client, revision):
        self.client = client
        self.revision = revision
        self.entities = {}

    def entity(self, entity_id):
        if entity_id not in self.entities:
            try:
                result = self.client.call('entity.get', dict(id=entity_id, revision=self.revision))
            except RpcError as error:
                if error.code != -32004:
                    raise
                result = {'value':None}
            self.entities[entity_id] = result['value']
        return self.entities[entity_id]

    def children(self, entity_id):
        return self.client.call('entity.query', dict(revision=self.revision, parent=entity_id,
                                                     limit=1))['entities']

    def matrix(self, entity_id):
        if entity_id is None:
            return IDENTITY
        result = self.client.call('entity.world_transform', dict(id=entity_id, revision=self.revision))
        check(result['layout'] == 'column_major', 'Unexpected entity matrix layout.')
        return result['matrix']

    def static_chain(self, entity_id):
        # Limit traversal for nonstandard documents and refuse unknown owners.
        for _ in range(64):
            if entity_id is None:
                return True
            entity = self.entity(entity_id)
            if entity is None:
                return False
            components = entity['components']
            if (components.keys() - STATIC_COMPONENTS
                    or components.get('BoxCollider', {}).get('motion', 'static') != 'static'):
                return False
            entity_id = entity['parent']
        return False


def local_up(matrix):
    def cross(a, b):
        return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]

    def dot(a, b):
        return sum(x*y for x,y in zip(a,b,strict=True))

    a, b, c = (matrix[i:i+3] for i in (0,4,8))
    cofactors = (cross(b,c), cross(c,a), cross(a,b))
    determinant = dot(a,cofactors[0])
    magnitude = math.hypot(*a)*math.hypot(*b)*math.hypot(*c)
    if not math.isfinite(magnitude) or magnitude == 0 or abs(determinant) <= 1e-6*magnitude:
        return None
    up = [column[1]/determinant for column in cofactors]
    world = [sum(matrix[4*axis+row]*up[axis] for axis in range(3)) for row in range(3)]
    if math.hypot(*up) > 1000 or math.dist(world,[0,1,0]) > 1e-8:
        return None
    return up


def classify(authored, target, all_support):
    entity_id = target['entity']
    if target['policy'] != 'grounded':
        return 'intentional_span_or_overhang'
    if entity_id in all_support:
        return 'designated_support'
    if target.get('ignore_entities'):
        return 'external_ignored_colliders'
    entity = authored.entity(entity_id)
    if entity is None:
        return 'missing_entity'
    components = entity['components']
    if not MESHES.intersection(components) or not authored.static_chain(entity_id):
        return 'unsupported_prop_or_ancestry'
    if authored.children(entity_id):
        return 'has_children'
    matrix = authored.matrix(entity_id)
    footprints = [(point[0],point[2]) for sample in target['samples'] if sample['role']=='contact'
                  for point in [transform(matrix,sample['local'])]]
    if not any(math.dist(footprints[0],other)>POINT_EPSILON for other in footprints[1:]):
        return 'coincident_contact_footprints'
    up = local_up(authored.matrix(entity['parent']))
    if up is None:
        return 'unsafe_parent_transform'
    return entity, matrix, up


def contact_rows(target):
    return [row for row in target['samples'] if row['sample']['role']=='contact']


def same_support(first, later):
    old, new = first['reply']['hit'], later['reply']['hit']
    return (old is not None and new is not None and
            all(old[key] == new[key] for key in ('entity','surface','triangle')) and
            math.dist(old['position'],new['position']) <= POINT_EPSILON)


def suggest(client, authored, target, contact, placement, limit, session):
    entity, matrix, up = placement
    result = dict(entity=target['entity'],status='refused',reason=None)
    rows = contact_rows(contact)
    if any(row['signed_gap_m'] is None for row in rows):
        return result | dict(reason='unknown_contact')
    if math.dist(contact['entity_reply']['world_matrix'],matrix) > POINT_EPSILON:
        return result | dict(reason='runtime_pose_differs_from_authored')
    for entity_id in {row['reply']['hit']['entity'] for row in rows}:
        if not authored.static_chain(entity_id):
            return result | dict(reason='unsupported_support_ancestry')
    if all(row['status']=='supported' for row in rows):
        return result | dict(status='unchanged',reason='within_contact_tolerances')

    lower = max(-row['sample']['max_embed_m']-row['signed_gap_m'] for row in rows)
    upper = min(row['sample']['max_clearance_m']-row['signed_gap_m'] for row in rows)
    result['contact_interval_m'] = [lower,upper]
    if lower > upper:
        return result | dict(reason='incompatible_contact_intervals')
    lo, hi = max(lower+CONTACT_MARGIN,-limit), min(upper-CONTACT_MARGIN,limit)
    if lo > hi:
        return result | dict(reason='outside_shift_limit_or_precision_margin')
    shift = min(max(0,lo),hi)
    prior = entity['components']['Transform']
    position = [value+shift*axis for value,axis in zip(prior['position'],up,strict=True)]
    if not all(number(value,-1e9,1e9) for value in position):
        return result | dict(reason='local_translation_outside_native_bounds')

    shifted = []
    for old in rows:
        x,y,z = old['world_point']
        sample = old['sample']
        support = sample.get('support_entities',target['support_entities'])
        predicted = observe_sample(client,dict(session_id=session,tick=0),[x,y+shift,z],
                                   sample,support,old['query']['ignore'])
        shifted.append(predicted)
        if predicted['status'] != 'supported' or not same_support(old,predicted):
            return result | dict(reason='shifted_support_changed',shifted_rays=shifted)
    return result | dict(status='proposed',world_shift_m=shift,prior_transform=prior,
                         proposed_transform=prior | dict(position=position),shifted_rays=shifted)


def base_plan(client, revision, source, *, near_base=False, distributed=False):
    kind = 'near-base' if near_base else 'flat-base'
    check(isinstance(source, dict) and set(source) == {'format', 'targets'} and
          source['format'] == f'poima.{kind}-contact-input.v1', f'Expected a {kind} contact input v1.')
    targets = source['targets']
    check(isinstance(targets, list) and 1 <= len(targets) <= 16, f'Supply 1–16 {kind} targets.')
    sample_fields = ('above_m', 'below_m', 'max_clearance_m', 'max_embed_m', 'min_up_normal')
    fields = {'entity', 'node', 'support_entities', *sample_fields}
    if near_base:
        fields.add('base_band_m')
    authored = Authored(client, revision)
    meshes = {}
    planned, coverage = [], []
    for target in targets:
        check(isinstance(target, dict) and set(target) == fields, f'Invalid {kind} target fields.')
        entity_id, node = target['entity'], target['node']
        check(valid_id(entity_id) and type(node) is int and node >= 0, 'Invalid entity ID or model node.')
        entity = authored.entity(entity_id)
        mesh = entity['components'].get('StaticMesh') if entity is not None else None
        check(mesh is not None, f'{entity_id}: expected a cooked StaticMesh primitive.')
        binding = (mesh['asset'], mesh['primitive'], node)
        band = target['base_band_m'] if near_base else 0
        check(not near_base or number(band, .001, 1000), 'Expected a base band of .001–1000 local meters.')
        if binding not in meshes:
            meshes[binding] = cooked_vertices(client, *binding)
        base = base_vertices(meshes[binding], band, distributed=distributed)
        if distributed:
            matrix = authored.matrix(entity_id)
            base, selection = distribute_footprints(base, matrix)
            coverage.append(dict(entity=entity_id, asset=mesh['asset'], primitive=mesh['primitive'],
                                 base_band_m=band, cooked_vertices=len(meshes[binding]),
                                 authored_world_matrix=matrix, **selection))
        tolerances = {name: target[name] for name in sample_fields}
        samples = [dict(name=f'base vertex {index}', role='contact', local=list(vertex), **tolerances)
                   for index, vertex in enumerate(base, start=1)]
        planned.append(dict(entity=entity_id, policy='grounded',
                            support_entities=target['support_entities'], samples=samples))
    plan = dict(format='poima.placement-audit-plan.v1', targets=planned)
    parse_plan(plan)
    return plan, coverage


def cooked_vertices(client, asset, primitive, node):
    # Sample the rigid primitive in mesh-local coordinates. The authored runtime
    # entity matrix supplies placement, including any source node transform
    # already applied during instantiation.
    items = client.call('asset.inspect', dict(asset=asset, section='primitives',
                                             offset=primitive, limit=1))['items']
    check(len(items) == 1 and items[0]['index'] == primitive and not items[0]['skinned'],
          'Expected a rigid cooked primitive.')
    count = items[0]['vertices']
    check(3 <= count <= 4096, 'Expected 3–4096 vertices in the selected primitive.')
    vertices = []
    for offset in range(0, count, 64):
        page = client.call('asset.animation.sample', dict(asset=asset, time=0, section='vertices',
                           node=node, primitive=primitive, offset=offset, limit=64))
        check(page['total'] == count and len(page['items']) == min(64, count - offset),
              'Unexpected cooked vertex page.')
        vertices.extend(tuple(item['position']) for item in page['items'])
    return vertices


def base_vertices(vertices, band, *, distributed=False):
    bottom = min(point[1] for point in vertices)
    lowest = {}
    for point in vertices:
        x, y, z = point
        if y - bottom <= band:
            prior = lowest.get((x, z))
            if prior is None or y < prior[1]:
                lowest[x, z] = point
    base = sorted(lowest.values())
    region = 'near-base band' if band else 'local minimum-Y plane'
    if distributed:
        check(len(base) >= 3, f'Expected at least three distinct vertex footprints in the {region}.')
    else:
        check(3 <= len(base) <= 32, f'Expected 3–32 distinct vertex footprints in the {region}.')
    first, second = base[:2]
    check(any((second[0] - first[0]) * (point[2] - first[2]) !=
              (second[2] - first[2]) * (point[0] - first[0]) for point in base[2:]),
          f'Expected noncollinear footprints in the {region}.')
    return base


def distribute_footprints(base, matrix):
    points = [transform(matrix, vertex) for vertex in base]
    xz = [(x, z) for x, _, z in points]
    candidates = range(len(base))
    left, right = (select(candidates, key=lambda i: xz[i][0]) for select in (min, max))
    front, back = (select(candidates, key=lambda i: xz[i][1]) for select in (min, max))
    center = ((xz[left][0] + xz[right][0]) / 2, (xz[front][1] + xz[back][1]) / 2)
    central = min(candidates, key=lambda i: math.dist(xz[i], center))
    lowest = min(candidates, key=lambda i: points[i][1])
    nearest = [math.inf] * len(base)
    selected = []

    def select(index):
        if nearest[index] > 0:
            selected.append(index)
            for other, point in enumerate(xz):
                nearest[other] = min(nearest[other], math.dist(xz[index], point))

    for index in (lowest, left, right, front, back, central):
        select(index)
    while len(selected) < 32:
        index = max(candidates, key=nearest.__getitem__)
        if nearest[index] == 0:
            break
        select(index)

    omitted = len(base) - len(selected)
    selected_set = set(selected)
    farthest = max((i for i in candidates if i not in selected_set), key=nearest.__getitem__, default=None)
    coverage = dict(near_base_vertex_footprints=len(base), selected_footprints=len(selected),
                    unprobed_footprints=omitted,
                    max_unprobed_distance_world_xz_m=nearest[farthest] if omitted else 0,
                    farthest_unprobed_local=base[farthest] if omitted else None)
    return [base[i] for i in selected], coverage


def review_near_base(client, world, data):
    revision = world['revision']
    plan, coverage = base_plan(client, revision, data, near_base=True, distributed=True)
    with frozen_runtime(client, revision) as session:
        evidence = audit(client, plan['targets'], session, 0)
        identity = evidence['runtime_before']
        check(identity['world_id'] == world['world_id'] and identity['authored_revision'] == revision
              and not identity['source_stale'], 'Runtime did not load the pinned authored revision.')
        for contact, row in zip(evidence['targets'], coverage, strict=True):
            check(contact['entity'] == row['entity'] and
                  math.dist(contact['entity_reply']['world_matrix'], row['authored_world_matrix']) <= POINT_EPSILON,
                  'Runtime pose differs from the authored footprint pose.')
    return dict(format='poima.near-base-coverage-review.v1', authored_world=world,
                coverage=coverage, evidence=evidence)


def compute(client, world, targets, limit):
    authored = Authored(client,world['revision'])
    all_support = {support for target in targets for support in target['support_entities']}
    placements = {target['entity']:classify(authored,target,all_support) for target in targets}
    eligible = [target for target in targets if not isinstance(placements[target['entity']],str)]
    decisions = {entity:dict(entity=entity,status='refused',reason=reason)
                 for entity,reason in placements.items() if isinstance(reason,str)}
    baseline = None
    if eligible:
        with frozen_runtime(client,world['revision']) as session:
            baseline = audit(client,eligible,session,0)
            identity = baseline['runtime_before']
            check(identity['world_id']==world['world_id'] and identity['authored_revision']==world['revision']
                  and not identity['source_stale'], 'Runtime did not load the pinned authored revision.')
            for target, contact in zip(eligible,baseline['targets'],strict=True):
                entity_id = target['entity']
                decisions[entity_id] = suggest(client,authored,target,contact,placements[entity_id],limit,session)
    return [decisions[target['entity']] for target in targets], baseline


def request_ids(proposal):
    # Bind the inverse operation to the verified apply receipt. Changing either
    # transform, the source guard, or the review evidence produces different IDs.
    payload = {key:value for key,value in proposal.items()
               if key not in ('apply_request_id','restore_request_id')}
    encoded = json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return {f'{operation}_request_id':hashlib.sha256(operation.encode()+encoded).hexdigest()[:32]
            for operation in ('apply','restore')}


def candidates(proposal):
    rows = [row for row in proposal['decisions'] if row['status']=='proposed']
    entities = [row['entity'] for row in rows]
    check(len(entities)<=64 and all(map(valid_id,entities)) and len(set(entities))==len(entities),
          'Invalid proposal target IDs.')
    for row in rows:
        prior, revised = row['prior_transform'], row['proposed_transform']
        for value in (prior,revised):
            check(set(value)=={'position','rotation','scale'} and
                  all(isinstance(value[key],list) and len(value[key])==size and
                      all(number(x,-1e9,1e9) for x in value[key])
                      for key,size in (('position',3),('rotation',4),('scale',3))),
                  'Invalid proposed Transform.')
        check(prior['rotation']==revised['rotation'] and prior['scale']==revised['scale'],
              'Proposal can edit position only.')
    return rows


def transaction(proposal, rows, restore=False):
    revision = proposal['authored_world']['revision']+int(restore)
    request = proposal['restore_request_id' if restore else 'apply_request_id']
    # The native replay receipt must match both poses, including the exact
    # prior Transform used by compensation. The edit is published only once
    # after the complete atomic batch, which leaves each target at its final pose.
    phases = ('prior_transform',) if restore else ('prior_transform','proposed_transform')
    ops = [dict(op='component.set',id=row['entity'],type='Transform',value=row[key])
           for key in phases for row in rows]
    return dict(base_revision=revision,request_id=request,ops=ops)


def baseline_signature(report):
    identity = report['runtime_before']
    contacts = [(target['entity'],target['entity_reply']['world_matrix'],
                 [(row['sample'],row['world_point'],row['status'],row['reply']['hit'])
                  for row in contact_rows(target)])
                for target in report['targets']]
    return (identity['content_sha256'],contacts)


def same_proposal(old, regenerated, evidence):
    # The live replay has its own session ID and JSON-RPC envelopes.
    original = candidates(old)
    fresh = [row for row in regenerated if row['status']=='proposed']
    return (transaction(old,original)==transaction(old,fresh) and
            [row['world_shift_m'] for row in original]==[row['world_shift_m'] for row in fresh] and
            baseline_signature(old['baseline'])==baseline_signature(evidence))


def verify(client, proposal, targets, rows, revision):
    authored = Authored(client,revision)
    by_id = {row['entity']:row for row in rows}
    selected = [target for target in targets if target['entity'] in by_id]
    baseline = {target['entity']:target for target in proposal['baseline']['targets']}
    problems = []
    for row in rows:
        entity = authored.entity(row['entity'])
        if entity is None or entity['components']['Transform'] != row['proposed_transform']:
            problems.append(dict(entity=row['entity'],reason='authored_transform_differs'))
    with frozen_runtime(client,revision) as session:
        report = audit(client,selected,session,0)
    identity = report['runtime_before']
    check(identity['world_id']==proposal['authored_world']['world_id'] and
          identity['authored_revision']==revision and not identity['source_stale'],
          'Verification did not load the committed authored revision.')
    for target in report['targets']:
        entity = target['entity']
        shift = by_id[entity]['world_shift_m']
        for prior,after in zip(contact_rows(baseline[entity]),contact_rows(target),strict=True):
            x,y,z = prior['world_point']
            if (math.dist([x,y+shift,z],after['world_point'])>POINT_EPSILON or
                    after['status']!='supported' or not same_support(prior,after)):
                problems.append(dict(entity=entity,sample=after['sample']['name'],
                                     reason='remeasured_contact_differs'))
    return report, problems


def commit(client, params, replay=False):
    if not replay:
        preview = client.call('world.transact',params | dict(preview=True))
        check(not preview['committed'] and preview['revision']==params['base_revision']+1,
              'Unexpected transaction preview response.')
    receipt = client.call('world.transact',params)
    check(receipt['committed'] and receipt['revision']==params['base_revision']+1 and
          receipt['replayed']==replay, 'Unexpected transaction receipt.')
    return receipt


def restore(client, proposal, rows):
    base = proposal['authored_world']['revision']
    current = inspect(client)
    check(current['revision'] in (base+1,base+2),
          'Restore refused because the world advanced. Inspect current transforms before another edit.')
    params = transaction(proposal,rows,restore=True)
    if current['revision'] == base+1:
        commit(client,transaction(proposal,rows),replay=True)
    receipt = commit(client,params,replay=current['revision']==base+2)
    authored = Authored(client,receipt['revision'])
    check(all(authored.entity(row['entity'])['components']['Transform']==row['prior_transform']
              for row in rows), 'The restored poses could not be verified.')
    return receipt


def execute(client, mode, proposal, world, digest, locator):
    check(proposal['format']==FORMAT and proposal['world_locator']==locator and
          proposal['executable_sha256']==digest, 'Proposal belongs to another source path or executable.')
    base = proposal['authored_world']
    check(base['world_id']==world['world_id'] and type(base['revision']) is int and base['revision']>0,
          'Proposal belongs to another world or invalid revision.')
    check(all(proposal[key]==value for key,value in request_ids(proposal).items()),
          'Proposal fields no longer match the pinned transaction IDs.')
    limit = proposal['max_world_shift_m']
    check(number(limit,.001,.5), 'World shift limit must be .001–.5 meters.')
    targets = parse_plan(proposal['plan'])
    rows = candidates(proposal)
    if not rows:
        return dict(status='no_proposed_edits')
    if mode == 'rollback':
        return dict(status='restored',restore_receipt=restore(client,proposal,rows))

    revision = world['revision']
    check(revision in (base['revision'],base['revision']+1),
          'Apply refused because the authored revision changed. Generate a fresh proposal.')
    replay = revision != base['revision']
    if not replay:
        decisions, evidence = compute(client,world,targets,limit)
        check(evidence and same_proposal(proposal,decisions,evidence),
              'Rechecked evidence differs. Generate and review a fresh proposal.')
        proposal = proposal | dict(decisions=decisions,baseline=evidence)
    receipt = commit(client,transaction(proposal,rows),replay=replay)
    report = dict(status='committed',commit_receipt=receipt)
    try:
        observed, problems = verify(client,proposal,targets,rows,receipt['revision'])
        report.update(verification=observed,verification_problems=problems)
        if not problems:
            return report | dict(status='verified')
    except (ValueError, RpcError, TransportError, OSError, KeyError, TypeError) as error:
        report['verification_error'] = str(error)
    # Guard against overwriting a newer edit or an uncertain operation.
    try:
        restored = restore(client,proposal,rows)
        return report | dict(status='verification_failed_restored',restore_receipt=restored)
    except (ValueError, RpcError, TransportError, OSError, KeyError, TypeError) as error:
        return report | dict(status='verification_failed_restore_unconfirmed',restore_error=str(error))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('plan-flat-base','plan-near-base','review-near-base','propose','apply','rollback'))
    parser.add_argument('binary',type=Path)
    parser.add_argument('input',type=Path,help='Mesh witness inputs, an audit plan for propose, or a grounding proposal for apply or rollback')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--world',help='Existing world path in the native executable’s path syntax')
    source.add_argument('--project',help='Existing project manifest in the native executable’s path syntax')
    parser.add_argument('--max-shift-m',type=float,help='Proposal movement cap in meters, default .15, maximum .5')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--trace-directory',type=Path,help='Optional fresh directory for native wire receipts')
    args = parser.parse_args()
    limit = .15 if args.max_shift_m is None else args.max_shift_m
    if not number(limit,.001,.5) or (args.mode!='propose' and args.max_shift_m is not None):
        parser.error('--max-shift-m applies to propose and must be .001–.5 meters.')
    try:
        binary = args.binary.resolve()
        with binary.open('rb') as stream:
            digest = hashlib.file_digest(stream,'sha256').hexdigest()
        data = json.loads(args.input.read_text(encoding='utf-8'))
        source_path = args.world if args.world is not None else args.project
        locator = dict(world=args.world,project=args.project)
        if not Path(source_path).is_absolute() and not PureWindowsPath(source_path).is_absolute():
            locator['cwd'] = str(Path.cwd())
        with args.output.open('x',encoding='utf-8') as stream:
            with WorldClient.open(binary,args.world,project=args.project,
                                  trace_directory=args.trace_directory) as client:
                world = inspect(client)
                if args.mode in ('plan-flat-base', 'plan-near-base'):
                    report, _ = base_plan(client, world['revision'], data, near_base=args.mode == 'plan-near-base')
                elif args.mode == 'review-near-base':
                    report = review_near_base(client, world, data)
                    report.update(executable_sha256=digest, world_locator=locator)
                elif args.mode=='propose':
                    decisions,evidence = compute(client,world,parse_plan(data),limit)
                    report = dict(format=FORMAT,authored_world=world,world_locator=locator,
                                  executable_sha256=digest,plan=data,max_world_shift_m=limit,
                                  nonce=new_id(),decisions=decisions,baseline=evidence)
                    report.update(request_ids(report))
                else:
                    report = execute(client,args.mode,data,world,digest,locator)
                json.dump(report,stream,indent=2,allow_nan=False)
                stream.write('\n')
                stream.flush()
                check(client.call('session.close')['closed'], 'Native authoring owner did not close.')
    except (OSError,ValueError,RpcError,TransportError,KeyError,TypeError) as error:
        parser.exit(2,f'Ground placement failed: {error}\n')
    if report.get('status','').startswith('verification_failed'):
        parser.exit(2,f"Ground placement {report['status']}. See {args.output}.\n")


if __name__=='__main__':
    main()
