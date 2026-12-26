using UnrealBuildTool;

public class SevillaDriveEditor : ModuleRules
{
	public SevillaDriveEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine"
		});

		PrivateDependencyModuleNames.AddRange(new string[] {
			"AssetRegistry",
			"MeshDescription",
			"PhysicsCore",
			"SkeletalMeshUtilitiesCommon",
			"StaticMeshDescription",
			"UnrealEd"
		});
	}
}
