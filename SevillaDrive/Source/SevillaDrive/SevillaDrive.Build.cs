using UnrealBuildTool;

public class SevillaDrive : ModuleRules
{
	public SevillaDrive(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		// Cada archivo aparte: varios repiten nombres en sus espacios anónimos.
		bUseUnity = false;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"ChaosVehicles",
			"ChaosVehiclesCore",
			"PhysicsCore",
			"RenderCore",
			"RHI",
			"Chaos"
		});

		PublicIncludePaths.Add("SevillaDrive");
	}
}
