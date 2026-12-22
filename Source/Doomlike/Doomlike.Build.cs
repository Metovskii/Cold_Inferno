using UnrealBuildTool;

public class Doomlike : ModuleRules
{
	public Doomlike(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);  // allows "UI/..." includes

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput",
			"UMG", "Slate", "SlateCore", "Paper2D",
			"AIModule", "GameplayTasks", "NavigationSystem", "AssetRegistry", "ImageWrapper", "MoviePlayer"
		});
	}
}
