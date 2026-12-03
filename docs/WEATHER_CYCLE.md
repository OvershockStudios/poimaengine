# Weather and solar time package

`Poima.Weather` is an optional compiled C# package for a local weather forecast
and day/night cycle. It takes integer game time and authored settings. It returns
the sun direction, season, rain, cloud cover, wind, a wetness target and timed
lightning strikes. It can also measure accumulated rain across a fast-forward
interval by integrating the same rain rate used by the forecast.

From a Windows Creator installation, copy the supplied weather C# files as
described in [Use the optional AI and weather sources](CREATOR_GAMEPLAY.md#use-the-optional-ai-and-weather-sources).
From a source checkout, reference `packages/weather/Poima.Weather.csproj`.
The package targets .NET 10 and has no engine ABI or external dependency. A game can
use it from its compiled update, a headless replay or an editor preview. The game
owns the clock and applies the results to its scene, environment audio and water
simulation. Drive the visible sun with [solar lighting](#drive-the-sun-and-sky).
Route integrated rain and drying through native [surface wetness](SURFACE_WETNESS.md).
[Atmospheric sky](ATMOSPHERE_SKY.md) uses the same solar sample to render
scattering during daylight and twilight.

## Sample a day and its weather

Save the world time as an integer count of **game milliseconds**. The calendar
repeats after 365 days and accepts elapsed time through the final millisecond
of year index 9,999. Day of year starts at one. The package takes local solar
time, where 12:00 is solar noon. Clock acceleration belongs to the caller. For
example, compute elapsed world milliseconds from the gameplay tick and a fixed
integer ratio so pausing and replay retain the same time.

The solar model puts the northern spring equinox at noon on day 80 and uses
sinusoidal declination over the calendar year. `SolarClock.Sample` accepts
latitude from −90° through 90° and axial tilt from 0° through 90°. The supplied
default axial tilt is 23.44°. Southern seasons shift by half a year. The unit
vector points **toward** the sun in +Y-up world axes with north at −Z and east at
+X. Negate the vector if your light API takes the propagation direction.
Elevation and clockwise azimuth from north are in radians. At the zenith or
nadir, azimuth is defined as zero. [Solar geometry reference](https://pvpmc.sandia.gov/modeling-guide/1-weather-design-inputs/sun-position/basic-solar-position-models/)

```csharp
using Poima.Weather;

// Create the forecast once with authored settings and a world seed.
var schedule = new WeatherSchedule(seed: 42, slotSeconds: 3_600,
    transitionSeconds: 900, WeatherWeights.Temperate);

// Example state at 14:00 on day 80 of the first year.
long now = 79L * WeatherClock.MillisecondsPerDay + 14L * 3_600_000;
SolarSample sun = SolarClock.Sample(now, latitudeDegrees: 42);
WeatherSample forecast = schedule.Sample(now);
double rainRate = forecast.Conditions.RainMillimetersPerHour;
double rainDepth = schedule.RainDepthMillimeters(now - 10_000, now);
```

Each forecast slot lasts 60–86,400 game seconds. Relative integer mode weights
choose clear, overcast, rain or storm. A zero weight disables that mode.
`WeatherWeights.Temperate` assigns weights of 45, 30, 20 and 5 respectively.
The slot choice and per-mode variation come from the seed and slot index.
The previous slot's values blend into the current target over the first
`transitionSeconds` of each slot. Set that duration from zero through half the
slot length. The blend uses smoothstep, so nonzero transitions join with zero
slope at both ends. The first slot starts at its target.

Use `Conditions` for continuous values. `Kind` reports the current slot's
target mode while `PreviousKind` identifies the start of a transition. Rain
targets are 0 mm/h for clear and overcast, 4–10 mm/h for rain and 16–28 mm/h for
storm. Wind along +X and +Z is in metres per second. Cloud cover and wetness
targets are in [0, 1]. A game can use the wetness target as a material input and
the accumulated depth for its own saved surface or water state.

`RainDepthNanometers(quantumIndex)` integrates a complete game second and
rounds its result once to an integer nanometre. Index zero spans [0, 1000)
game milliseconds. The last complete index is 315,359,999,998. Feed the same
sequence of quanta at different clock speeds to preserve the same dose history.

## Commit horizontal wind

Declare `IWeatherWindGame` on the compiled module. In `Tick`, sample the
existing forecast using the game's saved weather clock and call the
environmental setter:

```csharp
WeatherConditions current = schedule.Sample(worldMilliseconds).Conditions;
context.SetWeatherWind(current.WindX, current.WindZ);
```

Each axis is finite in −100 to 100 m/s along world +X and +Z. Gameplay
can stage one sample per tick. The engine commits that sample at the
completed tick before integrating its [wind-driven particles](PARTICLES.md#carry-weather-wind-into-detached-particles).
The vector remains active until a new sample replaces it. A world
without a sample starts calm. Use the same forecast clock for wind and
wetness when a module provides both services.

For headless authoring and replay, call `runtime.weather.step` with the
ordinary step guards and `wind_m_s: [x, z]`. The first committed tick of
the batch receives the sample. The rest of that batch use the committed
value unless gameplay replaces it on a subsequent tick. Gameplay and the
caller cannot set the sample in the same tick. A rejected batch rolls back
the weather sample with the other simulation state.

`runtime.weather.inspect` takes the current session, tick and structure
revision. It reports `wind` as null before the first sample, or returns the
vector and `sample_tick`. The sample is included in durable saves and
continues in a fresh process. World-simulated billboard particles and [authored foliage](FOLIAGE_SCATTER.md#bend-with-committed-weather-wind)
can respond to the same wind sample.

The named gameplay feature `weather_wind_v1` uses a 608-byte service
prefix in epoch 7. Run `tests/particle_weather_wind.py` with a native
simulation build to verify burst and flow motion and cold continuation.
The fixture also accepts a compiled CoreCLR game, bridge and hostfxr or
a Native AOT descriptor. The [Windows publication trial](evidence/m2-windows-aot-weather-publication.json)
records the x64 DLL and descriptor hashes. A 0.0.523 host rejected the
descriptor before loading gameplay and continued ticking. Check the named
feature on the destination host before using this module. A [Windows headless execution trial](evidence/m2-windows-aot-weather-execution.json) loaded the same DLL on a 0.0.575 host, rejected a competing wind update and reproduced the final save after restoring in a fresh process.

A separate trial installed `poima.weather` with the 0.0.572 Linux package
tool and compiled those installed files into a Windows x64 Native AOT game.
The 0.0.575 Windows host loaded the game in the same project. All six ticks
committed the wind values reported by gameplay. The offline publish succeeded
after the retry added the pinned WindowsDesktop runtime package to the
memory-backed cache. An optional save probe stopped when the host rejected
the WSL UNC save root. [Installed-source execution evidence](evidence/m2-installed-weather-windows-aot.json)

## Author a seasonal climate

Give `SeasonalClimate` the local latitude and four sets of daily mean air and
wet-bulb temperatures in degrees Celsius. Each pair anchors the midpoint of
its local season. Samples interpolate smoothly between the four anchors and
across the year boundary. The southern calendar shifts by half a year.
An optional daily amplitude adds a cycle with its peak at 15:00 local solar
time and its minimum at 03:00. Input temperatures are finite and between
−120 and 100 °C. Wet-bulb temperature must be at or below air temperature.

```csharp
var climate = new SeasonalClimate(latitudeDegrees: 46,
    spring: new(12, 8), summer: new(24, 19),
    autumn: new(9, 6), winter: new(-6, -8),
    dailyAmplitudeCelsius: 3);
SeasonalClimateSample local = climate.Sample(now);

long completedQuantum = now / WeatherRainQuanta.MillisecondsPerQuantum - 1;
if (completedQuantum >= 0)
{
    PrecipitationPhaseDepth depth = climate.Partition(schedule, completedQuantum);
    // Feed depth.RainNanometers to rain and depth.SnowWaterEquivalentNanometers
    // to the game's snowfall accounting for this same quantum.
}
```

The default rain–snow transition spans −1 to 2 °C wet bulb. Authors can
configure both endpoints. These are local game inputs with a smooth mixed
phase, informed by research on how near-surface moisture changes the
transition. [Tamang et al., wet-bulb temperature and snowfall](https://arxiv.org/abs/1905.07776)

`Partition` samples the midpoint of a completed second. It splits the same
integer water depth returned by `RainDepthNanometers`, rounds the snow portion
once, and sends the remainder to rain. Zero input yields zero for both phases.
Save the climate settings and next unapplied quantum. During fast-forward,
process each complete quantum from the saved cursor through the new time.
This preserves the exact depth under different update cadences. Snow depth,
melting and crop or travel effects require their own state and response.

## Drive the sun and sky

Give the world an enabled [procedural sky](LIGHTING.md#procedural-sky) linked to
an enabled authored directional Light. Its lux, linear tint and sky disk
radiance set the brightest reference. The sky palette sets the gradient at
full brightness. Declare `ISolarLightingGame` on the compiled game module.
Discover the `solar_lighting` section with `world.describe` and look for
`solar_lighting_v1` with a 584-byte gameplay service prefix.

Call `SetSolarLighting` once in a gameplay update with the game time and a
direction toward the sun. The following sketch uses one shared forecast and
clock. Tune the elevation transitions and gains for the game's art direction.

```csharp
using System.Numerics;
using Poima;
using Poima.Weather;

static float Fade(float value, float from, float to)
{
    float t = Math.Clamp((value - from) / (to - from), 0f, 1f);
    return t * t * (3f - 2f * t);
}

// Within Tick, using the same now value as rain and lightning.
var solar = SolarClock.Sample(now, latitudeDegrees: 42);
float elevation = (float)(solar.ElevationRadians * (180 / Math.PI));
float cloud = (float)forecast.Sample(now).Conditions.CloudCover;
float daylight = Fade(elevation, -9f, 8f);
float direct = Fade(elevation, 0f, 10f) * (1f - .75f * cloud);
float skyGain = .04f + .96f * daylight * (1f - .25f * cloud);
var sunTint = Vector3.Lerp(new(1, .4f, .18f), Vector3.One, Fade(elevation, 0f, 24f));
var ambient = Vector3.Lerp(new(.004f, .007f, .02f), new(.05f, .07f, .1f), daylight);
var toward = solar.Direction;
context.SetSolarLighting((ulong)now, new Vector3d(toward.X, toward.Y, toward.Z),
    direct, sunTint, skyGain, ambient);
```

`sun_gain` scales directional lux and sky disk radiance. `sun_tint` multiplies
the directional light's linear RGB and applies to its disk. `sky_gain` scales
the gradient and its baked diffuse and specular environment light. The sky
textures are reused as the game advances, and visible screen-space reflection
hits retain their authored specular response. The ambient RGB replaces the
authored diffuse fill. Both gains and tint channels are in [0, 1], and ambient
channels are in [0, 1,000,000]. The direction is finite and within 0.000001 of
unit length. The engine normalizes it for resolved lighting. Set the sun gain
to zero when the sun should disappear. Its shadow slots remain allocated.

`runtime.lighting` and runtime captures expose the last accepted sample as
`solar_lighting` alongside the resolved light, effective disk and ambient
values. The returned gradient colors describe the authored palette. Apply
the reported gain to get its effective radiance. A new session starts with
the authored lighting, then applies samples on successful ticks. A failed
batch restores the previous sample. A tick with no sample keeps the current
one, and save/load restores it before the next update. Save the clock and
forecast inputs in gameplay state so future samples continue from the same time.

## Collect deterministic events

Each storm slot has one independently timed strike. Its time falls after the
slot's weather transition and before the final quarter. The event strength is
in [0.65, 1]. There is no event-location model in the package. The caller can
place the effect and play lightning and thunder using its own scene policy.

```csharp
long lastProcessed = now - 10_000;
Span<LightningStrike> strikes = stackalloc LightningStrike[WeatherSchedule.MaximumQuerySlots];
int count = schedule.CollectLightning(lastProcessed, now, strikes);
foreach (LightningStrike strike in strikes[..count])
    Console.WriteLine($"Storm {strike.SlotIndex} at {strike.WorldMilliseconds} ms");
lastProcessed = now;
```

Save `lastProcessed` alongside the world time and the schedule settings. The
query includes strikes in `(lastProcessed, now]` and emits them in chronological
order. Use −1 when querying from the epoch. Advance the saved cursor after
applying the returned events. A query that spans more than 64 slots or has a
short output buffer fails before copying any output. Split longer fast-forward
intervals, retaining adjacent boundaries. Rain integration accepts up to 64
touched slots per call and uses `[start, end)` intervals.

Weather modes and strike times depend on integer calculations. Solar direction,
wind and interpolation use floating-point mathematics and are compared with
tolerances across platforms. Keep schedule settings fixed across a save and
restore to preserve the forecast replay.

## Run the compiled checks

```sh
dotnet run --project tests/WeatherCycle/Poima.WeatherCycle.Tests.csproj
```

The checks cover year wrap, solar elevation and direction, both hemispheres
and polar day and night. They also confirm seeded weather choices, smooth
state, equivalent rainfall across partitioned intervals, lightning replay with
strict bounds, seasonal interpolation across both hemispheres, and exact
water-equivalent conservation through mixed rain and snow.

The [solar lighting fixture](../tests/solar_lighting_contract.py) loads the
same weather-driven game through CoreCLR or Native AOT. It checks the
direction, gains and ambient fill at each tick, then compares complete saves
after rollback and fresh-process continuation. The Windows Vulkan route also
checks the rendered sky from a relocated export. Run the script with `--help`
for artifact and capture options.
