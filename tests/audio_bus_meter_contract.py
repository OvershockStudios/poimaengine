#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check replay bus meters against independent native WAV captures.

Run the focused native test with Python 3.9+ and an audio-enabled build:

    python tests/audio_bus_meter_contract.py POIMA --output NEW_DIRECTORY

To pin legacy PCM, first run an audio-enabled pre-meter build with
`--control-only` and a fresh output directory, then append
`--baseline STOCK_OUTPUT/evidence.json` to the candidate run. Compare stock
and candidate on the same platform. Use `--windows-interop` when driving a
native Windows executable from WSL.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import wave

RATE = 48000
FRAMES_PER_TICK = 800
CATALOG = {'master': .5, 'unassigned': .5, 'effects': .25, 'muted': 0, 'overload': 1} | {
    f'unused{index}':1 for index in range(11)}
FIELDS = ('peak','rms','over_range_samples')
ZERO = dict(peak=0,rms=0,over_range_samples=0)
STOCK_WAVS = {'solo-positive', 'solo-negative', 'solo-effects', 'solo-unassigned',
              'solo-muted', 'solo-overload', 'empty', 'default', 'prefix-reference',
              'dry-impulse', 'wet-impulse', 'remote-dry', 'remote-wet'}


def sample_pairs(first, second):
    assert len(first) == len(second)
    return zip(first, second)


def uid(index):
    return f'{index:032x}'


def pose(position):
    return dict(position=position,rotation=[0,0,0,1],scale=[1,1,1])


def set_component(entity,kind,value):
    return dict(op='component.set',id=uid(entity),type=kind,value=value)


def create(entity,name):
    return dict(op='entity.create',id=uid(entity),name=name)


def play(entity,gain=1):
    return dict(op='play',emitter=uid(entity),gain=gain)


def statistics(samples):
    return dict(peak=max(map(abs,samples),default=0),
                rms=math.sqrt(math.fsum(x*x for x in samples)/len(samples)) if samples else 0,
                over_range_samples=sum(abs(x)>1 for x in samples))


def load_wave(path):
    data = path.read_bytes()
    assert data[:4]==b'RIFF' and data[8:12]==b'WAVE' and struct.unpack_from('<I',data,4)[0]+8==len(data)
    chunks = {}
    offset = 12
    while offset < len(data):
        name, length = struct.unpack_from('<4sI',data,offset)
        assert name not in chunks and offset+8+length<=len(data)
        chunks[name] = data[offset+8:offset+8+length]
        offset += 8+length+length%2
    assert struct.unpack_from('<HHIIHH',chunks[b'fmt ']) == (3,2,RATE,2*4*RATE,8,32)
    pcm = tuple(x[0] for x in struct.iter_unpack('<f',chunks[b'data']))
    assert len(pcm)%2==0 and all(map(math.isfinite,pcm))
    return pcm


def assert_stats(actual,expected):
    assert set(actual)==set(FIELDS),actual
    assert type(actual['over_range_samples']) is int
    assert actual['over_range_samples']==expected['over_range_samples'],(actual,expected)
    for key in ('peak','rms'):
        assert type(actual[key]) in (float,int) and math.isclose(actual[key],expected[key],rel_tol=1e-5,abs_tol=2e-7),(
            key,actual,expected)


class Fixture:
    def __init__(self, client, root, windows, new_id, error):
        self.client, self.root, self.windows = client,root,windows
        self.new_id, self.error_type = new_id,error
        self.revision = 0
        self.rows = {}
        self.pcm = {}
        self.receipts = {}

    def native(self,path):
        if self.windows:
            return subprocess.check_output(['wslpath','-w',str(path)],text=True).strip()
        return str(path)

    def edit(self,*ops):
        result = self.client.call('world.transact',dict(base_revision=self.revision,request_id=self.new_id(),ops=ops))
        assert result['committed'] and result['revision']==self.revision+1
        self.revision = result['revision']

    def import_wav(self,name,samples):
        file = self.root/(name+'.wav')
        with wave.open(str(file),'wb') as stream:
            stream.setparams((1,2,RATE,0,'NONE','not compressed'))
            stream.writeframes(struct.pack('<'+'h'*len(samples),*samples))
        return self.client.call('asset.audio.import',dict(source=self.native(file)))['asset']

    def author(self):
        def test_signal(frame):
            # An original periodic source with a quiet onset, a louder middle,
            # a descending amplitude ramp, and a short silent ending.
            block = frame//FRAMES_PER_TICK
            level = (.15,.5,.85,.65,.4,.18,0)[block]
            return round(26500*level*math.sin(2*math.pi*431*frame/RATE))
        samples = [test_signal(i) for i in range(7*FRAMES_PER_TICK)]
        positive = self.import_wav('positive',samples)
        negative = self.import_wav('negative',[-x for x in samples])
        impulse = self.import_wav('impulse',[29000])
        self.impulse = impulse
        operations = [create(1,'Listener'),set_component(1,'Transform',pose([0,1,0])),
                      dict(op='audio.buses.set',buses=CATALOG)]
        for index, asset, bus in (
            (10,positive,'master'),(11,negative,'master'),(12,negative,'unassigned'),
            (13,positive,'effects'),(14,positive,None),(15,positive,'muted'),
            (16,positive,'overload'),(17,impulse,'effects'),
        ):
            emitter = dict(asset=asset,gain=1,loop=False,enabled=True)
            if bus is not None:
                emitter['bus'] = bus
            operations.extend([create(index,f'Probe {index}'),set_component(index,'Transform',pose([0,1,-1])),
                               set_component(index,'AudioEmitter',emitter)])
        self.edit(*operations)

    def sequence(self,sounds,ticks=15):
        return [dict(ticks=2),dict(ticks=ticks-2,sounds=sounds)]

    def run(self,label,sounds,*,meter=None,ticks=15,retry=False,sequence=None):
        session = self.new_id()
        start = self.client.call('runtime.start',dict(session_id=session,revision=self.revision))
        assert start['tick']==0
        path = self.root/(label+'.wav')
        request = dict(session_id=session,request_id=self.new_id(),expected_tick=0,listener=uid(1),
                       sequence=self.sequence(sounds,ticks) if sequence is None else sequence,path=self.native(path))
        if meter is not None:
            request['meter_buses'] = meter
        result = self.client.call('runtime.audio.replay',request,timeout=90)
        assert result['success'] and result['tick']==ticks,result
        capture = result['capture']
        self.pcm[label] = pcm = load_wave(path)
        assert len(pcm)==ticks*FRAMES_PER_TICK*2
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert capture['sha256']==digest
        expected = statistics(pcm)
        assert result['stream']['frames']==capture['frames']==len(pcm)//2
        assert math.isclose(result['stream']['peak'],expected['peak'],abs_tol=2e-7)
        assert result['stream']['over_range_samples']==expected['over_range_samples']
        state = self.client.call('runtime.audio.voices',dict(session_id=session,tick=ticks))
        if retry:
            self.check_retry(request,result,path,digest,state)
        self.client.call('runtime.stop',dict(session_id=session))
        row = dict(request=request,result=result,wav_sha256=digest,oracle=expected,voices=state)
        self.rows[label] = row
        meters = result['stream'].get('meters')
        if meter:
            assert set(meters)=={'frames','master','unassigned','buses'} and meters['frames']==len(pcm)//2
            assert set(meters['buses'])==set(CATALOG)
            assert_stats(meters['master'],expected)
        else:
            assert meters is None
        return meters

    def check_retry(self,request,result,path,digest,state):
        replay = self.client.call('runtime.audio.replay',request)
        assert replay==result | dict(replayed=True)
        self.expect_error(-32010,request | dict(meter_buses=False))
        assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
        assert self.client.call('runtime.audio.voices',dict(session_id=request['session_id'],tick=result['tick']))==state
        self.receipts[path.stem] = replay

    def expect_error(self,code,request):
        try:
            self.client.call('runtime.audio.replay',request)
        except self.error_type as error:
            assert error.code==code,(error.code,code,error)
        else:
            raise AssertionError(f'Expected replay rejection {code}.')

    def parity(self,first,last):
        assert self.rows[first]['wav_sha256']==self.rows[last]['wav_sha256']
        a,b = (self.rows[tag] for tag in (first,last))
        assert {k:v for k,v in a['result']['stream'].items() if k not in ('meters','dsp_ms')} == {
            k:v for k,v in b['result']['stream'].items() if k not in ('meters','dsp_ms')}
        assert {k:v for k,v in a['voices'].items() if k!='session_id'} == {
            k:v for k,v in b['voices'].items() if k!='session_id'}

    @staticmethod
    def mixed_sounds():
        return [play(10),play(12),play(13,.5),play(14),play(15)]

    def known_sources(self):
        self.run('solo-positive',[play(10)])
        self.run('solo-negative',[play(12)])
        self.run('solo-effects',[play(13,.5)])
        self.run('solo-unassigned',[play(14)])
        self.run('solo-muted',[play(15)])
        self.run('solo-overload',[play(16,4) for _ in range(8)])
        self.run('empty',[])
        self.run('default',self.mixed_sounds())
        positive, negative, effects, unrouted = (self.pcm[label] for label in
            ('solo-positive','solo-negative','solo-effects','solo-unassigned'))
        assert max(abs(x+y) for x,y in sample_pairs(positive,negative))<2e-6
        assert max(abs(a-4*b) for a,b in sample_pairs(positive,effects))<2e-7
        assert max(abs(2*a-b) for a,b in sample_pairs(positive,unrouted))<2e-7
        assert self.rows['solo-overload']['oracle']['over_range_samples']>0
        assert self.rows['solo-muted']['oracle']==self.rows['empty']['oracle']==ZERO
        assert not any(positive[:2*2*FRAMES_PER_TICK])
        assert not any(positive[-2*FRAMES_PER_TICK:])
        assert max(map(abs,positive[2*4*FRAMES_PER_TICK:2*5*FRAMES_PER_TICK])) > .15

    def verify_tracks(self,meters,assigned,unassigned=ZERO):
        assert_stats(meters['unassigned'],unassigned)
        for bus,actual in meters['buses'].items():
            assert_stats(actual,assigned.get(bus,ZERO))

    def metering(self):
        stats = {label:row['oracle'] for label,row in self.rows.items()}
        sounds = self.mixed_sounds()
        self.run('explicit-false',sounds,meter=False)
        measured = self.run('opt-in',sounds,meter=True,retry=True)
        self.parity('default','explicit-false')
        self.parity('default','opt-in')
        self.verify_tracks(measured,{'master':stats['solo-positive'],'unassigned':stats['solo-negative'],
                                    'effects':stats['solo-effects']},stats['solo-unassigned'])
        empty = self.run('silence',[],meter=True)
        self.verify_tracks(empty,{})
        assert empty['master']==ZERO
        same = self.run('same-bus-cancellation',[play(10),play(11)],meter=True)
        residual = statistics([x+y for x,y in sample_pairs(self.pcm['solo-positive'],self.pcm['solo-negative'])])
        assert residual['peak']<2e-6
        self.verify_tracks(same,{'master':residual})
        assert_stats(same['master'],residual)
        cross = self.run('cross-bus-cancellation',[play(10),play(12)],meter=True)
        self.verify_tracks(cross,{'master':stats['solo-positive'],'unassigned':stats['solo-negative']})
        assert_stats(cross['master'],residual)
        loud = self.run('overload-metered',[play(16,4) for _ in range(8)],meter=True)
        self.parity('solo-overload','overload-metered')
        self.verify_tracks(loud,{'overload':stats['solo-overload']})
    def room_return(self,meter):
        self.run('dry-impulse',[play(17)],ticks=30)
        self.edit(create(30,'Listener reverb'),set_component(30,'AudioRoom',dict(half_extents=[3,3,3],
                  decay_seconds=.35,high_frequency_decay_seconds=.25,wet_gain=.8)))
        self.run('wet-impulse',[play(17)],ticks=30)
        if meter:
            reverb = self.run('wet-impulse-metered',[play(17)],meter=True,ticks=30)
            self.parity('wet-impulse','wet-impulse-metered')
            self.verify_tracks(reverb,{'effects':self.rows['dry-impulse']['oracle']})
        assert max(map(abs,self.pcm['wet-impulse'][2*8*FRAMES_PER_TICK:]))>1e-6
        assert max(map(abs,self.pcm['dry-impulse'][2*8*FRAMES_PER_TICK:]))<1e-7

    def remote_return(self,meter):
        # The straight path is blocked; an off-axis open portal admits both
        # the ordinary portal path and a separate source-room late return.
        room = dict(half_extents=[3,2,1.5],decay_seconds=1.4,
                    high_frequency_decay_seconds=.55,wet_gain=.8,portal_send=0)
        self.edit(dict(op='component.remove',id=uid(30),type='AudioRoom'),
            set_component(1,'Transform',pose([0,2.6,2])),
            create(40,'Open side doorway'),set_component(40,'Transform',pose([2.15,2.6,0])),
            set_component(40,'AudioPortal',dict(half_extents=[.45,.6],gain=.9)),
            create(41,'Blocking wall'),set_component(41,'Transform',pose([-3.1,2.7,0])),
            set_component(41,'BoxCollider',dict(half_extents=[4.6,4,.1],motion='static',
                          mass=1,friction=.5,restitution=0)),
            set_component(41,'AcousticMaterial',dict(absorption=[.5,.5,.5],transmission=[0,0,0],
                          scattering=.5,enabled=True)),
            create(42,'Sending room'),set_component(42,'Transform',pose([0,2.6,-2])),
            set_component(42,'AudioRoom',room),
            create(18,'Remote impulse'),set_component(18,'Transform',pose([0,2.6,-2])),
            set_component(18,'AudioEmitter',dict(asset=self.impulse,gain=1,loop=False,enabled=True,bus='effects')))
        self.run('remote-dry',[play(18)],ticks=45)
        self.edit(set_component(42,'AudioRoom',room | dict(portal_send=.9)))
        observation = self.client.call('world.audio.inspect',dict(revision=self.revision,listener=uid(1)))
        returns = [item for item in observation['room_returns'] if item['entity']==uid(42)]
        assert 'listener_room' not in observation and len(returns)==1
        assert returns[0]['portal_path']['visible_samples']>0
        self.run('remote-wet',[play(18)],ticks=45)
        if meter:
            wet = self.run('remote-wet-metered',[play(18)],meter=True,ticks=45)
            self.parity('remote-wet','remote-wet-metered')
            self.verify_tracks(wet,{'effects':self.rows['remote-dry']['oracle']})
        late = 2*10*FRAMES_PER_TICK
        assert max(map(abs,self.pcm['remote-wet'][late:]))>1e-7
        assert max(map(abs,self.pcm['remote-dry'][late:]))<1e-7

    def partial_progress(self,meter):
        first = dict(ticks=5,sounds=[play(10)])
        self.run('prefix-reference',[],ticks=5,sequence=[first])
        session = self.new_id()
        self.client.call('runtime.start',dict(session_id=session,revision=self.revision))
        path = self.root/'partial.wav'
        request = dict(session_id=session,request_id=self.new_id(),expected_tick=0,listener=uid(1),
                       path=self.native(path),sequence=[
                           first,dict(ticks=1,sounds=[dict(op='stop',voice=999)])])
        if meter:
            request['meter_buses'] = True
        result = self.client.call('runtime.audio.replay',request)
        assert not result['success'] and result['capture'] is None and result['tick']==5
        assert not path.exists()
        count = result['stream']['frames']
        assert 0<count<=5*FRAMES_PER_TICK
        prefix = statistics(self.pcm['prefix-reference'][:2*count])
        assert math.isclose(result['stream']['peak'],prefix['peak'],abs_tol=2e-7)
        assert result['stream']['over_range_samples']==prefix['over_range_samples']
        if meter:
            meters = result['stream']['meters']
            assert meters['frames']==count
            assert_stats(meters['master'],prefix)
            self.verify_tracks(meters,{'master':prefix})
        retry = self.client.call('runtime.audio.replay',request)
        assert retry==result | dict(replayed=True)
        assert self.client.call('runtime.inspect',dict(session_id=session))['tick']==5
        assert not path.exists()
        self.client.call('runtime.stop',dict(session_id=session))
        self.rows['partial'] = dict(request=request,result=result,oracle=prefix)
        self.receipts['partial'] = retry

    def invalid(self):
        session = self.new_id()
        self.client.call('runtime.start',dict(session_id=session,revision=self.revision))
        path = self.root/'rejected.wav'
        params = dict(session_id=session,request_id=self.new_id(),expected_tick=0,listener=uid(1),
                      sequence=self.sequence([]),path=self.native(path))
        for value in (None,0,1,'true',[],{}):
            self.expect_error(-32602,params | dict(meter_buses=value))
        for sequence in ([dict(ticks=601)], [dict(ticks=600)]*6+[dict(ticks=1)],
                         [dict(ticks=1)]*257):
            self.expect_error(-32602,params | dict(meter_buses=True,sequence=sequence))
        self.expect_error(-32009,params | dict(meter_buses=True,expected_tick=1))
        assert not path.exists() and self.client.call('runtime.inspect',dict(session_id=session))['tick']==0
        self.client.call('runtime.stop',dict(session_id=session))


def run(args, root, WorldClient, new_id, RpcError):
    binary = args.binary.resolve()
    world = root/'world.json'
    native_world = subprocess.check_output(['wslpath','-w',str(world)],text=True).strip() if args.windows_interop else str(world)
    with WorldClient.open(binary,native_world,trace_directory=root/'wire') as client:
        fixture = Fixture(client,root,args.windows_interop,new_id,RpcError)
        fixture.author()
        fixture.known_sources()
        if not args.control_only:
            fixture.metering()
            fixture.invalid()
        fixture.partial_progress(not args.control_only)
        fixture.room_return(not args.control_only)
        fixture.remote_return(not args.control_only)
        assert client.call('session.close')['closed']
    owner = dict(closed=client.closed, exit=client.transport.returncode,
                 cleanup_error=str(client.cleanup_error) if client.cleanup_error else None)
    assert owner == dict(closed=True, exit=0, cleanup_error=None), owner
    digest = hashlib.sha256()
    with binary.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    executable = digest.hexdigest()
    baseline = None
    if args.baseline is not None:
        original = json.loads(args.baseline.read_bytes())
        assert original['control_only'] is True, 'Expected the stock control evidence.'
        digests = {name:row['wav_sha256'] for name,row in original['rows'].items() if 'wav_sha256' in row}
        assert set(digests)==STOCK_WAVS, 'Stock evidence lacks the complete WAV comparison set.'
        for name,digest in digests.items():
            observed = fixture.rows[name]['wav_sha256']
            assert observed==digest, f'{name}: stock WAV {digest}, candidate WAV {observed}'
        baseline = dict(binary_sha256=original['executable_sha256'],matching_wav_sha256=digests)
    (root/'evidence.json').write_text(json.dumps(dict(executable_sha256=executable,baseline=baseline,
       control_only=args.control_only,rows=fixture.rows,retries=fixture.receipts,owner=owner),indent=2,allow_nan=False)+'\n')
    if args.output:
        print(root)
    else:
        print(f'Audio bus meters matched {sum("wav_sha256" in row for row in fixture.rows.values())} native WAV captures.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, help='New directory for retained WAVs, wire traces and evidence')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--baseline', type=Path, help='Same-platform stock control evidence for exact WAV parity')
    parser.add_argument('--control-only', action='store_true', help='Validate isolated WAV witnesses using pre-meter builds')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    sys.path.insert(0, str(args.repo.resolve()/'tools/python'))
    from poima_client import RpcError, WorldClient, new_id
    if args.output:
        root = args.output.resolve()
        root.mkdir(parents=True)
        run(args, root, WorldClient, new_id, RpcError)
    else:
        with tempfile.TemporaryDirectory(prefix='poima-audio-bus-meter-') as root:
            run(args, Path(root), WorldClient, new_id, RpcError)


if __name__=='__main__':
    main()
