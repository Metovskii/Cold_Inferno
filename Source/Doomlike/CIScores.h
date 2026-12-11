#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "CIScores.generated.h"

/** One finished run on the leaderboard. */
USTRUCT(BlueprintType)
struct FCIScoreEntry
{
	GENERATED_BODY()

	UPROPERTY() float Seconds = 0.0f;
	UPROPERTY() int32 Kills = 0;
	UPROPERTY() int32 Deaths = 0;
	UPROPERTY() int32 Secrets = 0;
	UPROPERTY() int32 SecretsTotal = 0;
	UPROPERTY() int32 Stars = 0;
	UPROPERTY() int32 Difficulty = 1;
	UPROPERTY() FString Date;
};

/** Best five runs (fastest first). Saved to the "CIScores" slot. */
UCLASS()
class DOOMLIKE_API UCIScores : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<FCIScoreEntry> Entries;

	static UCIScores* Load();

	/** Adds the run, keeps the best five and saves. Returns the 1-based rank, or 0 if it did not make the list. */
	static int32 Submit(const FCIScoreEntry& Entry);

	static FString FormatTime(float Seconds);

	/** Removes the entry at 1-based Rank (console: CIDropScore). */
	static void Remove(int32 Rank);
};
