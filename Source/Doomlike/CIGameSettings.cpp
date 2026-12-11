#include "CIGameSettings.h"
#include "CILoc.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundAttenuation.h"

namespace
{
	const TCHAR* SettingsSlot = TEXT("CISettings");
	UCIGameSettings* GCISettings = nullptr;
}

UCIGameSettings* UCIGameSettings::Get()
{
	if (!GCISettings)
	{
		if (UGameplayStatics::DoesSaveGameExist(SettingsSlot, 0))
		{
			GCISettings = Cast<UCIGameSettings>(UGameplayStatics::LoadGameFromSlot(SettingsSlot, 0));
		}
		if (!GCISettings)
		{
			GCISettings = Cast<UCIGameSettings>(UGameplayStatics::CreateSaveGameObject(UCIGameSettings::StaticClass()));
		}
		GCISettings->AddToRoot();
	}
	return GCISettings;
}

void UCIGameSettings::Save()
{
	UGameplayStatics::SaveGameToSlot(this, SettingsSlot, 0);
}

USoundAttenuation* FCIAudio::Attenuation()
{
	static USoundAttenuation* Att = nullptr;
	if (!Att)
	{
		Att = NewObject<USoundAttenuation>(GetTransientPackage(), TEXT("CIAttenuation"));
		Att->AddToRoot();
		Att->Attenuation.bAttenuate = true;
		Att->Attenuation.bSpatialize = true;
		Att->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
		Att->Attenuation.AttenuationShapeExtents = FVector(400.0f, 0.0f, 0.0f);
		Att->Attenuation.FalloffDistance = 3600.0f;
	}
	return Att;
}

void FCIAudio::Play2D(const UObject* WorldContext, USoundBase* Sound, float Volume, float Pitch)
{
	if (Sound && WorldContext)
	{
		UGameplayStatics::PlaySound2D(WorldContext, Sound, Volume * UCIGameSettings::Get()->SfxMultiplier(), Pitch);
	}
}

void FCIAudio::PlayAt(const UObject* WorldContext, USoundBase* Sound, const FVector& Location, float Volume, float Pitch)
{
	if (Sound && WorldContext)
	{
		UGameplayStatics::PlaySoundAtLocation(WorldContext, Sound, Location, FRotator::ZeroRotator,
			Volume * UCIGameSettings::Get()->SfxMultiplier(), Pitch, 0.0f, Attenuation());
	}
}

FText UCIGameSettings::DifficultyName(int32 Level)
{
	switch (FMath::Clamp(Level, 0, 2))
	{
	case 0: return CILoc::T(TEXT("KOLAY"));
	case 2: return CILoc::T(TEXT("KABUS"));
	default: return FText::FromString(TEXT("NORMAL"));
	}
}
