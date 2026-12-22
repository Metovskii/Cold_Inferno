#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Components/MaterialBillboardComponent.h"

/** Shown in the main menu; Config/DefaultGame.ini has the same number (ProjectVersion). */
#define CI_VERSION "v1.0.0"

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
	/** Pixel size of a texture, also right while the editor is still compiling it (GetSizeX is a placeholder then). */
	DOOMLIKE_API FVector2D TexSize(const UTexture2D* Texture);
	/** Half width and half height of a billboard. The engine draws BaseSizeX along the screen's up axis and BaseSizeY along its right axis. */
	inline void SetBillboardSize(FMaterialSpriteElement& Element, float HalfWidth, float HalfHeight)
	{
		Element.BaseSizeX = HalfHeight;
		Element.BaseSizeY = HalfWidth;
	}
	/** Billboard half height for a sprite standing on the floor (UMaterialBillboardComponent sizes are half extents). */
	inline float StandingHalfHeight(float Height) { return Height * 0.75f; }
	DOOMLIKE_API TArray<UTexture2D*> Frames(const TCHAR* Folder, const FString& Prefix, int32 Count);
	DOOMLIKE_API USoundBase* Sound(const FString& Name);
	DOOMLIKE_API UMaterialInterface* SpriteMaterial();
	/** Pixel font (Pixelify Sans, with Turkish letters) at the given size; engine font if it is not imported. */
	DOOMLIKE_API FSlateFontInfo Font(int32 Size, bool bBold);
}
