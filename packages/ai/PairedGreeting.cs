// SPDX-License-Identifier: Apache-2.0
namespace Poima.Ai;

/// <summary>Persistent progress for one authored NPC pair.</summary>
/// <param name="TicksRemaining">Fixed ticks until both actors resume their routines.</param>
/// <param name="AwaitingSeparation">Whether the pair must leave its proximity band before greeting again.</param>
public readonly record struct GreetingState(int TicksRemaining, bool AwaitingSeparation);

/// <summary>Fixed-tick, allocation-free policy for a short, mutual NPC acknowledgement.</summary>
public sealed class PairedGreeting
{
    private readonly double enterSquared;
    private readonly double exitSquared;
    private readonly int duration;

    public PairedGreeting(double enterMeters, double exitMeters, int durationTicks)
    {
        if (!(enterMeters > 0) || !double.IsFinite(enterMeters * enterMeters) ||
            enterMeters * enterMeters == 0)
            throw new ArgumentOutOfRangeException(nameof(enterMeters));
        if (!(exitMeters > enterMeters) || !double.IsFinite(exitMeters * exitMeters) ||
            exitMeters * exitMeters <= enterMeters * enterMeters)
            throw new ArgumentOutOfRangeException(nameof(exitMeters));
        if (durationTicks < 1)
            throw new ArgumentOutOfRangeException(nameof(durationTicks));
        enterSquared = enterMeters * enterMeters;
        exitSquared = exitMeters * exitMeters;
        duration = durationTicks;
    }

    /// <summary>
    /// Advance once per committed tick using both actors' committed positions.
    /// Eligibility is an authored rule for entering a greeting. Losing it does not cut short a greeting.
    /// </summary>
    public GreetingState Advance(GreetingState previous, double distanceSquared, bool eligible)
    {
        if (!(distanceSquared >= 0) || !double.IsFinite(distanceSquared))
            throw new ArgumentOutOfRangeException(nameof(distanceSquared));
        if (previous.TicksRemaining < 0 || previous.TicksRemaining > duration ||
            (previous.TicksRemaining != 0 && !previous.AwaitingSeparation))
            throw new ArgumentOutOfRangeException(nameof(previous));

        if (previous.TicksRemaining > 0)
            return previous with { TicksRemaining = previous.TicksRemaining - 1 };
        if (previous.AwaitingSeparation)
            return new(0, distanceSquared < exitSquared);
        return eligible && distanceSquared <= enterSquared ? new(duration, true) : default;
    }
}
