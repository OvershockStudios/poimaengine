// SPDX-License-Identifier: Apache-2.0
using System.Globalization;
using System.Text.Json;
namespace Poima;

[Flags] internal enum GameplayRequiredFeatures : ulong { None=0,InertialAnimation=1,MaskedAnimation=2,CharacterInput=4,Navigation=8,HierarchicalInstances=16,PlayerPreferences=32,InputActions=64,HitRegions=128,TwoBoneIk=256,RootMotion=512,CameraLens=1024,CharacterStance=2048,TwoBoneIkOrientation=4096,GroundingControl=8192,AnimationRate=16384,CameraPose=32768,CapsuleCast=65536,PhysicalRig=131072,PhysicalRigDrive=262144,PhysicalRigAnimation=524288,PhysicalRecovery=1048576,ItemAttachment=2097152,ItemAttachmentContact=4194304,ItemAttachmentSurface=8388608,ItemAttachmentRecovery=16777216,ItemAttachmentRelease=33554432,ItemAttachmentPickup=67108864,ItemAttachmentAim=134217728,IkClearance=268435456,ItemPickupClearance=536870912,ItemPickupPose=1073741824,ItemPickupBlend=2147483648u,ItemPickupSteering=4294967296ul,ItemPickupHandFallback=8589934592ul,ParticleBurst=1ul<<34,SurfaceMark=1ul<<35,SurfaceMarkDirection=1ul<<36,SurfaceMarkTexture=1ul<<37,SurfaceMarkTimed=1ul<<38,SurfaceWetness=1ul<<39,SolarLighting=1ul<<40,ItemPickupOrientation=1ul<<41,ReservoirExchange=1ul<<42,WeatherWind=1ul<<43,WaterSample=1ul<<44 }
internal static unsafe class GameplayRequirements
{
    internal const string Baseline="{\"call_version\":1,\"call_bytes\":80,\"services_version\":7,\"services_bytes\":176,\"features\":[\"baseline_v7\"]}";
    internal const string Inertial="{\"call_version\":1,\"call_bytes\":80,\"services_version\":7,\"services_bytes\":192,\"features\":[\"animation_inertial_v1\",\"baseline_v7\"]}";
    internal const string Masked="{\"call_version\":1,\"call_bytes\":80,\"services_version\":7,\"services_bytes\":208,\"features\":[\"animation_inertial_v1\",\"animation_layers_v1\",\"baseline_v7\"]}";
    internal const string Character="{\"call_version\":1,\"call_bytes\":80,\"services_version\":7,\"services_bytes\":216,\"features\":[\"baseline_v7\",\"character_input_v1\"]}";
    internal const string InertialCharacter="{\"call_version\":1,\"call_bytes\":80,\"services_version\":7,\"services_bytes\":216,\"features\":[\"animation_inertial_v1\",\"baseline_v7\",\"character_input_v1\"]}";
    internal const string MaskedCharacter="{\"call_version\":1,\"call_bytes\":80,\"services_version\":7,\"services_bytes\":216,\"features\":[\"animation_inertial_v1\",\"animation_layers_v1\",\"baseline_v7\",\"character_input_v1\"]}";
    internal static string Json(bool inertial)=>inertial ? Inertial : Baseline;
    internal static GameplayRequiredFeatures Features(bool inertial)=>inertial ? GameplayRequiredFeatures.InertialAnimation : GameplayRequiredFeatures.None;
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked)=>masked ? GameplayRequiredFeatures.InertialAnimation|GameplayRequiredFeatures.MaskedAnimation : Features(inertial);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character)=>Features(inertial,masked)|(character ? GameplayRequiredFeatures.CharacterInput : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation)=>Features(inertial,masked,character)|(navigation ? GameplayRequiredFeatures.Navigation : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances)=>Features(inertial,masked,character,navigation)|(instances ? GameplayRequiredFeatures.HierarchicalInstances : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences)=>Features(inertial,masked,character,navigation,instances)|(preferences ? GameplayRequiredFeatures.PlayerPreferences : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions)=>Features(inertial,masked,character,navigation,instances,preferences)|(actions ? GameplayRequiredFeatures.InputActions : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions)=>Features(inertial,masked,character,navigation,instances,preferences,actions)|(regions ? GameplayRequiredFeatures.HitRegions : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions)|(ik ? GameplayRequiredFeatures.TwoBoneIk : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik)|(rootMotion ? GameplayRequiredFeatures.RootMotion : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion)|(cameraLens ? GameplayRequiredFeatures.CameraLens : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens)|(stance ? GameplayRequiredFeatures.CharacterStance : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance)|(ikOrientation ? GameplayRequiredFeatures.TwoBoneIkOrientation : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation)|(grounding ? GameplayRequiredFeatures.GroundingControl : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding)|(animationRate ? GameplayRequiredFeatures.AnimationRate : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate)|(cameraPose ? GameplayRequiredFeatures.CameraPose : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose)|(capsuleCast ? GameplayRequiredFeatures.CapsuleCast : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast)|(physicalRig ? GameplayRequiredFeatures.PhysicalRig : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig||physicalRigDrive)|(physicalRigDrive ? GameplayRequiredFeatures.PhysicalRigDrive : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive,bool physicalRigAnimation)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig,physicalRigDrive||physicalRigAnimation)|(physicalRigAnimation ? GameplayRequiredFeatures.PhysicalRigAnimation : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive,bool physicalRigAnimation,bool physicalRecovery)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig||physicalRecovery,physicalRigDrive,physicalRigAnimation)|(physicalRecovery ? GameplayRequiredFeatures.PhysicalRecovery : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive,bool physicalRigAnimation,bool physicalRecovery,bool itemAttachment)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig,physicalRigDrive,physicalRigAnimation,physicalRecovery)|(itemAttachment ? GameplayRequiredFeatures.ItemAttachment : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive,bool physicalRigAnimation,bool physicalRecovery,bool itemAttachment,bool attachmentContact)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig,physicalRigDrive,physicalRigAnimation,physicalRecovery,itemAttachment||attachmentContact)|(attachmentContact ? GameplayRequiredFeatures.ItemAttachmentContact : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive,bool physicalRigAnimation,bool physicalRecovery,bool itemAttachment,bool attachmentContact,bool attachmentSurface)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig,physicalRigDrive,physicalRigAnimation,physicalRecovery,itemAttachment,attachmentContact||attachmentSurface)|(attachmentSurface ? GameplayRequiredFeatures.ItemAttachmentSurface : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive,bool physicalRigAnimation,bool physicalRecovery,bool itemAttachment,bool attachmentContact,bool attachmentSurface,bool attachmentRecovery)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig,physicalRigDrive,physicalRigAnimation,physicalRecovery,itemAttachment,attachmentContact,attachmentSurface||attachmentRecovery)|(attachmentRecovery ? GameplayRequiredFeatures.ItemAttachmentRecovery : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive,bool physicalRigAnimation,bool physicalRecovery,bool itemAttachment,bool attachmentContact,bool attachmentSurface,bool attachmentRecovery,bool attachmentRelease)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig,physicalRigDrive,physicalRigAnimation,physicalRecovery,itemAttachment||attachmentRelease,attachmentContact,attachmentSurface,attachmentRecovery)|(attachmentRelease ? GameplayRequiredFeatures.ItemAttachmentRelease : GameplayRequiredFeatures.None);
    internal static GameplayRequiredFeatures Features(bool inertial,bool masked,bool character,bool navigation,bool instances,bool preferences,bool actions,bool regions,bool ik,bool rootMotion,bool cameraLens,bool stance,bool ikOrientation,bool grounding,bool animationRate,bool cameraPose,bool capsuleCast,bool physicalRig,bool physicalRigDrive,bool physicalRigAnimation,bool physicalRecovery,bool itemAttachment,bool attachmentContact,bool attachmentSurface,bool attachmentRecovery,bool attachmentRelease,bool attachmentPickup)=>Features(inertial,masked,character,navigation,instances,preferences,actions,regions,ik,rootMotion,cameraLens,stance,ikOrientation,grounding,animationRate,cameraPose,capsuleCast,physicalRig,physicalRigDrive,physicalRigAnimation,physicalRecovery,itemAttachment,attachmentContact,attachmentSurface,attachmentRecovery||attachmentPickup,attachmentRelease)|(attachmentPickup ? GameplayRequiredFeatures.ItemAttachmentPickup : GameplayRequiredFeatures.None);
    internal static string Json(GameplayRequiredFeatures features)
    {
        ValidateRequired(features);
        if((features & (GameplayRequiredFeatures.Navigation|GameplayRequiredFeatures.HierarchicalInstances|GameplayRequiredFeatures.PlayerPreferences|GameplayRequiredFeatures.InputActions|GameplayRequiredFeatures.HitRegions|GameplayRequiredFeatures.TwoBoneIk|GameplayRequiredFeatures.RootMotion|GameplayRequiredFeatures.CameraLens|GameplayRequiredFeatures.CharacterStance|GameplayRequiredFeatures.TwoBoneIkOrientation|GameplayRequiredFeatures.GroundingControl|GameplayRequiredFeatures.AnimationRate|GameplayRequiredFeatures.CameraPose|GameplayRequiredFeatures.CapsuleCast|GameplayRequiredFeatures.PhysicalRig|GameplayRequiredFeatures.PhysicalRigDrive|GameplayRequiredFeatures.PhysicalRigAnimation|GameplayRequiredFeatures.PhysicalRecovery|GameplayRequiredFeatures.ItemAttachment|GameplayRequiredFeatures.ParticleBurst|GameplayRequiredFeatures.SurfaceMark|GameplayRequiredFeatures.SurfaceMarkDirection|GameplayRequiredFeatures.SurfaceMarkTexture|GameplayRequiredFeatures.SurfaceMarkTimed|GameplayRequiredFeatures.SurfaceWetness|GameplayRequiredFeatures.SolarLighting|GameplayRequiredFeatures.ItemPickupOrientation|GameplayRequiredFeatures.ReservoirExchange|GameplayRequiredFeatures.WeatherWind|GameplayRequiredFeatures.WaterSample))!=0)
        {
            // Known names only; avoid reflection-based JSON serialization in AOT.
            var names=new List<string>();
            if((features & GameplayRequiredFeatures.AnimationRate)!=0)names.Add("animation_rate_v1");
            if((features & GameplayRequiredFeatures.GroundingControl)!=0)names.Add("animation_grounding_control_v1");
            if((features & GameplayRequiredFeatures.TwoBoneIkOrientation)!=0)names.Add("animation_ik_end_orientation_v1");
            if((features & GameplayRequiredFeatures.TwoBoneIk)!=0)names.Add("animation_ik_v1");
            if((features & GameplayRequiredFeatures.InertialAnimation)!=0)names.Add("animation_inertial_v1");
            if((features & GameplayRequiredFeatures.MaskedAnimation)!=0)names.Add("animation_layers_v1");
            if((features & GameplayRequiredFeatures.RootMotion)!=0)names.Add("animation_root_motion_v1");
            names.Add("baseline_v7");
            if((features & GameplayRequiredFeatures.CameraLens)!=0)names.Add("camera_lens_v1");
            if((features & GameplayRequiredFeatures.CameraPose)!=0)names.Add("camera_pose_v1");
            if((features & GameplayRequiredFeatures.CapsuleCast)!=0)names.Add("capsule_cast_v1");
            if((features & GameplayRequiredFeatures.IkClearance)!=0)names.Add("animation_ik_clearance_v1");
            if((features & GameplayRequiredFeatures.CharacterInput)!=0)names.Add("character_input_v1");
            if((features & GameplayRequiredFeatures.CharacterStance)!=0)names.Add("character_stance_v1");
            if((features & GameplayRequiredFeatures.HierarchicalInstances)!=0)names.Add("hierarchical_instances_v1");
            if((features & GameplayRequiredFeatures.HitRegions)!=0)names.Add("hit_regions_v1");
            if((features & GameplayRequiredFeatures.InputActions)!=0)names.Add("input_actions_v1");
            if((features & GameplayRequiredFeatures.ItemAttachmentAim)!=0)names.Add("item_attachment_aim_v1");
            if((features & GameplayRequiredFeatures.ItemAttachmentContact)!=0)names.Add("item_attachment_contact_v1");
            if((features & GameplayRequiredFeatures.ItemAttachmentPickup)!=0)names.Add("item_attachment_pickup_v1");
            if((features & GameplayRequiredFeatures.ItemPickupClearance)!=0)names.Add("item_attachment_pickup_clearance_v1");
            if((features & GameplayRequiredFeatures.ItemPickupOrientation)!=0)names.Add("item_attachment_pickup_orientation_v1");
            if((features & GameplayRequiredFeatures.ItemPickupHandFallback)!=0)names.Add("item_attachment_pickup_hand_fallback_v1");
            if((features & GameplayRequiredFeatures.ItemPickupPose)!=0)names.Add("item_attachment_pickup_pose_v1");
            if((features & GameplayRequiredFeatures.ItemPickupBlend)!=0)names.Add("item_attachment_pickup_blend_v1");
            if((features & GameplayRequiredFeatures.ItemPickupSteering)!=0)names.Add("item_attachment_pickup_steering_v1");
            if((features & GameplayRequiredFeatures.ItemAttachmentRecovery)!=0)names.Add("item_attachment_recovery_v1");
            if((features & GameplayRequiredFeatures.ItemAttachmentRelease)!=0)names.Add("item_attachment_release_v1");
            if((features & GameplayRequiredFeatures.ItemAttachmentSurface)!=0)names.Add("item_attachment_surface_v1");
            if((features & GameplayRequiredFeatures.ItemAttachment)!=0)names.Add("item_attachment_v1");
            if((features & GameplayRequiredFeatures.Navigation)!=0)names.Add("navigation_query_v1");
            if((features & GameplayRequiredFeatures.ParticleBurst)!=0)names.Add(ParticleBurstServiceAbi.Feature);
            if((features & GameplayRequiredFeatures.PhysicalRecovery)!=0)names.Add("physical_recovery_v1");
            if((features & GameplayRequiredFeatures.PhysicalRigAnimation)!=0)names.Add("physical_rig_animation_v1");
            if((features & GameplayRequiredFeatures.PhysicalRigDrive)!=0)names.Add("physical_rig_drive_v1");
            if((features & GameplayRequiredFeatures.PhysicalRig)!=0)names.Add("physical_rig_v1");
            if((features & GameplayRequiredFeatures.PlayerPreferences)!=0)names.Add("player_preferences_v1");
            if((features & GameplayRequiredFeatures.SurfaceMark)!=0)names.Add(SurfaceMarkServiceAbi.Feature);
            if((features & GameplayRequiredFeatures.SurfaceMarkDirection)!=0)names.Add(SurfaceMarkServiceAbi.DirectionFeature);
            if((features & GameplayRequiredFeatures.SurfaceMarkTexture)!=0)names.Add(SurfaceMarkServiceAbi.TextureFeature);
            if((features & GameplayRequiredFeatures.SurfaceMarkTimed)!=0)names.Add(SurfaceMarkServiceAbi.TimedFeature);
            if((features & GameplayRequiredFeatures.SurfaceWetness)!=0)names.Add(WetnessServiceAbi.Feature);
            if((features & GameplayRequiredFeatures.SolarLighting)!=0)names.Add(SolarLightingServiceAbi.Feature);
            if((features & GameplayRequiredFeatures.ReservoirExchange)!=0)names.Add(ReservoirExchangeServiceAbi.Feature);
            if((features & GameplayRequiredFeatures.WeatherWind)!=0)names.Add(WeatherWindServiceAbi.Feature);
            if((features & GameplayRequiredFeatures.WaterSample)!=0)names.Add(WaterSampleServiceAbi.Feature);
            string bytes=RequiredServiceBytes(features).ToString(CultureInfo.InvariantCulture);
            return "{\"call_version\":1,\"call_bytes\":80,\"services_version\":7,\"services_bytes\":"+bytes+",\"features\":["+string.Join(",",names.Select(name=>"\""+name+"\""))+"]}";
        }
        if((features & GameplayRequiredFeatures.CharacterInput)!=0)
            return (features & GameplayRequiredFeatures.MaskedAnimation)!=0 ? MaskedCharacter :
                (features & GameplayRequiredFeatures.InertialAnimation)!=0 ? InertialCharacter : Character;
        return (features & GameplayRequiredFeatures.MaskedAnimation)!=0 ? Masked : Json((features & GameplayRequiredFeatures.InertialAnimation)!=0);
    }
    private static void ValidateRequired(GameplayRequiredFeatures required)
    {
        if((required & ~(GameplayRequiredFeatures.InertialAnimation|GameplayRequiredFeatures.MaskedAnimation|GameplayRequiredFeatures.CharacterInput|GameplayRequiredFeatures.Navigation|GameplayRequiredFeatures.HierarchicalInstances|GameplayRequiredFeatures.PlayerPreferences|GameplayRequiredFeatures.InputActions|GameplayRequiredFeatures.HitRegions|GameplayRequiredFeatures.TwoBoneIk|GameplayRequiredFeatures.RootMotion|GameplayRequiredFeatures.CameraLens|GameplayRequiredFeatures.CharacterStance|GameplayRequiredFeatures.TwoBoneIkOrientation|GameplayRequiredFeatures.GroundingControl|GameplayRequiredFeatures.AnimationRate|GameplayRequiredFeatures.CameraPose|GameplayRequiredFeatures.CapsuleCast|GameplayRequiredFeatures.PhysicalRig|GameplayRequiredFeatures.PhysicalRigDrive|GameplayRequiredFeatures.PhysicalRigAnimation|GameplayRequiredFeatures.PhysicalRecovery|GameplayRequiredFeatures.ItemAttachment|GameplayRequiredFeatures.ItemAttachmentContact|GameplayRequiredFeatures.ItemAttachmentSurface|GameplayRequiredFeatures.ItemAttachmentRecovery|GameplayRequiredFeatures.ItemAttachmentRelease|GameplayRequiredFeatures.ItemAttachmentPickup|GameplayRequiredFeatures.ItemAttachmentAim|GameplayRequiredFeatures.IkClearance|GameplayRequiredFeatures.ItemPickupClearance|GameplayRequiredFeatures.ItemPickupPose|GameplayRequiredFeatures.ItemPickupBlend|GameplayRequiredFeatures.ItemPickupSteering|GameplayRequiredFeatures.ItemPickupHandFallback|GameplayRequiredFeatures.ParticleBurst|GameplayRequiredFeatures.SurfaceMark|GameplayRequiredFeatures.SurfaceMarkDirection|GameplayRequiredFeatures.SurfaceMarkTexture|GameplayRequiredFeatures.SurfaceMarkTimed|GameplayRequiredFeatures.SurfaceWetness|GameplayRequiredFeatures.SolarLighting|GameplayRequiredFeatures.ItemPickupOrientation|GameplayRequiredFeatures.ReservoirExchange|GameplayRequiredFeatures.WeatherWind|GameplayRequiredFeatures.WaterSample))!=0 ||
            ((required & GameplayRequiredFeatures.MaskedAnimation)!=0 && (required & GameplayRequiredFeatures.InertialAnimation)==0) ||
            ((required & GameplayRequiredFeatures.TwoBoneIkOrientation)!=0 && (required & GameplayRequiredFeatures.TwoBoneIk)==0) ||
            ((required & GameplayRequiredFeatures.GroundingControl)!=0 && (required & GameplayRequiredFeatures.TwoBoneIkOrientation)==0) ||
            ((required & GameplayRequiredFeatures.AnimationRate)!=0 && (required & GameplayRequiredFeatures.InertialAnimation)==0) ||
            ((required & GameplayRequiredFeatures.PhysicalRigDrive)!=0 && (required & GameplayRequiredFeatures.PhysicalRig)==0) ||
            ((required & GameplayRequiredFeatures.PhysicalRigAnimation)!=0 && (required & GameplayRequiredFeatures.PhysicalRigDrive)==0) ||
            ((required & GameplayRequiredFeatures.PhysicalRecovery)!=0 && (required & GameplayRequiredFeatures.PhysicalRig)==0) ||
            ((required & GameplayRequiredFeatures.ItemAttachmentContact)!=0 && (required & GameplayRequiredFeatures.ItemAttachment)==0) ||
            ((required & GameplayRequiredFeatures.ItemAttachmentSurface)!=0 && (required & GameplayRequiredFeatures.ItemAttachmentContact)==0) ||
            ((required & GameplayRequiredFeatures.ItemAttachmentRecovery)!=0 && (required & GameplayRequiredFeatures.ItemAttachmentSurface)==0) ||
            ((required & GameplayRequiredFeatures.ItemAttachmentRelease)!=0 && (required & GameplayRequiredFeatures.ItemAttachment)==0) ||
            ((required & GameplayRequiredFeatures.ItemAttachmentPickup)!=0 && (required & GameplayRequiredFeatures.ItemAttachmentRecovery)==0) ||
            ((required & GameplayRequiredFeatures.ItemPickupClearance)!=0 && (required & GameplayRequiredFeatures.ItemAttachmentPickup)==0) ||
            ((required & GameplayRequiredFeatures.ItemPickupPose)!=0 && (required & GameplayRequiredFeatures.ItemPickupClearance)==0) ||
            ((required & GameplayRequiredFeatures.ItemPickupBlend)!=0 && (required & GameplayRequiredFeatures.ItemPickupPose)==0) ||
            ((required & GameplayRequiredFeatures.ItemPickupOrientation)!=0 && (required & GameplayRequiredFeatures.ItemAttachmentPickup)==0) ||
            ((required & GameplayRequiredFeatures.ItemPickupHandFallback)!=0 && (required & GameplayRequiredFeatures.ItemPickupSteering)==0) ||
            ((required & GameplayRequiredFeatures.ItemPickupSteering)!=0 && (required & GameplayRequiredFeatures.ItemPickupBlend)==0) ||
            ((required & GameplayRequiredFeatures.ItemAttachmentAim)!=0 && (required & GameplayRequiredFeatures.ItemAttachment)==0) ||
            ((required & GameplayRequiredFeatures.IkClearance)!=0 &&
             (required & (GameplayRequiredFeatures.TwoBoneIk|GameplayRequiredFeatures.CapsuleCast))!=(GameplayRequiredFeatures.TwoBoneIk|GameplayRequiredFeatures.CapsuleCast)))
            throw new ArgumentException("Invalid gameplay required features.");
    }
    // Existing generated Bindings already carry Requirements. Reading this once
    // avoids adding a required member to their source-level contract.
    internal static GameplayRequiredFeatures DeclaredFeatures(string declaration)
    {
        using var document=JsonDocument.Parse(declaration);var value=document.RootElement;
        if(value.ValueKind!=JsonValueKind.Object)throw new ArgumentException("Generated gameplay requirements must be an object.");
        var keys=new HashSet<string>(StringComparer.Ordinal);
        foreach(var property in value.EnumerateObject())
            if(!keys.Add(property.Name) || property.Name is not ("call_version" or "call_bytes" or "services_version" or "services_bytes" or "features"))
                throw new ArgumentException("Invalid or duplicate generated gameplay requirement field.");
        if(keys.Count!=5 || Integer(value,"call_version")!=1 || Integer(value,"call_bytes")!=80 || Integer(value,"services_version")!=ServiceAbi.Epoch)
            throw new ArgumentException("Invalid generated gameplay requirement ABI.");
        if(!value.TryGetProperty("features",out var array) || array.ValueKind!=JsonValueKind.Array || array.GetArrayLength() is <1 or >64)
            throw new ArgumentException("Invalid generated gameplay required features.");
        var names=new HashSet<string>(StringComparer.Ordinal);GameplayRequiredFeatures result=GameplayRequiredFeatures.None;
        foreach(var feature in array.EnumerateArray())
        {
            if(feature.ValueKind!=JsonValueKind.String || !names.Add(feature.GetString()!))throw new ArgumentException("Invalid or duplicate generated gameplay required feature.");
            switch(feature.GetString())
            {
                case "baseline_v7":break;
                case "animation_inertial_v1":result|=GameplayRequiredFeatures.InertialAnimation;break;
                case "animation_layers_v1":result|=GameplayRequiredFeatures.MaskedAnimation;break;
                case "character_input_v1":result|=GameplayRequiredFeatures.CharacterInput;break;
                case "navigation_query_v1":result|=GameplayRequiredFeatures.Navigation;break;
                case "hierarchical_instances_v1":result|=GameplayRequiredFeatures.HierarchicalInstances;break;
                case "player_preferences_v1":result|=GameplayRequiredFeatures.PlayerPreferences;break;
                case "character_stance_v1":result|=GameplayRequiredFeatures.CharacterStance;break;
                case "camera_lens_v1":result|=GameplayRequiredFeatures.CameraLens;break;
                case "camera_pose_v1":result|=GameplayRequiredFeatures.CameraPose;break;
                case "capsule_cast_v1":result|=GameplayRequiredFeatures.CapsuleCast;break;
                case "animation_ik_clearance_v1":result|=GameplayRequiredFeatures.IkClearance;break;
                case "item_attachment_contact_v1":result|=GameplayRequiredFeatures.ItemAttachmentContact;break;
                case "item_attachment_aim_v1":result|=GameplayRequiredFeatures.ItemAttachmentAim;break;
                case "item_attachment_pickup_v1":result|=GameplayRequiredFeatures.ItemAttachmentPickup;break;
                case "item_attachment_pickup_clearance_v1":result|=GameplayRequiredFeatures.ItemPickupClearance;break;
                case "item_attachment_pickup_orientation_v1":result|=GameplayRequiredFeatures.ItemPickupOrientation;break;
                case "item_attachment_pickup_hand_fallback_v1":result|=GameplayRequiredFeatures.ItemPickupHandFallback;break;
                case "item_attachment_pickup_pose_v1":result|=GameplayRequiredFeatures.ItemPickupPose;break;
                case "item_attachment_pickup_blend_v1":result|=GameplayRequiredFeatures.ItemPickupBlend;break;
                case "item_attachment_pickup_steering_v1":result|=GameplayRequiredFeatures.ItemPickupSteering;break;
                case "item_attachment_recovery_v1":result|=GameplayRequiredFeatures.ItemAttachmentRecovery;break;
                case "item_attachment_release_v1":result|=GameplayRequiredFeatures.ItemAttachmentRelease;break;
                case "item_attachment_surface_v1":result|=GameplayRequiredFeatures.ItemAttachmentSurface;break;
                case "item_attachment_v1":result|=GameplayRequiredFeatures.ItemAttachment;break;
                case ParticleBurstServiceAbi.Feature:result|=GameplayRequiredFeatures.ParticleBurst;break;
                case SurfaceMarkServiceAbi.Feature:result|=GameplayRequiredFeatures.SurfaceMark;break;
                case SurfaceMarkServiceAbi.DirectionFeature:result|=GameplayRequiredFeatures.SurfaceMarkDirection;break;
                case SurfaceMarkServiceAbi.TextureFeature:result|=GameplayRequiredFeatures.SurfaceMarkTexture;break;
                case SurfaceMarkServiceAbi.TimedFeature:result|=GameplayRequiredFeatures.SurfaceMarkTimed;break;
                case WetnessServiceAbi.Feature:result|=GameplayRequiredFeatures.SurfaceWetness;break;
                case SolarLightingServiceAbi.Feature:result|=GameplayRequiredFeatures.SolarLighting;break;
                case ReservoirExchangeServiceAbi.Feature:result|=GameplayRequiredFeatures.ReservoirExchange;break;
                case WeatherWindServiceAbi.Feature:result|=GameplayRequiredFeatures.WeatherWind;break;
                case WaterSampleServiceAbi.Feature:result|=GameplayRequiredFeatures.WaterSample;break;
                case "physical_recovery_v1":result|=GameplayRequiredFeatures.PhysicalRecovery;break;
                case "physical_rig_animation_v1":result|=GameplayRequiredFeatures.PhysicalRigAnimation;break;
                case "physical_rig_drive_v1":result|=GameplayRequiredFeatures.PhysicalRigDrive;break;
                case "physical_rig_v1":result|=GameplayRequiredFeatures.PhysicalRig;break;
                case "animation_root_motion_v1":result|=GameplayRequiredFeatures.RootMotion;break;
                case "animation_rate_v1":result|=GameplayRequiredFeatures.AnimationRate;break;
                case "animation_grounding_control_v1":result|=GameplayRequiredFeatures.GroundingControl;break;
                case "animation_ik_end_orientation_v1":result|=GameplayRequiredFeatures.TwoBoneIkOrientation;break;
                case "animation_ik_v1":result|=GameplayRequiredFeatures.TwoBoneIk;break;
                case "hit_regions_v1":result|=GameplayRequiredFeatures.HitRegions;break;
                case "input_actions_v1":result|=GameplayRequiredFeatures.InputActions;break;
                default:throw new ArgumentException("Unknown generated gameplay required feature.");
            }
        }
        ValidateRequired(result);
        uint bytes=RequiredServiceBytes(result);
        if(!names.Contains("baseline_v7") || Integer(value,"services_bytes")!=bytes)
            throw new ArgumentException("Generated gameplay service prefix differs from its required features.");
        return result;
    }
    private static uint RequiredServiceBytes(GameplayRequiredFeatures features) =>
        (features & GameplayRequiredFeatures.WaterSample)!=0 ? WaterSampleServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.WeatherWind)!=0 ? WeatherWindServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.ReservoirExchange)!=0 ? ReservoirExchangeServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.SolarLighting)!=0 ? SolarLightingServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.SurfaceWetness)!=0 ? WetnessServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.SurfaceMarkTimed)!=0 ? SurfaceMarkServiceAbi.TimedRequiredBytes :
        (features & GameplayRequiredFeatures.SurfaceMarkTexture)!=0 ? SurfaceMarkServiceAbi.TextureRequiredBytes :
        (features & GameplayRequiredFeatures.SurfaceMarkDirection)!=0 ? SurfaceMarkServiceAbi.DirectionRequiredBytes :
        (features & GameplayRequiredFeatures.SurfaceMark)!=0 ? SurfaceMarkServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.ParticleBurst)!=0 ? ParticleBurstServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.ItemAttachment)!=0 ? ItemAttachmentServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.PhysicalRecovery)!=0 ? PhysicalRecoveryServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.PhysicalRigAnimation)!=0 ? PhysicalRigAnimationServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.PhysicalRigDrive)!=0 ? PhysicalRigDriveServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.PhysicalRig)!=0 ? PhysicalRigServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.CapsuleCast)!=0 ? CapsuleCastServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.CameraPose)!=0 ? CameraPoseServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.AnimationRate)!=0 ? AnimationRateServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.GroundingControl)!=0 ? GroundingControlServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.TwoBoneIkOrientation)!=0 ? TwoBoneIkOrientationServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.CharacterStance)!=0 ? CharacterStanceServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.CameraLens)!=0 ? CameraLensServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.RootMotion)!=0 ? RootMotionServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.TwoBoneIk)!=0 ? TwoBoneIkServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.HitRegions)!=0 ? HitRegionServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.InputActions)!=0 ? InputActionServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.PlayerPreferences)!=0 ? PlayerPreferenceServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.HierarchicalInstances)!=0 ? InstanceServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.Navigation)!=0 ? NavigationServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.CharacterInput)!=0 ? CharacterInputServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.MaskedAnimation)!=0 ? AnimationLayerServiceAbi.RequiredBytes :
        (features & GameplayRequiredFeatures.InertialAnimation)!=0 ? AnimationServiceAbi.RequiredBytes : ServiceAbi.RequiredBytes;

    internal static void ValidateHost(JsonElement request,GameplayRequiredFeatures required)
    {
        ValidateRequired(required);
        if(request.ValueKind!=JsonValueKind.Object || request.EnumerateObject().Count(p=>p.Name=="host_contract")>1)
            throw new ArgumentException("Invalid or duplicate gameplay host_contract.");
        // Old hosts have no load-time negotiation and expose only the baseline.
        // A marked game must reject before its constructor or Initialize runs.
        if(!request.TryGetProperty("host_contract",out var host))
        {
            if(required!=GameplayRequiredFeatures.None)throw new ArgumentException("Host lacks required gameplay service negotiation.");
            return;
        }
        if(host.ValueKind!=JsonValueKind.Object)throw new ArgumentException("Gameplay host_contract must be an object.");
        var keys=new HashSet<string>(StringComparer.Ordinal);
        foreach(var property in host.EnumerateObject())
            if(!keys.Add(property.Name) || property.Name is not ("call_version" or "call_bytes" or "services_version" or "services_bytes" or "features"))
                throw new ArgumentException("Invalid or duplicate gameplay host_contract field.");
        if(keys.Count!=5 || Integer(host,"call_version")!=1 || Integer(host,"call_bytes")!=80 ||
            Integer(host,"services_version")!=ServiceAbi.Epoch || Integer(host,"services_bytes")<ServiceAbi.RequiredBytes)
            throw new ArgumentException("Gameplay host contract requires call 1/80 and services epoch 7 with at least 176 bytes.");
        var values=host.GetProperty("features");
        if(values.ValueKind!=JsonValueKind.Array || values.GetArrayLength()>64)throw new ArgumentException("Gameplay host features exceed bounds.");
        var features=new HashSet<string>(StringComparer.Ordinal);
        foreach(var value in values.EnumerateArray())
        {
            if(value.ValueKind!=JsonValueKind.String)throw new ArgumentException("Gameplay host feature must be text.");
            var feature=value.GetString()!;
            if(feature.Length is <1 or >64 || feature.Any(c=>!((c>='a' && c<='z') || (c>='0' && c<='9') || c=='_')) || !features.Add(feature))
                throw new ArgumentException("Invalid or duplicate gameplay host feature.");
        }
        if(!features.Contains("baseline_v7"))throw new ArgumentException("Gameplay host lacks baseline_v7.");
        if((required & GameplayRequiredFeatures.InertialAnimation)!=0 &&
            (Integer(host,"services_bytes")<AnimationServiceAbi.RequiredBytes || !features.Contains("animation_inertial_v1")))
            throw new ArgumentException("Gameplay host lacks animation_inertial_v1 with at least 192 service bytes.");
        if((required & GameplayRequiredFeatures.MaskedAnimation)!=0 &&
            (Integer(host,"services_bytes")<AnimationLayerServiceAbi.RequiredBytes || !features.Contains("animation_layers_v1")))
            throw new ArgumentException("Gameplay host lacks animation_layers_v1 with at least 208 service bytes.");
        if((required & GameplayRequiredFeatures.CharacterInput)!=0 &&
            (Integer(host,"services_bytes")<CharacterInputServiceAbi.RequiredBytes || !features.Contains("character_input_v1")))
            throw new ArgumentException("Gameplay host lacks character_input_v1 with at least 216 service bytes.");
        if((required & GameplayRequiredFeatures.Navigation)!=0 &&
            (Integer(host,"services_bytes")<NavigationServiceAbi.RequiredBytes || !features.Contains("navigation_query_v1")))
            throw new ArgumentException("Gameplay host lacks navigation_query_v1 with at least 224 service bytes.");
        if((required & GameplayRequiredFeatures.HierarchicalInstances)!=0 &&
            (Integer(host,"services_bytes")<InstanceServiceAbi.RequiredBytes || !features.Contains("hierarchical_instances_v1")))
            throw new ArgumentException("Gameplay host lacks hierarchical_instances_v1 with at least 232 service bytes.");
        if((required & GameplayRequiredFeatures.PlayerPreferences)!=0 &&
            (Integer(host,"services_bytes")<PlayerPreferenceServiceAbi.RequiredBytes || !features.Contains("player_preferences_v1")))
            throw new ArgumentException("Gameplay host lacks player_preferences_v1 with at least 256 service bytes.");
        if((required & GameplayRequiredFeatures.InputActions)!=0 &&
            (Integer(host,"services_bytes")<InputActionServiceAbi.RequiredBytes || !features.Contains("input_actions_v1")))
            throw new ArgumentException("Gameplay host lacks input_actions_v1 with at least 264 service bytes.");
        if((required & GameplayRequiredFeatures.CharacterStance)!=0 &&
            (Integer(host,"services_bytes")<CharacterStanceServiceAbi.RequiredBytes || !features.Contains("character_stance_v1")))
            throw new ArgumentException("Gameplay host lacks character_stance_v1 with at least336service bytes.");
        if((required & GameplayRequiredFeatures.CapsuleCast)!=0 &&
            (Integer(host,"services_bytes")<CapsuleCastServiceAbi.RequiredBytes || !features.Contains("capsule_cast_v1")))
            throw new ArgumentException("Gameplay host lacks capsule_cast_v1 with at least400 service bytes.");
        if((required & GameplayRequiredFeatures.CameraPose)!=0 &&
            (Integer(host,"services_bytes")<CameraPoseServiceAbi.RequiredBytes || !features.Contains("camera_pose_v1")))
            throw new ArgumentException("Gameplay host lacks camera_pose_v1 with at least392 service bytes.");
        if((required & GameplayRequiredFeatures.CameraLens)!=0 &&
            (Integer(host,"services_bytes")<CameraLensServiceAbi.RequiredBytes || !features.Contains("camera_lens_v1")))
            throw new ArgumentException("Gameplay host lacks camera_lens_v1 with at least 320 service bytes.");
        if((required & GameplayRequiredFeatures.RootMotion)!=0 &&
            (Integer(host,"services_bytes")<RootMotionServiceAbi.RequiredBytes || !features.Contains("animation_root_motion_v1")))
            throw new ArgumentException("Gameplay host lacks animation_root_motion_v1 with at least 304 service bytes.");
        if((required & GameplayRequiredFeatures.AnimationRate)!=0 &&
            (Integer(host,"services_bytes")<AnimationRateServiceAbi.RequiredBytes || !features.Contains("animation_rate_v1")))
            throw new ArgumentException("Gameplay host lacks animation_rate_v1 with at least376service bytes.");
        if((required & GameplayRequiredFeatures.GroundingControl)!=0 &&
            (Integer(host,"services_bytes")<GroundingControlServiceAbi.RequiredBytes || !features.Contains("animation_grounding_control_v1")))
            throw new ArgumentException("Gameplay host lacks animation_grounding_control_v1 with at least368service bytes.");
        if((required & GameplayRequiredFeatures.TwoBoneIkOrientation)!=0 &&
            (Integer(host,"services_bytes")<TwoBoneIkOrientationServiceAbi.RequiredBytes || !features.Contains("animation_ik_end_orientation_v1")))
            throw new ArgumentException("Gameplay host lacks animation_ik_end_orientation_v1 with at least352service bytes.");
        if((required & GameplayRequiredFeatures.TwoBoneIk)!=0 &&
            (Integer(host,"services_bytes")<TwoBoneIkServiceAbi.RequiredBytes || !features.Contains("animation_ik_v1")))
            throw new ArgumentException("Gameplay host lacks animation_ik_v1 with at least 288 service bytes.");
        if((required & GameplayRequiredFeatures.HitRegions)!=0 &&
            (Integer(host,"services_bytes")<HitRegionServiceAbi.RequiredBytes || !features.Contains("hit_regions_v1")))
            throw new ArgumentException("Gameplay host lacks hit_regions_v1 with at least 272 service bytes.");
        if((required & GameplayRequiredFeatures.PhysicalRig)!=0 &&
            (Integer(host,"services_bytes")<PhysicalRigServiceAbi.RequiredBytes || !features.Contains("physical_rig_v1")))
            throw new ArgumentException("Gameplay host lacks physical_rig_v1 with at least424 service bytes.");
        if((required & GameplayRequiredFeatures.PhysicalRigDrive)!=0 &&
            (Integer(host,"services_bytes")<PhysicalRigDriveServiceAbi.RequiredBytes || !features.Contains("physical_rig_drive_v1")))
            throw new ArgumentException("Gameplay host lacks physical_rig_drive_v1 with at least 448 service bytes.");
        if((required & GameplayRequiredFeatures.PhysicalRigAnimation)!=0 &&
            (Integer(host,"services_bytes")<PhysicalRigAnimationServiceAbi.RequiredBytes || !features.Contains("physical_rig_animation_v1")))
            throw new ArgumentException("Gameplay host lacks physical_rig_animation_v1 with at least 496 service bytes.");
        if((required & GameplayRequiredFeatures.PhysicalRecovery)!=0 &&
            (Integer(host,"services_bytes")<PhysicalRecoveryServiceAbi.RequiredBytes || !features.Contains("physical_recovery_v1")))
            throw new ArgumentException("Gameplay host lacks physical_recovery_v1 with at least 512 service bytes.");
        if((required & GameplayRequiredFeatures.ItemAttachment)!=0 &&
            (Integer(host,"services_bytes")<ItemAttachmentServiceAbi.RequiredBytes || !features.Contains("item_attachment_v1")))
            throw new ArgumentException("Gameplay host lacks item_attachment_v1 with at least 528 service bytes.");
        if((required & GameplayRequiredFeatures.ParticleBurst)!=0 &&
            (Integer(host,"services_bytes")<ParticleBurstServiceAbi.RequiredBytes || !features.Contains(ParticleBurstServiceAbi.Feature)))
            throw new ArgumentException("Gameplay host lacks particle_burst_v1 with at least 536 service bytes.");
        if((required & GameplayRequiredFeatures.SurfaceMark)!=0 &&
            (Integer(host,"services_bytes")<SurfaceMarkServiceAbi.RequiredBytes || !features.Contains(SurfaceMarkServiceAbi.Feature)))
            throw new ArgumentException("Gameplay host lacks surface_mark_v1 with at least 544 service bytes.");
        if((required & GameplayRequiredFeatures.SurfaceMarkDirection)!=0 &&
            (Integer(host,"services_bytes")<SurfaceMarkServiceAbi.DirectionRequiredBytes || !features.Contains(SurfaceMarkServiceAbi.DirectionFeature)))
            throw new ArgumentException("Gameplay host lacks surface_mark_direction_v2 with at least 552 service bytes.");
        if((required & GameplayRequiredFeatures.SurfaceMarkTexture)!=0 &&
            (Integer(host,"services_bytes")<SurfaceMarkServiceAbi.TextureRequiredBytes || !features.Contains(SurfaceMarkServiceAbi.TextureFeature)))
            throw new ArgumentException("Gameplay host lacks surface_mark_texture_v3 with at least 560 service bytes.");
        if((required & GameplayRequiredFeatures.SurfaceMarkTimed)!=0 &&
            (Integer(host,"services_bytes")<SurfaceMarkServiceAbi.TimedRequiredBytes || !features.Contains(SurfaceMarkServiceAbi.TimedFeature)))
            throw new ArgumentException("Gameplay host lacks surface_mark_timed_v4 with at least 568 service bytes.");
        if((required & GameplayRequiredFeatures.SurfaceWetness)!=0 &&
            (Integer(host,"services_bytes")<WetnessServiceAbi.RequiredBytes || !features.Contains(WetnessServiceAbi.Feature)))
            throw new ArgumentException("Gameplay host lacks surface_wetness_v1 with at least 576 service bytes.");
        if((required & GameplayRequiredFeatures.SolarLighting)!=0 &&
            (Integer(host,"services_bytes")<SolarLightingServiceAbi.RequiredBytes || !features.Contains(SolarLightingServiceAbi.Feature)))
            throw new ArgumentException("Gameplay host lacks solar_lighting_v1 with at least 584 service bytes.");
        if((required & GameplayRequiredFeatures.ReservoirExchange)!=0 &&
            (Integer(host,"services_bytes")<ReservoirExchangeServiceAbi.RequiredBytes || !features.Contains(ReservoirExchangeServiceAbi.Feature)))
            throw new ArgumentException("Gameplay host lacks water_reservoir_exchange_v1 with at least 600 service bytes.");
        if((required & GameplayRequiredFeatures.WeatherWind)!=0 &&
            (Integer(host,"services_bytes")<WeatherWindServiceAbi.RequiredBytes || !features.Contains(WeatherWindServiceAbi.Feature)))
            throw new ArgumentException("Gameplay host lacks weather_wind_v1 with at least 608 service bytes.");
        if((required & GameplayRequiredFeatures.WaterSample)!=0 &&
            (Integer(host,"services_bytes")<WaterSampleServiceAbi.RequiredBytes || !features.Contains(WaterSampleServiceAbi.Feature)))
            throw new ArgumentException("Gameplay host lacks water_sample_v1 with at least 616 service bytes.");
        if((required & GameplayRequiredFeatures.ItemAttachmentContact)!=0 && !features.Contains("item_attachment_contact_v1"))
            throw new ArgumentException("Gameplay host lacks item_attachment_contact_v1.");
        if((required & GameplayRequiredFeatures.ItemAttachmentSurface)!=0 && !features.Contains("item_attachment_surface_v1"))
            throw new ArgumentException("Gameplay host lacks item_attachment_surface_v1.");
        if((required & GameplayRequiredFeatures.ItemAttachmentRecovery)!=0 && !features.Contains("item_attachment_recovery_v1"))
            throw new ArgumentException("Gameplay host lacks item_attachment_recovery_v1.");
        if((required & GameplayRequiredFeatures.ItemAttachmentRelease)!=0 && !features.Contains("item_attachment_release_v1"))
            throw new ArgumentException("Gameplay host lacks item_attachment_release_v1.");
        if((required & GameplayRequiredFeatures.ItemAttachmentPickup)!=0 && !features.Contains("item_attachment_pickup_v1"))
            throw new ArgumentException("Gameplay host lacks item_attachment_pickup_v1.");
        if((required & GameplayRequiredFeatures.ItemPickupClearance)!=0 && !features.Contains("item_attachment_pickup_clearance_v1"))
            throw new InvalidOperationException("Gameplay host lacks item_attachment_pickup_clearance_v1.");
        if((required & GameplayRequiredFeatures.ItemPickupPose)!=0 && !features.Contains("item_attachment_pickup_pose_v1"))
            throw new InvalidOperationException("Gameplay host lacks item_attachment_pickup_pose_v1.");
        if((required & GameplayRequiredFeatures.ItemPickupBlend)!=0 && !features.Contains("item_attachment_pickup_blend_v1"))
            throw new InvalidOperationException("Gameplay host lacks item_attachment_pickup_blend_v1.");
        if((required & GameplayRequiredFeatures.ItemPickupOrientation)!=0 && !features.Contains("item_attachment_pickup_orientation_v1"))
            throw new ArgumentException("Gameplay host lacks item_attachment_pickup_orientation_v1.");
        if((required & GameplayRequiredFeatures.ItemPickupHandFallback)!=0 && !features.Contains("item_attachment_pickup_hand_fallback_v1"))
            throw new InvalidOperationException("Gameplay host lacks item_attachment_pickup_hand_fallback_v1.");
        if((required & GameplayRequiredFeatures.ItemPickupSteering)!=0 && !features.Contains("item_attachment_pickup_steering_v1"))
            throw new InvalidOperationException("Gameplay host lacks item_attachment_pickup_steering_v1.");
        if((required & GameplayRequiredFeatures.IkClearance)!=0 && !features.Contains("animation_ik_clearance_v1"))
            throw new InvalidOperationException("Gameplay host lacks animation_ik_clearance_v1.");
        if((required & GameplayRequiredFeatures.ItemAttachmentAim)!=0 && !features.Contains("item_attachment_aim_v1"))
            throw new ArgumentException("Gameplay host lacks item_attachment_aim_v1.");
        // Unknown, well-formed available host features are intentionally ignored:
        // a later same-epoch host may append unrelated services safely.
    }
    private static uint Integer(JsonElement value,string name)
    {
        if(!value.TryGetProperty(name,out var property) || property.ValueKind!=JsonValueKind.Number || !property.TryGetUInt32(out uint result))
            throw new ArgumentException("Gameplay host contract numbers require nonnegative uint32 integers.");
        return result;
    }
    internal static void ValidateServices(NativeServices* services,GameplayRequiredFeatures required)
    {
        ValidateRequired(required);
        if((required & GameplayRequiredFeatures.MaskedAnimation)!=0)_=AnimationLayerServiceAbi.Validate(services);
        else if((required & GameplayRequiredFeatures.InertialAnimation)!=0)_=AnimationServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.CharacterInput)!=0)_=CharacterInputServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.Navigation)!=0)_=NavigationServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.HierarchicalInstances)!=0)_=InstanceServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.PlayerPreferences)!=0)_=PlayerPreferenceServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.InputActions)!=0)_=InputActionServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.CharacterStance)!=0)_=CharacterStanceServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.CapsuleCast)!=0)_=CapsuleCastServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.ItemAttachment)!=0)_=ItemAttachmentServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.ParticleBurst)!=0)_=ParticleBurstServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.SurfaceMark)!=0)_=SurfaceMarkServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.SurfaceMarkDirection)!=0)_=SurfaceMarkServiceAbi.ValidateDirectional(services);
        if((required & GameplayRequiredFeatures.SurfaceMarkTexture)!=0)_=SurfaceMarkServiceAbi.ValidateTextured(services);
        if((required & GameplayRequiredFeatures.SurfaceMarkTimed)!=0)_=SurfaceMarkServiceAbi.ValidateTimed(services);
        if((required & GameplayRequiredFeatures.SurfaceWetness)!=0)_=WetnessServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.SolarLighting)!=0)_=SolarLightingServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.ReservoirExchange)!=0)_=ReservoirExchangeServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.WeatherWind)!=0)_=WeatherWindServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.WaterSample)!=0)_=WaterSampleServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.PhysicalRecovery)!=0)_=PhysicalRecoveryServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.PhysicalRigAnimation)!=0)_=PhysicalRigAnimationServiceAbi.Validate(services);
        else if((required & GameplayRequiredFeatures.PhysicalRigDrive)!=0)_=PhysicalRigDriveServiceAbi.Validate(services);
        else if((required & GameplayRequiredFeatures.PhysicalRig)!=0)_=PhysicalRigServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.CameraPose)!=0)_=CameraPoseServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.CameraLens)!=0)_=CameraLensServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.RootMotion)!=0)_=RootMotionServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.AnimationRate)!=0)_=AnimationRateServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.GroundingControl)!=0)_=GroundingControlServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.TwoBoneIkOrientation)!=0)_=TwoBoneIkOrientationServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.TwoBoneIk)!=0)_=TwoBoneIkServiceAbi.Validate(services);
        if((required & GameplayRequiredFeatures.HitRegions)!=0)_=HitRegionServiceAbi.Validate(services);
    }
}
