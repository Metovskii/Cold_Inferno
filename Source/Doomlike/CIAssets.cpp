#include "CIAssets.h"
#include "Engine/Texture2D.h"
#include "Sound/SoundBase.h"
#include "Materials/MaterialInterface.h"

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
