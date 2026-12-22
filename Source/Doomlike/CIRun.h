#pragma once

#include "CoreMinimal.h"
#include "CIProgress.h"

class APawn;
class UObject;

/** What the player carries from one level to the next (weapons, ammo, health, armour). */
struct DOOMLIKE_API FCIPlayerSnapshot
{
	bool bValid = false;
	FString Level;
	TArray<bool> Owned;
	TArray<int32> Ammo;
	int32 Weapon = 0;
	float Health = 100.0f;
	float Armor = 0.0f;

	void Capture(const APawn* Pawn);
	void Apply(APawn* Pawn) const;
};

/**
 * State of the current run that outlives level loads: the snapshot taken when the player stepped through a
 * level portal, the snapshot of the current level's start (used after a death), and the unlocked abilities.
 */
struct DOOMLIKE_API FCIRun
{
	/** Ability slots: 0 = Buz Novasi (Q), 1 = Cig Hucumu (F), 2 = Buz Meteoru (R). */
	static constexpr int32 NumAbilities = 3;

	static bool HasAbility(int32 Index) { return Index >= 0 && Index < NumAbilities && (Abilities & (1u << Index)) != 0; }
	static void UnlockAbility(int32 Index) { if (Index >= 0 && Index < NumAbilities) { Abilities |= (1u << Index); } }

	/** Opens Level and carries the pawn's state over. */
	static void TravelTo(const UObject* WorldContext, const FString& Level, const APawn* Pawn);

	/** First map of the campaign (new game, "play again"). */
	/** The free demo package: it holds only MAP_MainMenu and MAP_Demo (Tools/ci_package_demo.ps1). -CIDemoBuild tries it in the editor. */
	static bool IsDemoBuild();
	static const TCHAR* FirstMap() { return TEXT("/Game/ColdInferno/Maps/MAP_Arena"); }

	/** Chapter select: 10 chapters, 1-3 live in MAP_Arena (first arena, castle hall, inner tower). */
	static constexpr int32 NumChapters = 10;
	static const TCHAR* ChapterMap(int32 Chapter);
	static const TCHAR* ChapterName(int32 Chapter);

	/** New run that begins at Chapter, with the weapons, ammo and abilities a player would have there. */
	static void StartChapter(const UObject* WorldContext, int32 Chapter);

	/** Chapter a level starts with (MAP_Arena 1, MAP_04_Sehir 4, ...); 0 for other levels. */
	static int32 LevelChapter(const UObject* WorldContext);

	/** Resets the chapter statistics (goals, review screen) for Chapter (0 = the demo chapter). */
	static void BeginChapter(int32 Chapter);

	// --- statistics hooks (chapter goals, save slot totals)
	static void OnKill(bool bByAbility, bool bBoss);
	static void OnSecret(int32 Chapter);
	static void OnAbilityUsed();
	static void OnCrystal();
	static void OnPlayerHurt(float Damage, float HealthAfter);
	static void OnBossSpawned();
	static void OnPlayerDeath();

	/** Statistics of the chapter being played. */
	static FCIChapterStats Stats;

	/** Short level name of the world (MAP_04_Sehir). */
	static FString LevelName(const UObject* WorldContext);

	static uint32 Abilities;
	static bool bTransition;
	static FCIPlayerSnapshot Pending;
	static FCIPlayerSnapshot LevelEntry;
	/** Levels whose secrets were already counted into the run total. */
	static TSet<FString> VisitedLevels;
	static int32 SecretsTotal;
	/** Chapter the run started at (1 = whole campaign; only those runs go on the leaderboard). */
	static int32 FirstChapter;
	/** Set by StartChapter until the next level's player controller has reset the run counters. */
	static bool bChapterStart;
	/** Chapter 2 or 3: the controller sends the player through the MAP_Arena portal tagged CIChapter<N>. */
	static int32 JumpChapter;

	// --- v1.0 checkpoint: taken when an arena is cleared, used by the restart after a death
	struct FCheckpoint
	{
		bool bValid = false;
		FString Level;
		int32 Chapter = 0;
		TSet<FName> Cleared;      // arena directors that are done
		FCIPlayerSnapshot Kit;
		FVector Where = FVector::ZeroVector;
		float Yaw = 0.0f;
		bool bRedKey = false;
		bool bBlueKey = false;
	};
	static FCheckpoint Checkpoint;

	// --- v1.0 endless arena: waves without end in the first arena, played outside the save slots
	static bool bEndless;
	static int32 EndlessWave;
	static void StartEndless(const UObject* WorldContext);
	/** Enemy list of wave Number (from 1), in the director's "Name:Count" form. */
	static FString EndlessSpec(int32 Number);
	/** Enemies grow tougher from wave 6 on; bosses start at half of their campaign health. */
	static float EndlessHealthScale(bool bBoss);

	// --- demo chapter ("chapter 0", MAP_Demo): one overpowered tour of every system, played outside the save slots
	static bool bShowcase;
	static const TCHAR* ShowcaseMap() { return TEXT("/Game/ColdInferno/Maps/MAP_Demo"); }
	/** Sets the run up for the demo: full arsenal, all abilities, 200 health and armour. */
	static void PrepareShowcase();
	static void StartShowcase(const UObject* WorldContext);
	/** Ability cooldown of the run: a minute in the campaign, seconds in the demo. */
	static float CooldownScale() { return bShowcase ? 0.2f : 1.0f; }
	/** Endless arena and demo tuning together: what enemy health is multiplied by. */
	static float ModeHealthScale(bool bBoss) { return bShowcase ? (bBoss ? 0.55f : 1.0f) : EndlessHealthScale(bBoss); }

	/** Fresh run (main menu "new game" or Play in editor without a transition). */
	static void Reset();
};
