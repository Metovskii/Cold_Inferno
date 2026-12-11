#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CIPortal.generated.h"

class USphereComponent;
class UMaterialBillboardComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UAudioComponent;
class UTexture2D;
class ACIArenaDirector;

/** Swirling portal. Hidden until Activate() (an arena director calls it when its last wave dies); walking in teleports. */
UCLASS()
class DOOMLIKE_API ACIPortal : public AActor
{
	GENERATED_BODY()

public:
	ACIPortal();

	/** Where the player arrives (a Target Point). Ignored when LevelToOpen is set. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Portal")
	TObjectPtr<AActor> Destination;

	/** Arena started when the player arrives. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Portal")
	TObjectPtr<ACIArenaDirector> DirectorToStart;

	/** Optional: open this level instead of teleporting (e.g. back to the main menu). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Portal")
	FString LevelToOpen;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Portal")
	bool bStartActive = false;

	/** Final portal: shows the victory screen. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Portal")
	bool bVictoryPortal = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Portal")
	FText OpenMessage = FText::FromString(TEXT("Bir portal a\u00E7\u0131ld\u0131!"));

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Portal")
	FText ArrivalMessage;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Portal")
	float Size = 300.0f;

	UFUNCTION(BlueprintCallable, Category = "Portal")
	void Activate();

	/** Sends the player through as if they had stepped in (chapter select). */
	void SendPlayer(APawn* Pawn) { bUsed = true; TeleportPlayer(Pawn, false); }

	/** Forget the checkpoint (new game from the main menu). */
	static void ClearCheckpoint();

	/** Called before the level reloads after the player died, so the checkpoint is used. */
	static void MarkDeathRestart() { bDeathRestart = true; }

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

	UPROPERTY(VisibleAnywhere, Category = "Portal")
	TObjectPtr<USphereComponent> Trigger;

	UPROPERTY(VisibleAnywhere, Category = "Portal")
	TObjectPtr<UMaterialBillboardComponent> Sprite;

	UPROPERTY(VisibleAnywhere, Category = "Portal")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Loop;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SpriteMID;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> Frames;

private:
	void SetShown(bool bShown);
	void TeleportPlayer(APawn* Pawn, bool bFromCheckpoint);
	/** What the portal does once the player is through (after the chapter review, if it ends a chapter). */
	void FinishUse(APawn* Pawn);
	bool EndsChapter() const;
	void RespawnAtCheckpoint();

	/** Set when the player goes through a teleporting portal; a death after that restarts at the destination. */
	static FString CheckpointLevel;
	static FName CheckpointPortal;
	static TArray<bool> SavedOwned;
	static TArray<int32> SavedAmmo;
	static bool bDeathRestart;
	bool bActive = false;
	bool bUsed = false;
	float Elapsed = 0.0f;
};
