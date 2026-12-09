#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "CIGameSettings.generated.h"

class USoundBase;
class USoundAttenuation;

/** Player options that UGameUserSettings does not cover. Saved to the "CISettings" slot. */
UCLASS()
class DOOMLIKE_API UCIGameSettings : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	float MasterVolume = 1.0f;

	UPROPERTY()
	float MusicVolume = 0.6f;

	UPROPERTY()
	float SfxVolume = 1.0f;

	UPROPERTY()
	float MouseSensitivity = 1.0f;

	UPROPERTY()
	float FieldOfView = 90.0f;

	/** Loaded once, then kept alive for the whole session. */
	static UCIGameSettings* Get();

	void Save();

	float SfxMultiplier() const { return MasterVolume * SfxVolume; }
	float MusicMultiplier() const { return MasterVolume * MusicVolume; }
};

/** Sound helpers that respect the volume settings. */
struct DOOMLIKE_API FCIAudio
{
	static void Play2D(const UObject* WorldContext, USoundBase* Sound, float Volume = 1.0f, float Pitch = 1.0f);
	static void PlayAt(const UObject* WorldContext, USoundBase* Sound, const FVector& Location, float Volume = 1.0f, float Pitch = 1.0f);
	static USoundAttenuation* Attenuation();
};
