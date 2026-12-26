using UnrealBuildTool;

public class SevillaDrive : ModuleRules
{
	public SevillaDrive(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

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
