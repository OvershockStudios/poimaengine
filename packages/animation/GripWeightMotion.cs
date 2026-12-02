// SPDX-License-Identifier: Apache-2.0
namespace Poima.Animation;

/// <summary>A normalized layer weight and its velocity per fixed tick.</summary>
public readonly record struct GripWeightSample(double Weight, double Velocity);

/// <summary>Bounded, interruptible weight motion for a dedicated static pose layer.</summary>
public readonly record struct GripWeightMotion(GripWeightSample Source, double Target, int DurationTicks)
{
    public GripWeightSample Sample(int elapsedTicks)
    {
        if (DurationTicks is < 1 or > 3600 ||
            elapsedTicks < 0 || elapsedTicks > DurationTicks ||
            !(Source.Weight is >= 0 and <= 1) || !(Target is >= 0 and <= 1) ||
            !(Source.Velocity is >= -3 and <= 3) ||
            (Source.Weight == 0 && Source.Velocity < 0) || (Source.Weight == 1 && Source.Velocity > 0))
            throw new ArgumentException("Invalid static grip weight motion.");

        if (elapsedTicks == 0)
            return Source;
        if (elapsedTicks == DurationTicks)
            return new(Target, 0);

        // Ramp the incoming velocity toward cruise, then ramp cruise to rest.
        // If the first ramp reverses direction, excursion before the turn is
        // at most |Source.Velocity| * entryTicks. Shorten the entry interval
        // if necessary so that excursion fits inside the available unit range.
        double exitTicks = Math.Min(2, DurationTicks / 4.0);
        double entryTicks = exitTicks;
        if (Source.Velocity != 0)
        {
            double room = Source.Velocity > 0 ? 1 - Source.Weight : Source.Weight;
            entryTicks = Math.Min(entryTicks, room / Math.Abs(Source.Velocity));
        }
        double cruise = (Target - Source.Weight - Source.Velocity * entryTicks / 2) /
            (DurationTicks - (entryTicks + exitTicks) / 2);

        if (elapsedTicks < entryTicks)
        {
            double velocity = Source.Velocity + (cruise - Source.Velocity) * (elapsedTicks / entryTicks);
            return new(Source.Weight + (Source.Velocity + velocity) / 2 * elapsedTicks, velocity);
        }

        double ticksLeft = DurationTicks - elapsedTicks;
        if (ticksLeft < exitTicks)
        {
            double velocity = cruise * (ticksLeft / exitTicks);
            return new(Target - velocity * ticksLeft / 2, velocity);
        }

        // Integrate backward from the exact target. The cruise and terminal
        // ramp move in one direction and do not add another extremum.
        return new(Target - cruise * (ticksLeft - exitTicks / 2), cruise);
    }
}
