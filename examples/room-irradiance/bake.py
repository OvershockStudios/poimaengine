#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bake static room irradiance and optional solar tracks into one guarded edit."""
import argparse
from dataclasses import dataclass
from itertools import combinations, product
import json
import math
from pathlib import Path
import struct
import sys
import uuid

# Embedded Windows Python leaves the sibling script directory off sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh_geometry import CookedMeshes, add, cross, dot, rotate
from texture_sampling import SurfaceMaterial

FACES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
DEFAULT_SAMPLES_PER_AXIS = 96
MAX_SAMPLES_PER_AXIS = 3072
EPSILON = .0001
MAX_DISTANCE = 100.


@dataclass(frozen=True)
class Box:
    center: tuple
    half: tuple
    rotation: tuple
    inverse_rotation: tuple
    albedo: tuple
    emission: tuple
    texture_material: SurfaceMaterial | None = None

    def contains(self, position, margin=0.):
        local = rotate(add(position, self.center, -1), self.inverse_rotation)
        return all(abs(x)<=bound+margin for x,bound in zip(local,self.half,strict=True))

    def material_at(self, hit):
        if self.texture_material is not None:
            return self.texture_material.sample(hit[2])
        return self.albedo,self.emission

    def hit(self, position, direction, limit, *, occlusion=False):
        start = rotate(add(position, self.center, -1), self.inverse_rotation)
        ray = rotate(direction, self.inverse_rotation)
        low, high, index, sign = EPSILON, limit, None, None
        for axis, (origin, slope, bound) in enumerate(zip(start, ray, self.half, strict=True)):
            if abs(slope) < 1e-12:
                if abs(origin) > bound:
                    return None
                continue
            a, b = sorted(((-bound-origin)/slope, (bound-origin)/slope))
            if a > low:
                low, index, sign = a, axis, -1. if slope>0 else 1.
            high = min(high, b)
            if high <= low:
                return None
        if index is None:
            return None
        normal = tuple(sign if i==index else 0. for i in range(3))
        world_normal = rotate(normal, self.rotation)
        if self.texture_material is None:
            return low,world_normal
        point = add(start,ray,low)
        uv = tuple(.5+point[i]/(2*self.half[i]) for i in ((index+1)%3,(index+2)%3))
        return low,world_normal,uv


def static_components(entities, identifier):
    entity = entities[identifier]
    components=entity['components']
    moved_by_runtime=('AnimationRig','RigNode','PhysicalRig','CharacterController')
    collider_motion=components.get('BoxCollider', {}).get('motion', 'static')
    if entity['parent'] is not None or collider_motion!='static' or any(key in components for key in moved_by_runtime):
        raise ValueError(f'{identifier} must be an unparented static entity')
    return components


def box_from(entities, identifier, models=None, film=None):
    components = static_components(entities, identifier)
    transform = components['Transform']
    mesh = components['MeshRenderer']
    material = components.get('PbrMaterial', {})
    if mesh['primitive'] != 'box' or not mesh['visible'] or material.get('alpha_mode','opaque') != 'opaque':
        raise ValueError(f'{identifier} must be a visible opaque box')
    rotation = tuple(transform['rotation'])
    if abs(math.hypot(*rotation)-1)>1e-5 or min(transform['scale'])<.01:
        raise ValueError(f'{identifier} has invalid rotation or scale')
    wetness = components.get('SurfaceWetness')
    if film is not None and wetness is None:
        raise ValueError(f'{identifier} has no authored surface wetness')
    textured = 'PbrTextures' in components
    if textured and wetness is not None and film is None:
        raise ValueError(f'{identifier} needs --box-wetness ENTITY FRACTION for a textured wetness receiver')
    wet_scale = 1. if film is None else 1.-film*wetness['darkening']
    base = tuple(c*wet_scale for c in material.get('base_color',mesh['albedo']))
    metallic = material.get('metallic',0)
    transmission = material.get('diffuse_transmission',0)
    texture_material = None
    if textured:
        if models is None or transmission:
            raise ValueError(f'{identifier} needs cooked box texture assets and zero diffuse transmission')
        # Native procedural boxes have one authored UV0 chart per face.
        primitive = dict(textures=[None]*5,has_uv=True)
        texture_material = models.material_for(primitive,material | dict(base_color=base,metallic=metallic),
                                               components,())
    return Box(tuple(transform['position']), tuple(scale*.5 for scale in transform['scale']), rotation,
               (-rotation[0],-rotation[1],-rotation[2],rotation[3]),
               tuple(.96*(1-metallic)*(1-transmission)*channel for channel in base),
               tuple(material.get('emissive',(0,0,0))),texture_material)


@dataclass(frozen=True)
class LocalLight:
    position: tuple
    color: tuple
    intensity: float
    reach: float
    enabled: bool
    # Spot cone stores forward, outer cosine, and the cosine interval.
    cone: tuple | None = None


def light_from(entities, identifier, kind):
    components = static_components(entities, identifier)
    light = components['Light']
    if light['kind'] != kind:
        raise ValueError(f'{identifier} must be a {kind} light')
    transform = components['Transform']
    cone = None
    if kind == 'spot':
        rotation = tuple(transform['rotation'])
        if abs(math.hypot(*rotation)-1) > 1e-5:
            raise ValueError(f'{identifier} has invalid spotlight rotation')
        direction = rotate((0.,0.,-1.),rotation)
        length = math.hypot(*direction)
        forward = tuple(x/length for x in direction)
        inner, outer = light.get('inner_angle',0.), light.get('outer_angle',45.)
        if not 0 <= inner < outer <= 90:
            raise ValueError(f'{identifier} needs 0 <= inner_angle < outer_angle <= 90')
        outer_cos = math.cos(math.radians(outer))
        cone = (forward, outer_cos, max(math.cos(math.radians(inner))-outer_cos,1e-7))
    return LocalLight(tuple(transform['position']),tuple(light['color']),light['intensity'],
                      light.get('range',0),light['enabled'],cone)


def incoming(origin, direction, geometry, lights, toward_sun=None):
    closest, surface, nearest = MAX_DISTANCE, None, None
    for box in geometry:
        hit = box.hit(origin, direction, closest)
        if hit:
            closest = hit[0]
            surface, nearest = box, hit
    if surface is None:
        return (0,0,0)
    normal = nearest[1]
    position = add(origin, direction, closest)
    offset = add(position, normal, EPSILON*2)
    albedo, radiance = surface.material_at(nearest)
    if toward_sun is not None:
        weight = dot(toward_sun, normal) / math.pi
        if toward_sun[1] <= 0 or weight <= 0 or not any(albedo):
            return (0., 0., 0.)
        if any(box.contains(offset) or box.hit(offset, toward_sun, MAX_DISTANCE, occlusion=True)
               for box in geometry):
            return (0., 0., 0.)
        return tuple(channel*weight for channel in albedo)
    if not any(albedo):
        return radiance
    for light in lights:
        if not light.enabled or light.intensity==0:
            continue
        delta = add(light.position, position, -1)
        distance = math.hypot(*delta)
        if distance <= EPSILON:
            continue
        to_light = tuple(x/distance for x in delta)
        cosine = dot(to_light, normal)
        reach = light.reach
        if cosine<=0 or (reach and distance>=reach):
            continue
        angular = 1.
        if light.cone is not None:
            forward, outer_cos, interval = light.cone
            fraction = min(1., max(0., (-dot(to_light,forward)-outer_cos)/interval))
            if fraction == 0:
                continue
            angular = fraction*fraction
        shadow_ray = add(light.position, offset, -1)
        length = math.hypot(*shadow_ray)
        if length>EPSILON:
            ray=tuple(x/length for x in shadow_ray)
            if any(box.contains(offset) or box.hit(offset, ray, length-EPSILON, occlusion=True) for box in geometry):
                continue
        falloff = 1-(distance/reach)**4 if reach else 1
        weight = cosine*falloff*light.intensity/(math.pi*max(distance*distance,.0001))
        radiance = tuple(r+a*c*weight*angular for r,a,c in zip(radiance,albedo,light.color,strict=True))
    return radiance


def scene_inputs(world, geometry_ids, light_ids, spot_ids, samples_per_axis, *, mesh_ids=(), occluder_ids=(), assets=None, box_films=None):
    if (type(samples_per_axis) is not int or
            not DEFAULT_SAMPLES_PER_AXIS <= samples_per_axis <= MAX_SAMPLES_PER_AXIS):
        raise ValueError(f'Samples per axis must be an integer in [{DEFAULT_SAMPLES_PER_AXIS}, {MAX_SAMPLES_PER_AXIS}]')
    sources = [(key,'point') for key in light_ids]+[(key,'spot') for key in spot_ids]
    meshes = [(key,False) for key in mesh_ids]+[(key,True) for key in occluder_ids]
    shapes = (*geometry_ids,*(key for key,_ in meshes))
    if not (0<len(shapes)<=128 and len(sources)<=16 and len(set(shapes))==len(shapes) and
            len({key for key,_ in sources})==len(sources)):
        raise ValueError('Choose one to 128 unique boxes or meshes and up to 16 unique point or spot lights')
    entities = world['entities']
    films = {} if box_films is None else box_films
    if not films.keys() <= set(geometry_ids):
        raise ValueError('--box-wetness must name a selected --box')
    models = CookedMeshes(assets) if assets is not None else None
    geometry = [box_from(entities,key,models,films.get(key)) for key in geometry_ids]
    if meshes:
        if models is None:
            raise ValueError('Cooked mesh bake needs the world asset store')
        for key,is_blocker in meshes:
            try:
                geometry.append(models.load(static_components(entities,key),occluder_only=is_blocker))
            except (OSError,ValueError,KeyError,TypeError,RecursionError) as error:
                raise ValueError(f'Mesh {key}: {error}') from error
    return geometry,[light_from(entities,key,kind) for key,kind in sources]


def validate_probe(probe, minimum, maximum, geometry):
    if not all(math.isfinite(x) and lo < x < hi for lo,x,hi in zip(minimum,probe,maximum,strict=True)):
        raise ValueError('The probe must lie strictly inside its room')
    if any(box.contains(probe,EPSILON) for box in geometry):
        raise ValueError('The probe must be in free space')


def bake(world, geometry_ids, light_ids, probe, minimum, maximum, strength=1., fade=0., *,
         samples_per_axis=DEFAULT_SAMPLES_PER_AXIS, spot_ids=()):
    geometry, lights = scene_inputs(world, geometry_ids, light_ids, spot_ids, samples_per_axis)
    validate_probe(probe, minimum, maximum, geometry)
    return bake_volume(geometry, lights, probe, minimum, maximum, strength, fade, samples_per_axis)


def bake_volume(geometry, lights, probe, minimum, maximum, strength, fade, samples_per_axis,
                *, toward_sun=None):
    faces=[]
    weight = math.pi / samples_per_axis
    for axis in FACES:
        tangent=cross(axis,(0,1,0) if axis[1]==0 else (1,0,0))
        bitangent=cross(axis,tangent)
        total=(0.,0.,0.)
        for i in range(samples_per_axis):
            u=(i+.5)/samples_per_axis
            angle=math.tau*i*((math.sqrt(5)-1)/2)
            direction=add(add(tuple(math.sqrt(1-u)*a for a in axis),tangent,math.sqrt(u)*math.cos(angle)),
                          bitangent,math.sqrt(u)*math.sin(angle))
            total=add(total,incoming(probe,direction,geometry,lights,toward_sun),weight)
        if any(c>64 for c in total):
            raise ValueError('Baked irradiance exceeds the supported 64-unit HDR range')
        faces.append(total)
    return dict(minimum_m=minimum, maximum_m=maximum, irradiance=faces, strength=strength, fade_m=fade)


def float32(value):
    return struct.unpack('f', struct.pack('f', value))[0]


def room_bounds(minimum, maximum):
    coordinates = (*minimum, *maximum)
    if not all(math.isfinite(value) and -100000 <= value <= 100000 for value in coordinates):
        raise ValueError('Room coordinates must be finite and within [-100000, 100000] meters')
    # Honor the same stored precision as the renderer, including when the
    # prior transaction wrote a decimal boundary back as a binary32 value.
    return struct.unpack('6f', struct.pack('6f', *coordinates))


def validate_zones(previous_rooms, planned, strength, fade):
    if not (0 <= strength <= 1 and 0 <= fade <= 32):
        raise ValueError('Strength and fade must be finite and within [0, 1] and [0, 32]')
    if len(set(planned)) != len(planned):
        raise ValueError('Each planned zone must have unique bounds')
    bounds = set(previous_rooms) | set(planned)
    if len(bounds) > 4:
        raise ValueError('The lighting environment supports at most four irradiance zones')
    for room in planned:
        if any(float32(high-low) < max(float32(.01), 2*float32(fade))
               for low,high in zip(room[:3],room[3:],strict=True)):
            raise ValueError('Each zone axis needs at least 0.01 m and space for both fade edges')
    for first, second in combinations(bounds, 2):
        if all(a_lo < b_hi and b_lo < a_hi for a_lo,a_hi,b_lo,b_hi in
               zip(first[:3], first[3:], second[:3], second[3:], strict=True)):
            raise ValueError('Irradiance zones must have disjoint interiors')


def place_probe(minimum, maximum, geometry):
    extents = tuple(hi-lo for lo,hi in zip(minimum,maximum,strict=True))
    center = tuple(lo + .5*extent for lo,extent in zip(minimum,extents,strict=True))
    fractions = (.125, .25, .5, .75, .875)
    margin = min(.02, .1*min(extents))
    choices = []
    for offset in product(fractions, repeat=3):
        point = tuple(lo + fraction*extent for lo,fraction,extent in zip(minimum,offset,extents,strict=True))
        # Reject points near a selected box face. The padding is applied
        # along box-local axes, including rotated geometry.
        if not any(box.contains(point, margin) for box in geometry):
            choices.append(point)
    if not choices:
        raise ValueError(f'No free probe candidate inside zone {minimum} to {maximum}; adjust bounds or use a manual probe')
    return min(choices, key=lambda point: (math.dist(point, center), point))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('world',type=Path)
    p.add_argument('--environment',required=True)
    p.add_argument('--box',action='append',default=[],help='static box entity ID')
    p.add_argument('--box-wetness',nargs=2,action='append',default=[],metavar=('ENTITY','FRACTION'),
                   help='normalized surface film for a selected box with SurfaceWetness')
    p.add_argument('--mesh',action='append',default=[],help='visible static opaque cooked primitive entity ID')
    p.add_argument('--mesh-occluder',action='append',default=[],help='opaque mesh entity ID used only to block bake rays')
    p.add_argument('--point',action='append',default=[],help='static point light entity ID')
    p.add_argument('--spot',action='append',default=[],help='static spot light entity ID')
    p.add_argument('--solar-id',action='append',default=[],help='stable room ID in placement order')
    p.add_argument('--solar-key',action='append',nargs=4,default=[],metavar=('MINUTE','SUN_X','SUN_Y','SUN_Z'),
                   help='minute of day and unit world direction toward the sun; supply two to eight in order')
    placement=p.add_mutually_exclusive_group(required=True)
    placement.add_argument('--probe',nargs=3,type=float)
    placement.add_argument('--zone',nargs=6,type=float,action='append',
                           metavar=('X_MIN','Y_MIN','Z_MIN','X_MAX','Y_MAX','Z_MAX'),
                           help='place one probe inside these bounds; repeat for disjoint zones')
    p.add_argument('--minimum',nargs=3,type=float)
    p.add_argument('--maximum',nargs=3,type=float)
    p.add_argument('--strength',type=float,default=1.)
    p.add_argument('--fade',type=float,default=0.)
    p.add_argument('--samples-per-axis', type=int, metavar='COUNT', default=DEFAULT_SAMPLES_PER_AXIS,
                   help=f'offline rays per face ({DEFAULT_SAMPLES_PER_AXIS}–{MAX_SAMPLES_PER_AXIS}, '
                        f'default {DEFAULT_SAMPLES_PER_AXIS})')
    p.add_argument('--report-probes',action='store_true', help='write selected bounds and probe positions to stderr')
    args=p.parse_args()
    if args.zone and (args.minimum is not None or args.maximum is not None):
        p.error('--zone supplies its own bounds')
    if args.probe and (args.minimum is None or args.maximum is None):
        p.error('--probe requires --minimum and --maximum')
    try:
        world=json.loads(args.world.read_text(encoding='utf-8'))
        owner=world['entities'][args.environment]['components']['LightingEnvironment']
        rooms={room_bounds(room['minimum_m'],room['maximum_m']):room
               for room in owner.get('irradiance_volumes',[])}
        zones=[(bounds[:3],bounds[3:]) for bounds in args.zone] if args.zone else [(args.minimum,args.maximum)]
        planned=[room_bounds(minimum,maximum) for minimum,maximum in zones]
        validate_zones(rooms, planned, args.strength, args.fade)
        solar_keys = []
        if args.solar_key or args.solar_id:
            sky = owner.get('sky')
            if not isinstance(sky, dict) or sky.get('enabled') is not True:
                raise ValueError('Solar bake needs an enabled sky linked to a directional Light')
            sun_id = sky.get('sun')
            sun_entity = world['entities'].get(sun_id) if isinstance(sun_id, str) else None
            sun = sun_entity.get('components', {}).get('Light') if sun_entity else None
            if not isinstance(sun, dict) or sun.get('kind') != 'directional' or sun.get('enabled') is not True:
                raise ValueError('Solar bake needs an enabled directional Light at the sky sun link')
            if len(args.solar_id) != len(zones) or not 2 <= len(args.solar_key) <= 8:
                raise ValueError('Solar bake needs one ID per room and two to eight keys')
            for room_id in args.solar_id:
                if len(room_id) != 32 or any(c not in '0123456789abcdef' for c in room_id):
                    raise ValueError('Solar room ID must use 32 lowercase hexadecimal digits')
            for minute, *direction in args.solar_key:
                minute = int(minute)
                direction = tuple(map(float, direction))
                if not 0 <= minute < 1440 or solar_keys and solar_keys[-1][0] >= minute:
                    raise ValueError('Solar bake key minutes must be strictly increasing in [0,1439]')
                if not math.isclose(math.hypot(*direction), 1., abs_tol=1e-6):
                    raise ValueError('Each solar bake key requires a unit direction toward the sun')
                solar_keys.append((minute, direction))
        films = {}
        for key,raw in args.box_wetness:
            film = float(raw)
            if key in films or not 0<=film<=1:
                raise ValueError('Each --box-wetness needs a unique entity and fraction in [0, 1]')
            films[key] = film
        geometry, lights = scene_inputs(world, args.box, args.point, args.spot, args.samples_per_axis,
            mesh_ids=args.mesh,occluder_ids=args.mesh_occluder,assets=Path(str(args.world)+'.assets'),box_films=films)
        placements=[]
        for index, (bounds, (minimum, maximum)) in enumerate(zip(planned,zones,strict=True)):
            probe = args.probe
            if probe is None:
                probe = place_probe(minimum, maximum, geometry)
            else:
                validate_probe(probe, minimum, maximum, geometry)
            previous = rooms.get(bounds, {}).get('solar')
            room = bake_volume(geometry,lights,probe,minimum,maximum,args.strength,args.fade,args.samples_per_axis)
            if solar_keys:
                room_id = args.solar_id[index]
                if previous and room_id != previous['id']:
                    raise ValueError('Solar rebake must keep the existing room ID')
                keys = []
                for minute, direction in solar_keys:
                    transfer = bake_volume(geometry, (), probe, minimum, maximum, 1., 0.,
                                           args.samples_per_axis, toward_sun=direction)
                    keys.append(dict(minute_of_day=minute, irradiance_per_lux=transfer['irradiance']))
                room['solar'] = dict(id=room_id, keys=keys)
            elif previous:
                room['solar'] = previous
            rooms[bounds] = room
            placements.append(dict(minimum_m=minimum,maximum_m=maximum,probe_m=probe))
        solar_ids = [room['solar']['id'] for room in rooms.values() if 'solar' in room]
        if len(solar_ids) != len(set(solar_ids)):
            raise ValueError('Solar irradiance room IDs must be unique')
    except (OSError, KeyError, ValueError) as error:
        p.error(str(error))
    owner['irradiance_volumes']=list(rooms.values())
    output=dict(jsonrpc='2.0',id=1,method='world.transact',params=dict(
        base_revision=world['revision'], request_id=uuid.uuid4().hex, ops=[dict(op='component.set',id=args.environment,
        type='LightingEnvironment',value=owner)]))
    if args.report_probes:
        report=dict(base_revision=world['revision'],samples_per_axis=args.samples_per_axis,placements=placements)
        if films:
            report['box_wetness']=films
        print(json.dumps(report,allow_nan=False),file=sys.stderr)
    print(json.dumps(output, allow_nan=False))


if __name__=='__main__':
    main()
