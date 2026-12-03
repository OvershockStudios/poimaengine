# SPDX-License-Identifier: Apache-2.0
"""Camera-independent UV0 sampling of cooked RGBA8 authoring textures."""
from dataclasses import dataclass
import math

SRGB = tuple(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
             for c in (i/255 for i in range(256)))
LINEAR = tuple(i/255 for i in range(256))
WRAP_MODES = (10497,33071,33648)  # Repeat, clamp, mirrored repeat.


def texel_index(index, size, wrap):
    if wrap == 33071:
        return min(size-1,max(index,0))
    if wrap == 10497:
        return index%size
    index %= 2*size
    return min(index,2*size-1-index)


@dataclass(frozen=True)
class Image:
    pixels: memoryview
    width: int
    height: int
    srgb: bool


def read_image(data, start, description):
    mips = description['mips']
    if (not isinstance(mips,list) or not 1<=len(mips)<=13 or type(description['srgb']) is not bool):
        raise ValueError('Invalid cooked bake image metadata')
    image = None
    old_width = old_height = 0
    for mip in mips:
        w,h,n = (mip[key] for key in ('width','height','bytes'))
        if (type(w) is not int or type(h) is not int or type(n) is not int or
                not 1<=w<=4096 or not 1<=h<=4096 or n!=4*w*h or start+n>len(data)):
            raise ValueError('Invalid cooked bake image RGBA8 payload')
        if old_width and ((old_width,old_height)==(1,1) or
                          (w,h)!=(max(1,old_width//2),max(1,old_height//2))):
            raise ValueError('Invalid cooked bake image mip dimensions')
        if image is None:
            image = Image(memoryview(data)[start:start+n],w,h,description['srgb'])
        old_width,old_height = w,h
        start += n
    if (old_width,old_height)!=(1,1):
        raise ValueError('Incomplete cooked bake image mip chain')
    return image,start


@dataclass(frozen=True)
class Texture:
    image: Image
    wrap_s: int
    wrap_t: int
    linear_filter: bool

    @classmethod
    def from_sampler(cls, image, sampler, *, srgb):
        s,t = (sampler.get(axis,10497) for axis in ('wrap_s','wrap_t'))
        mag = sampler.get('mag_filter',9729)
        if s not in WRAP_MODES or t not in WRAP_MODES or mag not in (9728,9729):
            raise ValueError('Unsupported room bake texture sampler')
        if image.srgb != srgb:
            raise ValueError('Cooked bake texture color space differs from its material slot')
        return cls(image,s,t,mag==9729)

    def sample(self, uv, channels=(0,1,2)):
        image = self.image
        lookup = SRGB if image.srgb else LINEAR
        width,height = image.width,image.height
        x,y = uv[0]*width,uv[1]*height
        def read(ix,iy):
            px = texel_index(ix,width,self.wrap_s)
            py = texel_index(iy,height,self.wrap_t)
            offset = 4*(py*width+px)
            return tuple(lookup[image.pixels[offset+c]] for c in channels)
        if not self.linear_filter:
            return read(math.floor(x),math.floor(y))
        x,y = x-.5,y-.5
        lo_x,lo_y = math.floor(x),math.floor(y)
        s,t = x-lo_x,y-lo_y
        a,b,c,d = (read(ix,iy) for ix,iy in ((lo_x,lo_y),(lo_x+1,lo_y),(lo_x,lo_y+1),(lo_x+1,lo_y+1)))
        return tuple((i+(j-i)*s)*(1-t)+(k+(l-k)*s)*t for i,j,k,l in zip(a,b,c,d,strict=True))


@dataclass(frozen=True)
class SurfaceMaterial:
    base: tuple
    emission: tuple
    metallic: float
    base_map: Texture | None = None
    emission_map: Texture | None = None
    metallic_map: Texture | None = None

    @property
    def textured(self):
        return any((self.base_map,self.emission_map,self.metallic_map))

    def sample(self, uv):
        base,emission,metallic = self.base,self.emission,self.metallic
        if self.base_map:
            base = tuple(a*b for a,b in zip(base,self.base_map.sample(uv),strict=True))
        if self.emission_map:
            emission = tuple(a*b for a,b in zip(emission,self.emission_map.sample(uv),strict=True))
        if self.metallic_map:
            metallic *= self.metallic_map.sample(uv,channels=(2,))[0]
        return tuple(.96*(1-metallic)*x for x in base),emission
