# SPDX-License-Identifier: Apache-2.0
"""Bounded static cooked triangle geometry for the offline room baker."""
from dataclasses import dataclass
import hashlib
import json
import math
import re
import struct

MAX_TRIANGLES = 16_384
MAX_PACKAGE_BYTES = 64 * 1024 * 1024
MAX_SELECTED_BYTES = 128 * 1024 * 1024
POSITION = struct.Struct('<3f')
INDEX = struct.Struct('<I')


def dot(a, b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def add(a, b, scale=1.):
    return tuple(x+scale*y for x,y in zip(a,b,strict=True))


def rotate(value, rotation):
    xyz, w = rotation[:3], rotation[3]
    doubled = tuple(2*x for x in cross(xyz, value))
    return add(add(value, doubled, w), cross(xyz, doubled))


def count(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('Invalid cooked mesh count or index')
    return value


def read_cooked(path, asset, budget):
    with path.open('rb') as handle:
        data = handle.read(min(MAX_PACKAGE_BYTES,budget)+1)
    versions = {b'POIMAM03':3,b'POIMAM05':5,b'POIMAM06':6}
    version = versions.get(data[:8])
    if not 16 <= len(data) <= min(MAX_PACKAGE_BYTES,budget) or version is None:
        raise ValueError('Expected a static cooked model v3, v5 or v6 within the room bake package budget')
    if hashlib.sha256(data).hexdigest() != asset:
        raise ValueError('Cooked mesh content hash differs from its authored asset ID')
    json_size, blob_size = struct.unpack_from('<II',data,8)
    if json_size > 8*1024*1024 or 16+json_size+blob_size != len(data):
        raise ValueError('Invalid cooked mesh package lengths')
    metadata = json.loads(data[16:16+json_size])
    if metadata['version'] != version or metadata.get('animated',False) is not False:
        raise ValueError('Room mesh bake requires a static cooked package')
    start = 16+json_size
    stop = start+count(metadata['geometry_bytes'],1,blob_size)
    if not isinstance(metadata['primitives'],list) or not 1 <= len(metadata['primitives']) <= 10000:
        raise ValueError('Invalid cooked primitive table')
    cursor = start
    rows = []
    for primitive in metadata['primitives']:
        vertices = count(primitive['vertices'],1,1_000_000)
        indices = count(primitive['indices'],3,3_000_000)
        if indices%3 or primitive.get('skinned',False):
            raise ValueError('Room mesh bake requires unweighted indexed triangles')
        index_start = cursor + vertices*(48+(16 if 'vertex_color' in primitive else 0))
        end = index_start+indices*4
        if end > stop:
            raise ValueError('Cooked mesh primitive exceeds its geometry section')
        rows.append((primitive,cursor,index_start,end))
        cursor = end
    if cursor != stop:
        raise ValueError('Cooked mesh geometry length does not match its primitive table')
    return data,rows


@dataclass(frozen=True)
class Triangle:
    first: tuple
    edge_u: tuple
    edge_v: tuple
    normal: tuple
    low: tuple
    high: tuple

    @classmethod
    def from_points(cls, first, second, third):
        edge_u,edge_v = add(second,first,-1),add(third,first,-1)
        face = cross(edge_u,edge_v)
        area = math.hypot(*face)
        if not area > 1e-12:
            raise ValueError('Degenerate cooked triangle after the entity transform')
        axes = list(zip(first,second,third,strict=True))
        return cls(first,edge_u,edge_v,tuple(x/area for x in face),
                   tuple(map(min,axes)),tuple(map(max,axes)))

    def hit(self, origin, direction, limit, two_sided):
        # Winding controls donor sidedness. Selected opaque triangles cast
        # a bake shadow on either side.
        p = cross(direction,self.edge_v)
        determinant = dot(self.edge_u,p)
        if abs(determinant) < 1e-12 or (determinant < 0 and not two_sided):
            return None
        offset = add(origin,self.first,-1)
        u = dot(offset,p)/determinant
        if u < 0 or u > 1:
            return None
        q = cross(offset,self.edge_u)
        v = dot(direction,q)/determinant
        if v < 0 or u+v > 1:
            return None
        distance = dot(self.edge_v,q)/determinant
        if not .0001 < distance < limit:
            return None
        normal = self.normal if determinant > 0 else tuple(-x for x in self.normal)
        return distance,normal

    def near(self, point, margin):
        # Closest point is on the face projection or one of its edges.
        offset = add(point,self.first,-1)
        height = dot(offset,self.normal)
        if abs(height)>margin:
            return False
        planar = add(offset,self.normal,-height)
        u = dot(cross(planar,self.edge_v),self.normal)
        v = dot(cross(self.edge_u,planar),self.normal)
        area = dot(cross(self.edge_u,self.edge_v),self.normal)
        if min(u,v) >= 0 and u+v <= area:
            return True
        for origin,edge in (((0.,0.,0.),self.edge_u),((0.,0.,0.),self.edge_v),
                            (self.edge_u,add(self.edge_v,self.edge_u,-1))):
            delta = add(planar,origin,-1)
            fraction = min(1.,max(0.,dot(delta,edge)/dot(edge,edge)))
            remainder = add(delta,edge,-fraction)
            if dot(remainder,remainder)+height*height <= margin*margin:
                return True
        return False


@dataclass(frozen=True)
class Tree:
    low: tuple
    high: tuple
    children: tuple
    triangles: tuple

    @classmethod
    def build(cls, triangles):
        low = tuple(min(t.low[i] for t in triangles) for i in range(3))
        high = tuple(max(t.high[i] for t in triangles) for i in range(3))
        if len(triangles)<=6:
            return cls(low,high,(),tuple(triangles))
        axis = max(range(3),key=lambda i:high[i]-low[i])
        ordered = sorted(triangles,key=lambda t:t.low[axis]+t.high[axis])
        middle = len(ordered)//2
        return cls(low,high,(cls.build(ordered[:middle]),cls.build(ordered[middle:])),())

    def intersects(self, origin, direction, limit):
        first,last = .0001,limit
        for location,slope,lo,hi in zip(origin,direction,self.low,self.high,strict=True):
            if abs(slope)<1e-12:
                if not lo<=location<=hi:
                    return False
                continue
            t0,t1 = sorted(((lo-location)/slope,(hi-location)/slope))
            first,last = max(first,t0),min(last,t1)
            if first>last:
                return False
        return True

    def hit(self, origin, direction, limit, two_sided):
        if not self.intersects(origin,direction,limit):
            return None
        closest = None
        for item in self.children or self.triangles:
            hit = item.hit(origin,direction,limit,two_sided)
            if hit is not None:
                closest = hit
                limit = hit[0]
        return closest

    def near(self, point, margin):
        return all(lo-margin<=x<=hi+margin for x,lo,hi in zip(point,self.low,self.high,strict=True)) and any(
            item.near(point,margin) for item in self.children or self.triangles)


@dataclass(frozen=True)
class Mesh:
    tree: Tree
    albedo: tuple
    emission: tuple
    double_sided: bool

    def hit(self, origin, direction, limit, *, occlusion=False):
        return self.tree.hit(origin,direction,limit,self.double_sided or occlusion)

    def contains(self, point, margin=0.):
        return self.tree.near(point,margin)


class CookedMeshes:
    def __init__(self, directory):
        self.directory = directory
        self.packages = {}
        self.remaining_bytes = MAX_SELECTED_BYTES
        self.remaining_triangles = MAX_TRIANGLES

    def load(self, components):
        binding = components['StaticMesh']
        unsupported = ('displacement','foliage_motion','lods','surface_layer')
        if (binding['visible'] is not True or any(key in binding for key in unsupported) or
                any(key in components for key in ('PbrTextures','SurfaceWetness','SkinnedMesh'))):
            raise ValueError('Choose a visible static mesh without texture overrides, deformation, wetness, or LOD bindings')
        asset = binding['asset']
        if not isinstance(asset,str) or not re.fullmatch('[0-9a-f]{64}',asset):
            raise ValueError('StaticMesh needs a content-addressed cooked asset ID')
        if asset not in self.packages:
            package = read_cooked(self.directory/(asset+'.pmodel'),asset,self.remaining_bytes)
            self.remaining_bytes -= len(package[0])
            self.packages[asset] = package
        data,rows = self.packages[asset]
        primitive,start,indices,end = rows[count(binding['primitive'],0,len(rows)-1)]
        if any(slot is not None for slot in primitive['textures']) or 'vertex_color' in primitive:
            raise ValueError('Room mesh bake requires an untextured primitive without vertex color')
        material = components.get('PbrMaterial',primitive['material'])
        if material.get('alpha_mode','opaque')!='opaque' or material.get('diffuse_transmission',0)!=0:
            raise ValueError('Room mesh bake requires an opaque material without diffuse transmission')
        triangle_count = (end-indices)//12
        if triangle_count > self.remaining_triangles:
            raise ValueError(f'Room mesh bake supports at most {MAX_TRIANGLES} selected triangles')
        self.remaining_triangles -= triangle_count
        transform = components['Transform']
        position,scale,rotation = (transform[key] for key in ('position','scale','rotation'))
        if (not all(math.isfinite(x) for x in (*position,*scale,*rotation)) or
                min(scale)<.01 or abs(math.hypot(*rotation)-1)>1e-5):
            raise ValueError('Room mesh needs finite position, unit rotation and positive scale of at least 0.01')
        vertices = {}
        def vertex(index):
            count(index,0,primitive['vertices']-1)
            if index not in vertices:
                local = POSITION.unpack_from(data,start+48*index)
                if not all(math.isfinite(x) and abs(x)<=1e9 for x in local):
                    raise ValueError('Invalid cooked triangle position')
                scaled = tuple(x*s for x,s in zip(local,scale,strict=True))
                vertices[index] = add(position,rotate(scaled,rotation))
            return vertices[index]

        triangles = []
        for at in range(indices,end,12):
            points = [vertex(INDEX.unpack_from(data,at+offset)[0]) for offset in (0,4,8)]
            triangles.append(Triangle.from_points(*points))
        factor = .96*(1-material.get('metallic',0))
        color = tuple(factor*x for x in material.get('base_color',(1.,1.,1.)))
        emission = tuple(material.get('emissive',(0.,0.,0.)))
        return Mesh(Tree.build(triangles),color,emission,material.get('double_sided',False))
