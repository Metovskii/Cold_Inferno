#include "CIAssets.h"
#include "Engine/Texture2D.h"
#include "Sound/SoundBase.h"
#include "Materials/MaterialInterface.h"
#include "Engine/FontFace.h"
#include "Fonts/CompositeFont.h"
#include "Styling/CoreStyle.h"

namespace
{
	template <typename T>
	T* LoadAt(const FString& Dir, const FString& Name)
	{
		if (Name.IsEmpty())
		{
			return nullptr;
		}
		const FString Path = FString::Printf(TEXT("%s/%s.%s"), *Dir, *Name, *Name);
		return LoadObject<T>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

UTexture2D* CIAssets::Texture(const TCHAR* Folder, const FString& Name)
{
	return LoadAt<UTexture2D>(FString(TEXT("/Game/ColdInferno/Textures/")) + Folder, Name);
}

TArray<UTexture2D*> CIAssets::Frames(const TCHAR* Folder, const FString& Prefix, int32 Count)
{
	TArray<UTexture2D*> Out;
	for (int32 i = 0; i < Count; ++i)
	{
		if (UTexture2D* Tex = Texture(Folder, FString::Printf(TEXT("%s%d"), *Prefix, i)))
		{
			Out.Add(Tex);
		}
	}
	return Out;
}

USoundBase* CIAssets::Sound(const FString& Name)
{
	return LoadAt<USoundBase>(TEXT("/Game/ColdInferno/Audio"), Name);
}

UMaterialInterface* CIAssets::SpriteMaterial()
{
	return LoadAt<UMaterialInterface>(TEXT("/Game/ColdInferno/Materials"), TEXT("M_CI_Sprite"));
}

FSlateFontInfo CIAssets::Font(int32 Size, bool bBold)
{
	static TSharedPtr<FStandaloneCompositeFont> Composite;
	static bool bTried = false;
	if (!bTried)
	{
		bTried = true;
		UFontFace* Regular = LoadAt<UFontFace>(TEXT("/Game/ColdInferno/Fonts"), TEXT("F_Pixel_Regular"));
		UFontFace* Bold = LoadAt<UFontFace>(TEXT("/Game/ColdInferno/Fonts"), TEXT("F_Pixel_Bold"));
		if (Regular)
		{
			Regular->AddToRoot();
			Composite = MakeShared<FStandaloneCompositeFont>();
			FTypefaceEntry& RegularEntry = Composite->DefaultTypeface.Fonts.AddDefaulted_GetRef();
			RegularEntry.Name = TEXT("Regular");
			RegularEntry.Font = FFontData(Regular);
			if (Bold)
			{
				Bold->AddToRoot();
				FTypefaceEntry& BoldEntry = Composite->DefaultTypeface.Fonts.AddDefaulted_GetRef();
				BoldEntry.Name = TEXT("Bold");
				BoldEntry.Font = FFontData(Bold);
			}
		}
	}
	if (Composite.IsValid())   // Jersey is a narrow face: a fifth larger reads like the sizes the layouts were made for
	{
		return FSlateFontInfo(StaticCastSharedPtr<const FCompositeFont>(Composite), FMath::RoundToFloat(Size * 1.2f), bBold ? FName(TEXT("Bold")) : FName(TEXT("Regular")));
	}
	return FCoreStyle::GetDefaultFontStyle(bBold ? "Bold" : "Regular", Size);
}

FVector2D CIAssets::TexSize(const UTexture2D* Texture)
{
	if (!Texture)
	{
		return FVector2D(1.0f, 1.0f);
	}
#if WITH_EDITORONLY_DATA
	if (Texture->Source.IsValid())
	{
		return FVector2D(double(Texture->Source.GetSizeX()), double(Texture->Source.GetSizeY()));
	}
#endif
	const FIntPoint Imported = Texture->GetImportedSize();
	if (Imported.X > 0 && Imported.Y > 0)
	{
		return FVector2D(double(Imported.X), double(Imported.Y));
	}
	return FVector2D(double(FMath::Max(1, Texture->GetSizeX())), double(FMath::Max(1, Texture->GetSizeY())));
}
