#include "CIEditorTools.h"
#include "Engine/Texture2D.h"
#include "PaperFlipbook.h"
#include "PaperSprite.h"
#include "UObject/Package.h"
#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#endif

#if WITH_EDITOR
namespace
{
	template <typename T>
	T* FindOrCreateAsset(const FString& Folder, const FString& Name)
	{
		const FString PackageName = Folder / Name;
		if (T* Existing = LoadObject<T>(nullptr, *(PackageName + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Existing->Modify();
			Existing->MarkPackageDirty();
			return Existing;
		}
		UPackage* Package = CreatePackage(*PackageName);
		T* Asset = NewObject<T>(Package, *Name, RF_Public | RF_Standalone | RF_Transactional);
		FAssetRegistryModule::AssetCreated(Asset);
		Package->MarkPackageDirty();
		return Asset;
	}
}
#endif

UPaperFlipbook* UCIEditorTools::MakeFlipbookFromSheet(UTexture2D* Sheet, const FString& Folder, const FString& Name,
	int32 CellWidth, int32 CellHeight, int32 Row, int32 FrameCount, float FramesPerSecond, int32 HoldLastFrames)
{
#if WITH_EDITOR
	if (!Sheet || CellWidth <= 0 || CellHeight <= 0 || FrameCount <= 0)
	{
		return nullptr;
	}

	TArray<UPaperSprite*> Sprites;
	for (int32 i = 0; i < FrameCount; ++i)
	{
		UPaperSprite* Sprite = FindOrCreateAsset<UPaperSprite>(Folder / TEXT("Sprites"), FString::Printf(TEXT("SPR_%s_%d"), *Name, i));
		FSpriteAssetInitParameters Params;
		Params.SetTextureAndFill(Sheet);
		Params.Offset = decltype(Params.Offset)(i * CellWidth, Row * CellHeight);
		Params.Dimension = decltype(Params.Dimension)(CellWidth, CellHeight);
		Params.SetPixelsPerUnrealUnit(1.0f);
		Sprite->InitializeSprite(Params);
		Sprite->SetPivotMode(ESpritePivotMode::Bottom_Center, FVector2D::ZeroVector);
		Sprite->PostEditChange();
		Sprites.Add(Sprite);
	}

	UPaperFlipbook* Flipbook = FindOrCreateAsset<UPaperFlipbook>(Folder, FString::Printf(TEXT("FB_%s"), *Name));
	{
		FScopedFlipbookMutator Mutator(Flipbook);
		Mutator.FramesPerSecond = FramesPerSecond;
		Mutator.KeyFrames.Reset();
		for (int32 i = 0; i < Sprites.Num(); ++i)
		{
			FPaperFlipbookKeyFrame Key;
			Key.Sprite = Sprites[i];
			Key.FrameRun = (i == Sprites.Num() - 1) ? FMath::Max(1, HoldLastFrames) : 1;
			Mutator.KeyFrames.Add(Key);
		}
	}
	Flipbook->PostEditChange();
	return Flipbook;
#else
	return nullptr;
#endif
}
