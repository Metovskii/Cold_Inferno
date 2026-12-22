#include "CIGameSettings.h"
#include "CILoc.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundAttenuation.h"
#include "Components/AudioComponent.h"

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
			// First start: the language of the system, English when it is not one of ours.
			const FString System = FPlatformMisc::GetDefaultLanguage().Left(2).ToLower();
			GCISettings->Language = System == TEXT("tr") ? 0 : System == TEXT("es") ? 2 : System == TEXT("de") ? 3 : 1;
		}
		GCISettings->AddToRoot();
	}
	return GCISettings;
}

void UCIGameSettings::Save()
{
	UGameplayStatics::SaveGameToSlot(this, SettingsSlot, 0);
}

bool UCIGameSettings::SubmitEndless(int32 Wave, int32 Kills)
{
	EndlessWaves.SetNumZeroed(3);
	EndlessKills.SetNumZeroed(3);
	const int32 D = FMath::Clamp(Difficulty, 0, 2);
	if (Wave < EndlessWaves[D] || (Wave == EndlessWaves[D] && Kills <= EndlessKills[D]))
	{
		return false;
	}
	EndlessWaves[D] = Wave;
	EndlessKills[D] = Kills;
	Save();
	return true;
}

FLinearColor UCIGameSettings::CrosshairColor() const
{
	static const FLinearColor Colors[NumCrosshairs] = { FLinearColor::White, FLinearColor(0.25f, 1.0f, 0.3f), FLinearColor(1.0f, 0.9f, 0.15f),
		FLinearColor(1.0f, 0.2f, 0.15f), FLinearColor(0.0f, 0.0f, 0.0f, 0.0f) };
	return Colors[FMath::Clamp(Crosshair, 0, NumCrosshairs - 1)];
}

FText UCIGameSettings::CrosshairName(int32 Index)
{
	static const TCHAR* Names[NumCrosshairs] = { TEXT("Buz"), TEXT("Ye\u015Fil"), TEXT("Sar\u0131"), TEXT("K\u0131rm\u0131z\u0131"), TEXT("Kapal\u0131") };
	return CILoc::T(Names[FMath::Clamp(Index, 0, NumCrosshairs - 1)]);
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
		// A UI sound also plays while the game is paused (menus, the chapter review).
		if (UAudioComponent* Comp = UGameplayStatics::CreateSound2D(WorldContext, Sound, Volume * UCIGameSettings::Get()->SfxMultiplier(), Pitch, 0.0f, nullptr, false, true))
		{
			Comp->bIsUISound = true;
			Comp->Play();
		}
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

namespace
{
	struct FCIBindingDef { const TCHAR* Id; const TCHAR* Label; };
	const FCIBindingDef BindingDefs[UCIGameSettings::NumBindings] = {
		{ TEXT("Forward"), TEXT("\u0130leri") }, { TEXT("Back"), TEXT("Geri git") }, { TEXT("Left"), TEXT("Sola kay") }, { TEXT("Right"), TEXT("Sa\u011Fa kay") },
		{ TEXT("Jump"), TEXT("Z\u0131pla") }, { TEXT("Fire"), TEXT("Ate\u015F") }, { TEXT("Use"), TEXT("Kullan") },
		{ TEXT("Nova"), TEXT("BUZ NOVASI") }, { TEXT("Dash"), TEXT("\u00C7I\u011E H\u00DCCUMU") }, { TEXT("Meteor"), TEXT("BUZ METEORU") },
		{ TEXT("NextWeapon"), TEXT("Sonraki silah") }, { TEXT("PrevWeapon"), TEXT("\u00D6nceki silah") } };
}

FName UCIGameSettings::BindingId(int32 Index)
{
	return BindingDefs[FMath::Clamp(Index, 0, NumBindings - 1)].Id;
}

FText UCIGameSettings::BindingLabel(int32 Index)
{
	return CILoc::T(BindingDefs[FMath::Clamp(Index, 0, NumBindings - 1)].Label);
}

FKey UCIGameSettings::DefaultKey(int32 Index)
{
	switch (Index)
	{
	case 0: return EKeys::W;
	case 1: return EKeys::S;
	case 2: return EKeys::A;
	case 3: return EKeys::D;
	case 4: return EKeys::SpaceBar;
	case 5: return EKeys::LeftMouseButton;
	case 6: return EKeys::E;
	case 7: return EKeys::Q;
	case 8: return EKeys::F;
	case 9: return EKeys::R;
	case 10: return EKeys::MouseScrollUp;
	default: return EKeys::MouseScrollDown;
	}
}

FKey UCIGameSettings::GetKey(int32 Index) const
{
	const FKey* Found = KeyBindings.Find(BindingId(Index));
	return Found && Found->IsValid() ? *Found : DefaultKey(Index);
}

FKey UCIGameSettings::GetKey(FName Id) const
{
	for (int32 i = 0; i < NumBindings; ++i)
	{
		if (BindingId(i) == Id)
		{
			return GetKey(i);
		}
	}
	return EKeys::Invalid;
}

void UCIGameSettings::SetKey(int32 Index, const FKey& Key)
{
	const FKey Old = GetKey(Index);
	for (int32 i = 0; i < NumBindings; ++i)
	{
		if (i != Index && GetKey(i) == Key)
		{
			KeyBindings.Add(BindingId(i), Old);
		}
	}
	KeyBindings.Add(BindingId(Index), Key);
}

FString UCIGameSettings::KeyName(const FKey& Key)
{
	if (Key == EKeys::LeftMouseButton) { return CILoc::Tr(TEXT("Sol t\u0131k")); }
	if (Key == EKeys::RightMouseButton) { return CILoc::Tr(TEXT("Sa\u011F t\u0131k")); }
	if (Key == EKeys::MiddleMouseButton) { return CILoc::Tr(TEXT("Orta t\u0131k")); }
	if (Key == EKeys::MouseScrollUp) { return CILoc::Tr(TEXT("Tekerlek yukar\u0131")); }
	if (Key == EKeys::MouseScrollDown) { return CILoc::Tr(TEXT("Tekerlek a\u015Fa\u011F\u0131")); }
	if (Key == EKeys::SpaceBar) { return CILoc::Tr(TEXT("Bo\u015Fluk")); }
	return Key.GetDisplayName(false).ToString().ToUpper();
}

namespace { TWeakObjectPtr<UAudioComponent> GCIMusic; }

void FCIAudio::PlayMusic(const UObject* WorldContext, USoundBase* Sound, float FadeIn)
{
	StopMusic(0.3f);
	if (!Sound || !WorldContext)
	{
		return;
	}
	const UCIGameSettings* Settings = UCIGameSettings::Get();
	UAudioComponent* Music = UGameplayStatics::CreateSound2D(WorldContext, Sound, 1.0f, 1.0f, 0.0f, nullptr, false, true);
	if (!Music)
	{
		return;
	}
	Music->bIsUISound = true;  // keeps playing while the game is paused (review screen)
	Music->SetVolumeMultiplier(Settings->MasterVolume * Settings->MusicVolume);
	Music->FadeIn(FadeIn, 1.0f);
	GCIMusic = Music;
}

void FCIAudio::StopMusic(float FadeOut)
{
	if (UAudioComponent* Music = GCIMusic.Get())
	{
		Music->FadeOut(FadeOut, 0.0f);
	}
	GCIMusic.Reset();
}

void FCIAudio::UpdateMusicVolume()
{
	if (UAudioComponent* Music = GCIMusic.Get())
	{
		const UCIGameSettings* Settings = UCIGameSettings::Get();
		Music->SetVolumeMultiplier(Settings->MasterVolume * Settings->MusicVolume);
	}
}
