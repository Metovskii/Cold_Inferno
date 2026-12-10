#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CIPickup.h"
#include "CIInteractable.generated.h"

class USphereComponent;
class UMaterialBillboardComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;
class UBoxComponent;
class UCapsuleComponent;

/** Anything the player can use with E while looking at it. */
UCLASS(Abstract)
class DOOMLIKE_API ACIInteractable : public AActor
{
	GENERATED_BODY()

public:
	/** Shown under the crosshair, e.g. "Run tasina dokun". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Interaction")
	FText Prompt = FText::FromString(TEXT("Kullan"));

	virtual bool CanInteract() const { return true; }
	virtual void Interact(APawn* User) {}
};

/** Stone slab that slides away when opened: a secret door (opened by a rune) or a locked door (E with the right key). */
UCLASS()
class DOOMLIKE_API ACIDoor : public ACIInteractable
{
	GENERATED_BODY()

public:
	ACIDoor();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Door")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** How far the door moves when it opens (world units). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	FVector OpenOffset = FVector(0.0f, 0.0f, -520.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	float OpenTime = 2.0f;

	/** None = cannot be opened with E (secret doors). Red/Blue = locked door. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	ECIKey RequiredKey = ECIKey::None;

	virtual bool CanInteract() const override { return RequiredKey != ECIKey::None && !bOpening; }
	virtual void Interact(APawn* User) override;

	UFUNCTION(BlueprintCallable, Category = "Door")
	void Open();

	bool IsOpen() const { return bOpening; }

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	FVector ClosedLocation;
	float Progress = 0.0f;
	bool bOpening = false;
};

/** Rune stone: press E to light it and open the linked doors. */
UCLASS()
class DOOMLIKE_API ACISwitch : public ACIInteractable
{
	GENERATED_BODY()

public:
	ACISwitch();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Switch")
	TArray<TObjectPtr<ACIDoor>> Doors;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Switch")
	FText UseMessage = FText::FromString(TEXT("Uzakta bir ta\u015F kap\u0131 kayarak a\u00E7\u0131ld\u0131..."));

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Switch")
	float SpriteHeight = 120.0f;

	virtual bool CanInteract() const override { return !bUsed; }
	virtual void Interact(APawn* User) override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Switch")
	TObjectPtr<USphereComponent> Collision;

	UPROPERTY(VisibleAnywhere, Category = "Switch")
	TObjectPtr<UMaterialBillboardComponent> Sprite;

	UPROPERTY(VisibleAnywhere, Category = "Switch")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SpriteMID;

private:
	void ShowRune(bool bOn);
	bool bUsed = false;
	float Elapsed = 0.0f;
};

/** Unstable ice crystal: shoot it and it blows up, hurting everything around (enemies too). */
UCLASS()
class DOOMLIKE_API ACIExplosiveCrystal : public AActor
{
	GENERATED_BODY()

public:
	ACIExplosiveCrystal();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crystal")
	float Health = 25.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crystal")
	float Damage = 140.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Crystal")
	float Radius = 380.0f;

	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Crystal")
	TObjectPtr<UCapsuleComponent> Body;

	UPROPERTY(VisibleAnywhere, Category = "Crystal")
	TObjectPtr<UMaterialBillboardComponent> Sprite;

	UPROPERTY(VisibleAnywhere, Category = "Crystal")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SpriteMID;

private:
	void SetupSprite();
	void Explode(AController* By);
	float Elapsed = 0.0f;
	bool bExploded = false;
	TWeakObjectPtr<AController> LastInstigator;
};

/** Hidden spot: walking in counts a secret ("Gizli alan bulundu! 2/6"). */
UCLASS()
class DOOMLIKE_API ACISecretArea : public AActor
{
	GENERATED_BODY()

public:
	ACISecretArea();

	UPROPERTY(VisibleAnywhere, Category = "Secret")
	TObjectPtr<UBoxComponent> Volume;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

private:
	bool bFound = false;
};

/** Starts an arena director when the player walks in (tower floors). */
UCLASS()
class DOOMLIKE_API ACIArenaTrigger : public AActor
{
	GENERATED_BODY()

public:
	ACIArenaTrigger();

	UPROPERTY(VisibleAnywhere, Category = "Trigger")
	TObjectPtr<UBoxComponent> Volume;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger")
	TObjectPtr<class ACIArenaDirector> Director;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Trigger")
	FText EnterMessage;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

private:
	bool bUsed = false;
};
