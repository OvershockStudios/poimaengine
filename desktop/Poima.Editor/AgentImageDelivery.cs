// SPDX-License-Identifier: Apache-2.0
namespace Poima.Editor;

internal sealed class AgentImageDelivery
{
    private bool sendingImages;
    private string? deferredDisconnect;

    public bool NeedsRetry { get; private set; }

    public void Begin(bool includesImages) => sendingImages = includesImages;

    public bool DeferDisconnect(string message)
    {
        if (!sendingImages) return false;
        deferredDisconnect = message;
        return true;
    }

    public void DeliveryUncertain()
    {
        if (sendingImages) NeedsRetry = true;
    }

    public void SetRetry(bool retry) => NeedsRetry = retry;

    public string? End()
    {
        sendingImages = false;
        var message = deferredDisconnect;
        deferredDisconnect = null;
        return message;
    }
}
