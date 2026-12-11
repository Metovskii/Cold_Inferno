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

	/** Slides back shut (timed secret doors). */
	UFUNCTION(BlueprintCallable, Category = "Door")
	void Close();

	/** > 0: closes again this many seconds after opening (a race against the clock). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	float StayOpenTime = 0.0f;

	bool IsOpen() const { return bOpening; }

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	FVector ClosedLocation;
	float Progress = 0.0f;
	bool bOpening = false;
	bool bClosing = false;
	float CloseAt = 0.0f;
	float NextTickTock = 0.0f;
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

	/** Chapter this secret counts for: tag CISecretCh<N>, else the level's chapter. */
	int32 Chapter() const;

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

/**
 * A small rune hidden somewhere in the level that reacts to being shot: lights up and opens its doors
 * (optionally only for a while, see ACIDoor::StayOpenTime). Several runes can share a door: then every one
 * of them has to be lit (RequiredRunes).
 */
UCLASS()
class DOOMLIKE_API ACIShootSwitch : public AActor
{
	GENERATED_BODY()

public:
	ACIShootSwitch();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rune")
	TArray<TObjectPtr<ACIDoor>> Doors;

	/** Runes that must all be lit before the doors open (this one included). Empty = just this one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rune")
	TArray<TObjectPtr<ACIShootSwitch>> Group;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rune")
	float SpriteHeight = 56.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rune")
	FText LitMessage;

	bool IsLit() const { return bLit; }

	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Rune")
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(VisibleAnywhere, Category = "Rune")
	TObjectPtr<UMaterialBillboardComponent> Sprite;

	UPROPERTY(VisibleAnywhere, Category = "Rune")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SpriteMID;

private:
	void Show(bool bOn);
	bool bLit = false;
	float Elapsed = 0.0f;
};

/** A cracked stretch of wall that collapses when shot enough (or, with bExplosiveOnly, only to blasts). */
UCLASS()
class DOOMLIKE_API ACIBreakableWall : public AActor
{
	GENERATED_BODY()

public:
	ACIBreakableWall();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Wall")
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wall")
	float Health = 220.0f;

	/** Only explosions (plasma, cryo, crystals, meteor) hurt it: bullets just chip it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wall")
	bool bExplosiveOnly = false;

	virtual float TakeDamage(float DamageAmount, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;

private:
	bool bBroken = false;
	float NextChip = 0.0f;
};
