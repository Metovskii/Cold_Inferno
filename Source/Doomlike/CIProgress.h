#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "CIProgress.generated.h"

/** Kinds of chapter goal (each chapter has three; each one met earns a star). */
UENUM()
enum class ECIMission : uint8
{
	Time,          // finish within Param seconds
	NoDeath,       // never die in the chapter
	Secrets,       // find every secret of the chapter
	Damage,        // take at most Param damage
	AbilityKills,  // kill Param enemies with abilities
	Crystals,      // blow up Param ice crystals
	AbilityUses,   // use abilities Param times
	BossTime,      // fell the boss within Param seconds of it appearing
	MinHealth      // never drop below Param health
};

struct FCIMission
{
	ECIMission Type;
	int32 Param;
};

/** What happened in the chapter being played; it survives the level reload after a death. */
struct DOOMLIKE_API FCIChapterStats
{
	int32 Chapter = 1;
	double StartTime = 0.0;
	int32 Kills = 0;
	int32 Deaths = 0;
	int32 SecretsFound = 0;
	/** -1 until the player controller of the chapter's level has counted them. */
	int32 SecretsTotal = -1;
	int32 AbilityKills = 0;
	int32 AbilityUses = 0;
	int32 Crystals = 0;
	float DamageTaken = 0.0f;
	float MinHealth = 100.0f;
	double BossStart = 0.0;
	float BossSeconds = -1.0f;
	/** Set when the chapter ends: the time is kept instead of running on. */
	float FrozenSeconds = -1.0f;

	float Seconds() const;
	bool Passed(const FCIMission& Mission) const;
	/** "3:12 / 5:00" style progress for the review screen. */
	FString Progress(const FCIMission& Mission) const;
};

/** Best results of one chapter in a save slot. */
USTRUCT()
struct FCIChapterRecord
{
	GENERATED_BODY()

	UPROPERTY() int32 Clears = 0;
	UPROPERTY() float BestSeconds = 0.0f;
	/** Bit i = mission i was met at least once. */
	UPROPERTY() int32 Stars = 0;
	UPROPERTY() int32 BestSecrets = 0;
	UPROPERTY() int32 SecretsTotal = 0;
	UPROPERTY() int32 BestKills = 0;
	UPROPERTY() int32 FewestDeaths = -1;
};

/**
 * One of the three save slots ("CI_Slot0".."CI_Slot2"): campaign position, the kit to continue with,
 * lifetime totals, per-chapter records and achievements.
 */
UCLASS()
class DOOMLIKE_API UCISaveSlot : public USaveGame
{
	GENERATED_BODY()

public:
	static constexpr int32 NumSlots = 3;
	static constexpr int32 NumChapters = 10;
	static constexpr int32 NumAchievements = 20;

	UPROPERTY() int32 SlotIndex = 0;
	UPROPERTY() bool bUsed = false;
	UPROPERTY() int32 Difficulty = 1;
	UPROPERTY() FString Created;
	UPROPERTY() FString LastPlayed;

	/** Chapter to continue from, and the highest chapter that can be picked. */
	UPROPERTY() int32 Chapter = 1;
	UPROPERTY() int32 Unlocked = 1;
	UPROPERTY() bool bFinished = false;

	/** What the player carried when the last chapter ended (used by "continue"). */
	UPROPERTY() bool bHasKit = false;
	UPROPERTY() TArray<bool> KitOwned;
	UPROPERTY() TArray<int32> KitAmmo;
	UPROPERTY() int32 KitWeapon = 0;
	UPROPERTY() float KitHealth = 100.0f;
	UPROPERTY() float KitArmor = 0.0f;
	UPROPERTY() int32 KitAbilities = 0;

	UPROPERTY() float PlaySeconds = 0.0f;
	UPROPERTY() int32 Kills = 0;
	UPROPERTY() int32 Deaths = 0;
	UPROPERTY() int32 Secrets = 0;
	UPROPERTY() int32 AbilityKills = 0;
	UPROPERTY() int32 Crystals = 0;
	UPROPERTY() int32 BossKills = 0;
	UPROPERTY() int32 ChaptersCleared = 0;
	UPROPERTY() int32 Achievements = 0;
	/** v0.10.2 counters for the new achievements. */
	UPROPERTY() int32 Headshots = 0;
	UPROPERTY() int32 Shatters = 0;
	UPROPERTY() int32 PriestKills = 0;

	UPROPERTY() TArray<FCIChapterRecord> Chapters;

	static FString SlotName(int32 Index);
	/** The slot's save, or a fresh unused one. */
	static UCISaveSlot* Load(int32 Index);
	static void Delete(int32 Index);
	/** Starts a new game in Index (overwrites it). */
	static UCISaveSlot* Create(int32 Index, int32 Difficulty);
	void Save();

	FCIChapterRecord& Record(int32 InChapter);
	const FCIChapterRecord* FindRecord(int32 InChapter) const;
	int32 TotalStars() const;
	int32 AchievementCount() const;
	bool HasAchievement(int32 Index) const { return (Achievements & (1 << Index)) != 0; }

	/** The slot the current run plays in (nullptr: no slot, e.g. Play in editor). */
	static UCISaveSlot* Active();
	static void SetActive(UCISaveSlot* Slot);
	/** Adds the time played since the last call to the active slot. */
	static void FlushTime();
	/** Flushes the time and writes the active slot to disk. */
	static void SaveActive();

private:
	static UCISaveSlot* ActiveSlot;
	static double LastFlush;
};

/** Chapter goals, achievements and their texts. */
namespace CIProgress
{
	DOOMLIKE_API const FCIMission& Mission(int32 Chapter, int32 Index);
	DOOMLIKE_API FText MissionText(const FCIMission& Mission);
	DOOMLIKE_API int32 StarCount(int32 Mask);

	DOOMLIKE_API FText AchievementName(int32 Index);
	DOOMLIKE_API FText AchievementDesc(int32 Index);
	/** Updates the slot's achievements after Stats' chapter was cleared; returns the newly earned ones (bit mask). */
	DOOMLIKE_API int32 CheckAchievements(UCISaveSlot* Slot, const FCIChapterStats& Stats, bool bAllWeapons);
	/** Achievements that can be earned in the middle of a chapter (kills, headshots...); returns the new ones. */
	DOOMLIKE_API int32 CheckLiveAchievements(UCISaveSlot* Slot);

	DOOMLIKE_API FString FormatTime(float Seconds);
}
