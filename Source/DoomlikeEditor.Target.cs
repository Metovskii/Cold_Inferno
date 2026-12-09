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

		// UE 5.3 engine headers trip C4668/C4067 with MSVC 14.40+ (__has_feature).
		bOverrideBuildEnvironment = true;
		string CompatHeader = System.IO.Path.Combine(Target.ProjectFile.Directory.FullName, "Source", "CIMsvcCompat.h");
		AdditionalCompilerArguments = "/wd4668 /wd4067 /FI\"" + CompatHeader + "\"";
	}
}
