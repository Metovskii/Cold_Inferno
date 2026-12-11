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
	float SfxVolume = 1.0f;

	UPROPERTY()
	float MouseSensitivity = 1.0f;

	UPROPERTY()
	float FieldOfView = 90.0f;

	/** 0 = Kolay, 1 = Normal, 2 = Kabus. */
	UPROPERTY()
	int32 Difficulty = 1;

	/** 0 = Turkce, 1 = English, 2 = Espanol, 3 = Deutsch. */
	UPROPERTY()
	int32 Language = 0;

	/** Save slot played last (main menu "Devam et"), -1 = none. */
	UPROPERTY()
	int32 LastSlot = -1;

	/** Incoming damage to the player. */
	float DamageScale() const { static const float S[] = { 0.6f, 1.0f, 1.5f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
	/** Enemy health. */
	float EnemyHealthScale() const { static const float S[] = { 0.8f, 1.0f, 1.25f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
	/** Resupply amounts and enemy drop chances. */
	float SupplyScale() const { static const float S[] = { 1.5f, 1.0f, 0.7f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
	static FText DifficultyName(int32 Level);

	/** Loaded once, then kept alive for the whole session. */
	static UCIGameSettings* Get();

	void Save();

	float SfxMultiplier() const { return MasterVolume * SfxVolume; }
};

/** Sound helpers that respect the volume settings. */
struct DOOMLIKE_API FCIAudio
{
	static void Play2D(const UObject* WorldContext, USoundBase* Sound, float Volume = 1.0f, float Pitch = 1.0f);
	static void PlayAt(const UObject* WorldContext, USoundBase* Sound, const FVector& Location, float Volume = 1.0f, float Pitch = 1.0f);
	static USoundAttenuation* Attenuation();
};
