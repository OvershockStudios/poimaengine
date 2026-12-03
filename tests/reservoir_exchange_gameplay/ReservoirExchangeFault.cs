// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Verification;

public struct ReservoirExchangeFaultState
{
    public int Ticks, AllowCommit;
}

[GameModule("poima.verification.reservoir-exchange-fault")]
public sealed class ReservoirExchangeFault : Game<ReservoirExchangeFaultState>, IReservoirExchangeGame
{
    public override void Initialize(ref ReservoirExchangeFaultState state) => state = default;

    public override void Tick(ref ReservoirExchangeFaultState state, GameContext context)
    {
        ++state.Ticks;
        if (state.Ticks == 1)
        {
            var original = context.GetReservoirContents("cistern"u8);
            bool rejected = false;
            try
            {
                context.ExchangeReservoirWater("cistern"u8, "unknown"u8, .001);
            }
            catch (InvalidOperationException error) when (error.Message.Contains("Unknown water reservoir", StringComparison.Ordinal))
            {
                rejected = true;
            }
            if (!rejected || context.GetReservoirContents("cistern"u8) != original)
                throw new InvalidOperationException("Invalid reservoir exchange modified the donor.");
            if (context.ExchangeReservoirWater("cistern"u8, "vessel"u8, .004) != .004 ||
                context.GetReservoirContents("vessel"u8).VolumeM3 != .004)
                throw new InvalidOperationException("Expected native exchange before the failure tick.");
        }
        if (state.Ticks == 2 && state.AllowCommit == 0)
            throw new InvalidOperationException("Reservoir batch rollback witness.");
    }

    public override void Control(ref ReservoirExchangeFaultState state, ControlContext context)
    {
        switch (context.Action)
        {
            case "resume": state.AllowCommit = 1; break;
            case "save": context.TryRequestSave("reservoir-first-tick"); break;
            case "load": context.TryRequestLoad("reservoir-first-tick"); break;
            default: throw new InvalidOperationException("Unknown reservoir fixture control.");
        }
    }
}
