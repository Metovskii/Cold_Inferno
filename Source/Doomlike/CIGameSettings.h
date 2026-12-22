#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "InputCoreTypes.h"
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

	UPROPERTY()
	float MusicVolume = 0.7f;

	/** Small FPS counter in the HUD corner. */
	UPROPERTY()
	bool bShowFPS = false;

	// --- v1.0 comfort and accessibility
	/** 0 = no camera shake, 1 = full. */
	UPROPERTY()
	float ShakeScale = 1.0f;

	/** Weapon sway while walking, 0..1. */
	UPROPERTY()
	float BobScale = 1.0f;

	/** Red screen flash when hurt, 0..1 (photosensitive players). */
	UPROPERTY()
	float FlashScale = 1.0f;

	UPROPERTY()
	float GamepadSensitivity = 1.0f;

	UPROPERTY()
	bool bInvertY = false;

	/** Crosshair colour: 0 ice, 1 green, 2 yellow, 3 red, 4 hidden. */
	UPROPERTY()
	int32 Crosshair = 0;

	/** Control hints during play; HintsSeen has a bit for each one already shown. */
	UPROPERTY()
	bool bHints = true;

	UPROPERTY()
	int32 HintsSeen = 0;

	/** Endless arena: best wave and kills per difficulty. */
	UPROPERTY()
	TArray<int32> EndlessWaves;

	UPROPERTY()
	TArray<int32> EndlessKills;

	int32 BestEndlessWave() const { return EndlessWaves.IsValidIndex(Difficulty) ? EndlessWaves[Difficulty] : 0; }
	/** Stores the run if it beats the record of the current difficulty; true = new record. */
	bool SubmitEndless(int32 Wave, int32 Kills);

	static constexpr int32 NumCrosshairs = 5;
	FLinearColor CrosshairColor() const;
	static FText CrosshairName(int32 Index);

	/** Rebound keys by binding id (see BindingId); missing ids use the default key. */
	UPROPERTY()
	TMap<FName, FKey> KeyBindings;

	// --- key bindings: Forward, Back, Left, Right, Jump, Fire, Use, Nova, Dash, Meteor, NextWeapon, PrevWeapon
	static constexpr int32 NumBindings = 12;
	static FName BindingId(int32 Index);
	static FText BindingLabel(int32 Index);
	static FKey DefaultKey(int32 Index);
	FKey GetKey(int32 Index) const;
	FKey GetKey(FName Id) const;
	/** Binds Key to Index; an action that had Key gets Index's old key, so no key does two things. */
	void SetKey(int32 Index, const FKey& Key);
	void ResetKeys() { KeyBindings.Reset(); }
	/** Short name of the key for prompts and the HUD ("E", "Sol tik"). */
	static FString KeyName(const FKey& Key);

	/** Incoming damage to the player. */
	float DamageScale() const { static const float S[] = { 0.6f, 1.0f, 1.35f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
	/** Enemy health. */
	float EnemyHealthScale() const { static const float S[] = { 0.8f, 1.0f, 1.25f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
	/** v0.10.2 Kabus: enemies (and their shots) move faster and attack more often, like the old Nightmare skill. */
	float EnemySpeedScale() const { static const float S[] = { 0.9f, 1.0f, 1.2f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
	float EnemyAggroScale() const { static const float S[] = { 0.85f, 1.0f, 1.3f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
	/** Number of enemies in arena waves and the cap on how many are alive at once (bosses are never scaled). */
	float EnemyCountScale() const { static const float S[] = { 0.75f, 1.0f, 1.05f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
	/** Resupply amounts and enemy drop chances. Kabus gets a little more than Normal: its enemies have 1.4x health
	 *  (Tools/ci_balance.py keeps ammo / enemy health near 1.0-1.4 there). */
	float SupplyScale() const { static const float S[] = { 1.4f, 1.0f, 1.05f }; return S[FMath::Clamp(Difficulty, 0, 2)]; }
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

	/** One music track at a time (also while the game is paused); volume = master x music. */
	static void PlayMusic(const UObject* WorldContext, USoundBase* Sound, float FadeIn = 2.0f);
	static void StopMusic(float FadeOut = 1.0f);
	static void UpdateMusicVolume();
};
