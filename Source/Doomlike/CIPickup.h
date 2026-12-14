#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CIPickup.generated.h"

class USphereComponent;
class UMaterialBillboardComponent;
class UMaterialInstanceDynamic;
class UTexture2D;
class UAudioComponent;

UENUM(BlueprintType)
enum class ECIPickupType : uint8
{
	Health,
	BigHealth,
	Armor,
	BigArmor,
	Bullets,
	Shells,
	Cells,
	Shotgun,
	MachineGun,
	Plasma,
	Pistol,
	/** Machine gun belt. */
	Belt,
	Cryo,
	KeyRed,
	KeyBlue,
	/** Boss rewards: unlock an ability for the rest of the run. */
	AbilityNova,
	AbilityDash,
	AbilityMeteor
};

UENUM(BlueprintType)
enum class ECIKey : uint8
{
	None,
	Red,
	Blue
};

/** Floating, bobbing pickup. Walk into it to collect. Works with the components ACIPlayerController adds. */
UCLASS()
class DOOMLIKE_API ACIPickup : public AActor
{
	GENERATED_BODY()

public:
	ACIPickup();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pickup")
	ECIPickupType Type = ECIPickupType::Health;

	/** 0 = default amount for the type. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pickup")
	int32 Amount = 0;

	/** Spawns a pickup at runtime (enemy drops). Amount 0 = default for the type. */
	static ACIPickup* SpawnDrop(UWorld* World, ECIPickupType InType, const FVector& Location, int32 InAmount);

	/** Random drop, mostly ammo and biased toward the ammo the player is short of. Sets a small amount. */
	static ECIPickupType RandomDropType(const UObject* WorldContext, int32& OutAmount);

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

	UPROPERTY(VisibleAnywhere, Category = "Pickup")
	TObjectPtr<USphereComponent> Trigger;

	UPROPERTY(VisibleAnywhere, Category = "Pickup")
	TObjectPtr<UMaterialBillboardComponent> Sprite;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SpriteMID;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Hum;

private:
	void SetupSprite();
	bool TryApply(APawn* Pawn, FText& OutMessage) const;
	int32 AmountOr(int32 Default) const { return Amount > 0 ? Amount : Default; }

	float BaseZ = 0.0f;
	/** Dropped above the floor (enemy killed on a roof, a bat in the air): falls to FallFloorZ. */
	float FallFloorZ = 0.0f;
	float FallSpeed = 0.0f;
	bool bFalling = false;
	float Phase = 0.0f;
	float NextRetry = 0.0f;   // re-check a player standing on the pickup (it was full when they stepped on it)
};
