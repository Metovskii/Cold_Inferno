#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CIArenaDirector.generated.h"

class USoundBase;
class UTexture2D;
class ACIPortal;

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

	/** Used when SpawnPoints is empty: every actor with this tag becomes a spawn point. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	FName SpawnTag = TEXT("CISpawn");

	/** Bosses appear here instead of at a random spawn point. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	TObjectPtr<AActor> BossSpawnPoint;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float FirstWaveDelay = 4.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float TimeBetweenWaves = 5.0f;

	/** Seconds between two enemies of the same wave appearing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float SpawnInterval = 0.6f;

	/** Off = waits for StartArena() (a portal calls it when the player arrives). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	bool bAutoStart = true;

	/** Opened when the last wave is cleared. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	TObjectPtr<ACIPortal> PortalToOpen;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	FString FinishMessage = TEXT("ARENA TEM\u0130ZLEND\u0130!");

	/** Enemies within this distance (summoned minions too) must be dead before a wave counts as cleared. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float ArenaRadius = 7000.0f;

	/** Only enemies within this height of the director count (tower floors stack on top of each other). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float ArenaHalfHeight = 100000.0f;

	/** Ammo pickups dropped near the director after each cleared wave. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	int32 ResupplyPerWave = 4;

	/** At most this many of the arena's enemies alive at once (0 = no limit); the rest wait in the queue. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	int32 MaxAlive = 0;

	/** While a boss of the current wave lives, top the arena up from RefillPool whenever fewer than RefillBelow remain. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena|Endless")
	FString RefillPool;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena|Endless")
	int32 RefillBelow = 10;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena|Endless")
	int32 RefillBatch = 8;

	/** Extra supply drops at random spawn points every this many seconds while the arena runs (0 = off). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	float ResupplyInterval = 0.0f;

	/** Doors that open when the last wave is cleared (the way to the next district). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arena")
	TArray<TObjectPtr<class ACIDoor>> DoorsToOpen;

	UFUNCTION(BlueprintCallable, Category = "Arena")
	void StartArena();

	/** A wave is running: enemies alive or still to come. */
	bool IsFighting() const { return bStarted && !bFinished && (Queue.Num() > 0 || Alive.Num() > 0); }

	bool IsCleared() const { return bFinished; }

	/** False when someone on foot at Point has no way to the player (a balcony whose stairs end at a wall). */
	bool CanWalkFrom(const AActor* Point) const;

	/** Checkpoint restart: this arena was already cleared, so it stays quiet and its doors and portal are open. */
	void RestoreCleared();

	/** Switch the arena off (the player respawned past it). */
	void StopArena() { bFinished = true; Queue.Reset(); }

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	void StartWave(int32 Index);
	void SpawnNext();
	bool IsAlive(const AActor* Actor) const;
	void Announce(const FString& Text);
	void Resupply();
	void ResupplyAt(const FVector& Where, int32 Count, float AmountScale);
	void QueueFrom(const FString& Spec, int32 Limit);
	bool BossAlive() const;
	/** Remaining enemies of the wave; also kills ones that fell out of the world. */
	TArray<AActor*> RemainingEnemies();
	void RescueStragglers(const TArray<AActor*>& Remaining);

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
	bool bStarted = false;
	int32 LastRemaining = -1;
	float LastProgressTime = 0.0f;
	int32 Rescues = 0;
	float NextPeriodicSupply = 0.0f;
	bool bBossWave = false;
	bool bBossSeen = false;
	bool bEndless = false;

	UPROPERTY(Transient)
	TArray<TWeakObjectPtr<AActor>> Bosses;
};
