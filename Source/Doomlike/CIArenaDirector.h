#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CIArenaDirector.generated.h"

class USoundBase;
class UTexture2D;

/**
 * Runs an arena: spawns enemy waves at the spawn points and moves on when every enemy of a wave is dead.
 * A wave is written as "Kultist:4, Kosucu:2". Short names load /Game/ColdInferno/Enemies/BP_Enemy_<Name>;
 * a full path such as /Game/Doomlike/Blueprints/BP_Enemy also works.
 */
UCLASS()
class DOOMLIKE_API ACIArenaDirector : public AActor
{
	GENERATED_BODY()

public:
	ACIArenaDirector();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	TArray<FString> Waves;

	/** Enemies appear at these actors (Target Points). Empty = every actor tagged "CISpawn". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	TArray<TObjectPtr<AActor>> SpawnPoints;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float FirstWaveDelay = 4.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float TimeBetweenWaves = 5.0f;

	/** Seconds between two enemies of the same wave appearing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float SpawnInterval = 0.6f;

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void StartWave(int32 Index);
	void SpawnNext();
	bool IsAlive(const AActor* Actor) const;
	void Announce(const FString& Text);

	UPROPERTY(Transient)
	TArray<TObjectPtr<AActor>> Alive;

	UPROPERTY(Transient)
	TArray<TSubclassOf<AActor>> Queue;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> SpawnFrames;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> SpawnSound;

	int32 WaveIndex = -1;
	int32 NextSpawnPoint = 0;
	float NextSpawnTime = 0.0f;
	float WaveStartTime = -1.0f;
	bool bFinished = false;
};
