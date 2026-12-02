// SPDX-License-Identifier: Apache-2.0
using System.Buffers.Binary;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;
using Poima.ManagedBridge;

// Independent declarations exercise both actual bridge layouts. This probe
// uses a real collectible game module and no native simulation services.
[StructLayout(LayoutKind.Sequential)]
unsafe struct Call
{
    public uint Version,Operation;
    public ulong Handle;
    public byte* Text,State;
    public uint StateBytes,InputCount;
    public void* Services,Inputs;
    public ulong Tick;
    public byte* Output;
    public uint OutputCapacity,Reserved;
}

[StructLayout(LayoutKind.Sequential)]
struct TraceResult
{
    public uint Version,Bytes,Status,Reserved;
    public ulong Allocated;
}

[StructLayout(LayoutKind.Sequential)]
struct TraceCall
{
    public Call Call;
    public TraceResult Result;
}

static unsafe class Program
{
    static int unexpectedServices;
    static int checks;

    static void Check(bool condition,string message)
    {
        ++checks;
        if(!condition)throw new InvalidOperationException(message);
    }

    [UnmanagedCallersOnly(CallConvs=[typeof(CallConvCdecl)])]
    static int UnexpectedService()
    {
        ++unexpectedServices;
        return -1;
    }

    static (int Code,string Text,TraceResult Result) Invoke(uint operation,ulong handle=0,byte[]? state=null,
        string? request=null,bool trace=false,uint traceVersion=1,uint traceBytes=24,bool validServices=true)
    {
        byte[] text=Encoding.UTF8.GetBytes((request ?? "")+"\0");
        byte[] output=new byte[2048];
        nint* services=stackalloc nint[22];
        ((uint*)services)[0]=validServices ? 7u : 0u;
        ((uint*)services)[1]=176;
        services[1]=0;
        for(int i=2;i<22;++i)services[i]=(nint)(delegate* unmanaged[Cdecl]<int>)&UnexpectedService;
        fixed(byte* outputPtr=output,textPtr=text,statePtr=state)
        {
            TraceCall call=new()
            {
                Call=new() {Version=1,Operation=operation,Handle=handle,Text=textPtr,State=statePtr,
                    StateBytes=(uint)(state?.Length ?? 0),Services=services,Output=outputPtr,
                    OutputCapacity=(uint)output.Length},
                Result=new() {Version=traceVersion,Bytes=traceBytes}
            };
            int code=Entry.Invoke((nint)(&call),trace ? sizeof(TraceCall) : sizeof(Call));
            return (code,Encoding.UTF8.GetString(output,0,Array.IndexOf(output,(byte)0)),call.Result);
        }
    }

    static (ulong Handle,bool Trace,byte[] State) Load(string path,bool requestTrace)
    {
        string request=JsonSerializer.Serialize(new Dictionary<string,object>{
            ["assembly"]=path,["type"]="Poima.Qualification.MemoryProbe",["profile_callbacks"]=true});
        if(requestTrace)request=request[..^1]+",\"callback_trace_version\":1}";
        var load=Invoke(1,request:request);
        Check(load.Code==0,load.Text);
        using var manifest=JsonDocument.Parse(load.Text);
        var fields=manifest.RootElement;
        ulong handle=fields.GetProperty("handle").GetUInt64();
        Check(fields.GetProperty("callback_metrics_version").GetInt32()==1,"Aggregate metrics absent.");
        bool trace=fields.TryGetProperty("callback_trace_version",out var version);
        Check(!trace || version.GetInt32()==1,"Unexpected trace negotiation version.");
        byte[] state=new byte[fields.GetProperty("bytes").GetInt32()];
        Check(Invoke(2,handle,state).Code==0,"Initialize rejected.");
        return (handle,trace,state);
    }

    static (ulong Bytes,ulong Calls,ulong Threw) Aggregate(ulong handle)
    {
        var read=Invoke(7,handle);
        Check(read.Code==0,read.Text);
        using var metrics=JsonDocument.Parse(read.Text);
        var tick=metrics.RootElement.GetProperty("tick");
        return (ulong.Parse(tick.GetProperty("allocated_bytes").GetString()!),
            ulong.Parse(tick.GetProperty("calls").GetString()!),
            ulong.Parse(tick.GetProperty("threw").GetString()!));
    }

    static void Main(string[] args)
    {
        Check(args.Length==2 && args[1] is "current" or "aggregate-only","Expected fixture path and bridge mode.");
        Check(sizeof(Call)==80 && sizeof(TraceCall)==104 && sizeof(TraceResult)==24,"Bridge layout differs.");
        bool current=args[1]=="current";
        string path=Path.GetFullPath(args[0]);
        var legacy=Load(path,false);
        var candidate=Load(path,true);
        Check(!legacy.Trace && candidate.Trace==current,"Trace negotiation changed legacy compatibility.");

        var noSample=Invoke(9,legacy.Handle,legacy.State,trace:true);
        Check(noSample.Code==-1 && noSample.Result.Status==0,"Unnegotiated trace reached game.");
        Check(Aggregate(legacy.Handle).Calls==0,"Rejected trace increments attempts.");

        if(current)
        {
            string request=JsonSerializer.Serialize(new Dictionary<string,object>{
                ["assembly"]=path,["type"]="Poima.Qualification.MemoryProbe",["profile_callbacks"]=true});
            foreach(string invalid in new[]{"1.0","1e0","2","\"1\"","1,\"callback_trace_version\":1",
                "0,\"callback_trace_version\":1"})
            {
                var duplicate=Invoke(1,request:request[..^1]+",\"callback_trace_version\":"+invalid+"}");
                Check(duplicate.Code==-1 && duplicate.Text.Contains("callback_trace_version",StringComparison.Ordinal),
                    "Invalid or duplicate negotiation was accepted.");
            }
            var shortCall=Invoke(9,candidate.Handle,candidate.State);
            var legacyOpExtended=Invoke(3,candidate.Handle,candidate.State,trace:true);
            var wrongVersion=Invoke(9,candidate.Handle,candidate.State,trace:true,traceVersion:2);
            var wrongSize=Invoke(9,candidate.Handle,candidate.State,trace:true,traceBytes:16);
            var invalidServices=Invoke(9,candidate.Handle,candidate.State,trace:true,validServices:false);
            foreach(var rejected in new[]{shortCall,legacyOpExtended,wrongVersion,wrongSize,invalidServices})
                Check(rejected.Code==-1 && rejected.Result.Status==0,"Malformed trace reached game.");
            Check(Aggregate(candidate.Handle).Calls==0,"Invalid before-callback attempt changed counters.");
        }

        uint tick=candidate.Trace ? 9u : 3u;
        Check(Invoke(3,legacy.Handle,legacy.State).Code==0,"Old caller Tick rejected.");
        var returned=Invoke(tick,candidate.Handle,candidate.State,trace:candidate.Trace);
        var aggregate=Aggregate(candidate.Handle);
        Check(returned.Code==0 && returned.Text.Length==0 && candidate.State.SequenceEqual(legacy.State),
            "Successful trace changed authoritative callback state or error text.");
        Check(aggregate.Calls==1 && aggregate.Threw==0 && aggregate.Bytes>=8192,"Successful callback allocation absent.");
        Check(current ? returned.Result.Status==1 && returned.Result.Allocated==aggregate.Bytes : returned.Result.Status==0,
            "Successful sample differs from aggregate.");

        BinaryPrimitives.WriteInt32LittleEndian(candidate.State.AsSpan(4),1);
        var thrown=Invoke(tick,candidate.Handle,candidate.State,trace:candidate.Trace);
        var after=Aggregate(candidate.Handle);
        Check(thrown.Code==-1 && thrown.Text=="MemoryProbe intentional Tick failure." &&
            after.Calls==2 && after.Threw==1 && after.Bytes-aggregate.Bytes>=8192,
            "Throwing callback result/counters differ.");
        Check(current ? thrown.Result.Status==1 && thrown.Result.Allocated==after.Bytes-aggregate.Bytes : thrown.Result.Status==0,
            "Throwing sample differs from aggregate or error overwrote the trace.");
        Check(Invoke(4,legacy.Handle).Code==0 && Invoke(4,candidate.Handle).Code==0 && unexpectedServices==0,
            "Unexpected gameplay service use or release failure.");
        Console.WriteLine(JsonSerializer.Serialize(new {passed=true,checks,bridge=args[1],
            returnedBytes=aggregate.Bytes,thrownBytes=after.Bytes-aggregate.Bytes}));
    }
}
