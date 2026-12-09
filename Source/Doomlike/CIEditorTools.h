#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CIEditorTools.generated.h"

class UPaperFlipbook;
class UTexture2D;

/** Editor-only helpers used by the Python setup scripts (do nothing in a packaged game). */
UCLASS()
class DOOMLIKE_API UCIEditorTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Cuts one row of a sprite sheet into Paper2D sprites (pivot bottom-centre, 1 pixel = 1 unit) and builds a flipbook.
	 * Assets go to Folder/Sprites/SPR_<Name>_<i> and Folder/FB_<Name>; existing ones are updated.
	 */
	UFUNCTION(BlueprintCallable, Category = "Cold Inferno|Editor")
	static UPaperFlipbook* MakeFlipbookFromSheet(UTexture2D* Sheet, const FString& Folder, const FString& Name,
		int32 CellWidth, int32 CellHeight, int32 Row, int32 FrameCount, float FramesPerSecond, int32 HoldLastFrames = 1);
};
