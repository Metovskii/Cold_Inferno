#pragma once

#include "CoreMinimal.h"

class UTexture2D;
class USoundBase;
class UMaterialInterface;

/**
 * Loads Cold Inferno assets by name from /Game/ColdInferno (imported by Scripts/Unreal/cold_inferno_setup.py).
 * Missing assets return nullptr; every caller treats that as "skip", so the game still runs.
 */
namespace CIAssets
{
	/** Name of the texture parameter on M_CI_Sprite. */
	inline FName SpriteParam() { return FName(TEXT("Tex")); }

	DOOMLIKE_API UTexture2D* Texture(const TCHAR* Folder, const FString& Name);
	DOOMLIKE_API TArray<UTexture2D*> Frames(const TCHAR* Folder, const FString& Prefix, int32 Count);
	DOOMLIKE_API USoundBase* Sound(const FString& Name);
	DOOMLIKE_API UMaterialInterface* SpriteMaterial();
}
