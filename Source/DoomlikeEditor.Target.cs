using UnrealBuildTool;
using System.Collections.Generic;

public class DoomlikeEditorTarget : TargetRules
{
	public DoomlikeEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V4;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_3;
		ExtraModuleNames.Add("Doomlike");
	}
}
