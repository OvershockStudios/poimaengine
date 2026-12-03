#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bake one static box room into a guarded LightingEnvironment edit."""
import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import uuid

FACES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
DEFAULT_SAMPLES_PER_AXIS = 96
MAX_SAMPLES_PER_AXIS = 3072
EPSILON = .0001
MAX_DISTANCE = 100.


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def add(a, b, scale=1.):
    return tuple(x+scale*y for x, y in zip(a, b, strict=True))


def rotate(value, rotation):
    xyz, w = rotation[:3], rotation[3]
    doubled = tuple(2*x for x in cross(xyz, value))
    return add(add(value, doubled, w), cross(xyz, doubled))


@dataclass(frozen=True)
class Box:
    center: tuple
    half: tuple
    rotation: tuple
    inverse_rotation: tuple
    albedo: tuple
    emission: tuple

    def contains(self, position, margin=0.):
        local = rotate(add(position, self.center, -1), self.inverse_rotation)
        return all(abs(x)<=bound+margin for x,bound in zip(local,self.half,strict=True))

    def hit(self, position, direction, limit):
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
        return low, rotate(normal, self.rotation)


def static_components(entities, identifier):
    entity = entities[identifier]
    components=entity['components']
    moved_by_runtime=('AnimationRig','RigNode','PhysicalRig','CharacterController')
    collider_motion=components.get('BoxCollider', {}).get('motion', 'static')
    if entity['parent'] is not None or collider_motion!='static' or any(key in components for key in moved_by_runtime):
        raise ValueError(f'{identifier} must be an unparented static entity')
    return components


def box_from(entities, identifier):
    components = static_components(entities, identifier)
    transform = components['Transform']
    mesh = components['MeshRenderer']
    material = components.get('PbrMaterial', {})
    if (mesh['primitive'] != 'box' or not mesh['visible'] or material.get('alpha_mode', 'opaque') != 'opaque' or
            'PbrTextures' in components):
        raise ValueError(f'{identifier} must be a visible opaque untextured box')
    rotation = tuple(transform['rotation'])
    if abs(math.hypot(*rotation)-1)>1e-5 or min(transform['scale'])<.01:
        raise ValueError(f'{identifier} has invalid rotation or scale')
    albedo = material.get('base_color', mesh['albedo'])
    metallic = material.get('metallic', 0)
    return Box(tuple(transform['position']), tuple(scale*.5 for scale in transform['scale']), rotation,
               (-rotation[0],-rotation[1],-rotation[2],rotation[3]),
               tuple(.96*(1-metallic)*(1-material.get('diffuse_transmission',0))*channel for channel in albedo),
               tuple(material.get('emissive',(0,0,0))))


def light_from(entities, identifier):
    components = static_components(entities, identifier)
    light = components['Light']
    if light['kind'] != 'point':
        raise ValueError(f'{identifier} must be a point light')
    return components['Transform']['position'], light


def incoming(origin, direction, geometry, lights):
    closest, surface, normal = MAX_DISTANCE, None, None
    for box in geometry:
        hit = box.hit(origin, direction, closest)
        if hit:
            closest, normal = hit
            surface = box
    if surface is None:
        return (0,0,0)
    position = add(origin, direction, closest)
    offset = add(position, normal, EPSILON*2)
    radiance = surface.emission
    for location, light in lights:
        if not light['enabled'] or light['intensity']==0:
            continue
        delta = add(location, position, -1)
        distance = math.hypot(*delta)
        if distance <= EPSILON:
            continue
        to_light = tuple(x/distance for x in delta)
        cosine = dot(to_light, normal)
        reach = light.get('range', 0)
        if cosine<=0 or (reach and distance>=reach):
            continue
        shadow_ray = add(location, offset, -1)
        length = math.hypot(*shadow_ray)
        if length>EPSILON:
            ray=tuple(x/length for x in shadow_ray)
            if any(box.contains(offset) or box.hit(offset, ray, length-EPSILON) for box in geometry):
                continue
        falloff = 1-(distance/reach)**4 if reach else 1
        weight = cosine*falloff*light['intensity']/(math.pi*max(distance*distance,.0001))
        radiance = tuple(r+a*c*weight for r,a,c in zip(radiance,surface.albedo,light['color'],strict=True))
    return radiance


def bake(world, geometry_ids, light_ids, probe, minimum, maximum, strength=1., fade=0., *,
         samples_per_axis=DEFAULT_SAMPLES_PER_AXIS):
    if (not isinstance(samples_per_axis, int) or
            not DEFAULT_SAMPLES_PER_AXIS <= samples_per_axis <= MAX_SAMPLES_PER_AXIS):
        raise ValueError(f'Samples per axis must be an integer in [{DEFAULT_SAMPLES_PER_AXIS}, {MAX_SAMPLES_PER_AXIS}]')
    if not (0<len(geometry_ids)<=128 and len(light_ids)<=16 and
            len(set(geometry_ids))==len(geometry_ids) and len(set(light_ids))==len(light_ids)):
        raise ValueError('Choose one to 128 unique boxes and up to 16 unique point lights')
    if not all(math.isfinite(x) and lo < x < hi for lo,x,hi in zip(minimum,probe,maximum,strict=True)):
        raise ValueError('The probe must lie strictly inside its room')
    geometry=[box_from(world['entities'], key) for key in geometry_ids]
    lights=[light_from(world['entities'], key) for key in light_ids]
    if any(box.contains(probe,EPSILON) for box in geometry):
        raise ValueError('The probe must be in free space')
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
            total=add(total,incoming(probe,direction,geometry,lights),weight)
        if any(c>64 for c in total):
            raise ValueError('Baked irradiance exceeds the supported 64-unit HDR range')
        faces.append(total)
    return dict(minimum_m=minimum, maximum_m=maximum, irradiance=faces, strength=strength, fade_m=fade)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('world',type=Path)
    p.add_argument('--environment',required=True)
    p.add_argument('--box',action='append',required=True)
    p.add_argument('--point',action='append',default=[])
    p.add_argument('--probe',nargs=3,type=float,required=True)
    p.add_argument('--minimum',nargs=3,type=float,required=True)
    p.add_argument('--maximum',nargs=3,type=float,required=True)
    p.add_argument('--strength',type=float,default=1.)
    p.add_argument('--fade',type=float,default=0.)
    p.add_argument('--samples-per-axis', type=int, metavar='COUNT', default=DEFAULT_SAMPLES_PER_AXIS,
                   help=f'offline rays per face ({DEFAULT_SAMPLES_PER_AXIS}–{MAX_SAMPLES_PER_AXIS}, '
                        f'default {DEFAULT_SAMPLES_PER_AXIS})')
    args=p.parse_args()
    if not DEFAULT_SAMPLES_PER_AXIS <= args.samples_per_axis <= MAX_SAMPLES_PER_AXIS:
        p.error(f'--samples-per-axis must be in [{DEFAULT_SAMPLES_PER_AXIS}, {MAX_SAMPLES_PER_AXIS}]')
    world=json.loads(args.world.read_text(encoding='utf-8'))
    room=bake(world,args.box,args.point,args.probe,args.minimum,args.maximum,args.strength,args.fade,
              samples_per_axis=args.samples_per_axis)
    owner=world['entities'][args.environment]['components']['LightingEnvironment']
    rooms=owner.get('irradiance_volumes',[])
    for index,previous in enumerate(rooms):
        if previous['minimum_m']==room['minimum_m'] and previous['maximum_m']==room['maximum_m']:
            rooms[index]=room
            break
    else:
        rooms.append(room)
    owner['irradiance_volumes']=rooms
    print(json.dumps(dict(jsonrpc='2.0',id=1,method='world.transact',params=dict(
        base_revision=world['revision'], request_id=uuid.uuid4().hex, ops=[dict(op='component.set',id=args.environment,
        type='LightingEnvironment',value=owner)])), allow_nan=False))

if __name__=='__main__':
    main()
